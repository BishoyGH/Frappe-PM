"""Scheduled jobs."""

import json

import frappe
from frappe.utils import add_days, nowdate

from frappe_pm.notifications import ALERTS, deliver, wants


def daily():
    """Daily entry point: cheap SQL inline, heavy work on the long queue, each step isolated."""
    run_safely(mark_overdue_tasks)
    frappe.enqueue("frappe_pm.tasks.send_due_alerts_job", queue="long", timeout=1800)
    frappe.enqueue("frappe_pm.tasks.refresh_project_health_job", queue="long", timeout=1800)


def run_safely(fn, *args):
    """Run a job step; log failures to Error Log instead of aborting the rest."""
    try:
        return fn(*args)
    except Exception:
        frappe.db.rollback()
        frappe.log_error(title=f"Frappe PM: {fn.__name__} failed")


def send_due_alerts_job():
    run_safely(send_due_alerts)


def refresh_project_health_job():
    run_safely(refresh_project_health)


def mark_overdue_tasks():
    today = nowdate()
    frappe.db.sql(
        """update `tabPM Task` set is_overdue = 1
		where due_date < %s and status not in ('Completed','Cancelled') and is_overdue = 0""",
        today,
    )
    frappe.db.sql(
        """update `tabPM Task` set is_overdue = 0
		where is_overdue = 1 and (status in ('Completed','Cancelled') or due_date is null or due_date >= %s)""",
        today,
    )


def refresh_project_health():
    for name in frappe.get_all(
        "PM Project", filters={"status": ["in", ["Planning", "Active"]]}, pluck="name"
    ):
        try:
            doc = frappe.get_doc("PM Project", name)
            doc.update_rollups()
            doc.db_set(
                {"health": doc.health, "percent_complete": doc.percent_complete}, update_modified=False
            )
            frappe.db.commit()  # nosemgrep: one project per transaction
        except Exception:
            frappe.db.rollback()
            frappe.log_error(title=f"Frappe PM: health refresh failed for {name}")


def _assignees(task):
    try:
        return json.loads(task.get("_assign") or "[]")
    except ValueError:
        return []


def _notify(user, subject, task):
    """Create one in-app notification per user/task/subject per day."""
    filters = {
        "for_user": user,
        "document_type": "PM Task",
        "document_name": task.name,
        "subject": subject,
        "creation": [">=", nowdate()],
    }
    if frappe.db.exists("Notification Log", filters):
        return False
    deliver(user, subject, task)
    return True


def send_due_alerts():
    """Notify assignees of overdue tasks and tasks due within PM Settings > Due Soon Window."""
    settings = frappe.get_cached_doc("PM Settings")
    if not settings.overdue_alerts:
        return 0
    today = nowdate()
    window = add_days(today, max(settings.due_soon_days or 0, 0))
    tasks = frappe.get_all(
        "PM Task",
        filters={"status": ["not in", ["Completed", "Cancelled"]], "due_date": ["<=", window]},
        fields=["name", "subject", "due_date", "_assign"],
    )
    sent = 0
    for task in tasks:
        if str(task.due_date) < today:
            subject = f"Overdue: {task.subject} was due {task.due_date}"
        elif str(task.due_date) == today:
            subject = f"Due today: {task.subject}"
        else:
            subject = f"Due soon: {task.subject} is due {task.due_date}"
        for user in _assignees(task):
            if not wants(user, ALERTS):
                continue
            sent += bool(_notify(user, subject, task))
    return sent
