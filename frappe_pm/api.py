"""Whitelisted REST API (``/api/method/frappe_pm.api.<name>``)."""

import frappe
from frappe import _
from frappe.utils import cint


@frappe.whitelist()
def my_tasks(include_closed=0):
    """Tasks assigned to the current user via Frappe's assignment system."""
    names = frappe.get_all(
        "ToDo",
        filters={"allocated_to": frappe.session.user, "reference_type": "PM Task", "status": "Open"},
        pluck="reference_name",
    )
    flt = {"name": ["in", names or [""]]}
    if not cint(include_closed):
        flt["status"] = ["not in", ["Completed", "Cancelled"]]
    return frappe.get_list(
        "PM Task",
        filters=flt,
        fields=["name", "subject", "project", "status", "priority", "due_date", "progress"],
        order_by="due_date asc",
    )


@frappe.whitelist()
def project_overview(project):
    doc = frappe.get_doc("PM Project", project)
    doc.check_permission("read")
    by_status = frappe.db.sql(
        "select status, count(*) as count from `tabPM Task` where project=%s group by status",
        project,
        as_dict=True,
    )
    return {
        "project": doc.name,
        "name": doc.project_name,
        "status": doc.status,
        "health": doc.health,
        "percent_complete": doc.percent_complete,
        "tasks_by_status": by_status,
        "milestones": frappe.get_all(
            "PM Milestone",
            filters={"project": project},
            fields=["name", "milestone_name", "status", "due_date"],
        ),
        "open_risks": frappe.db.count(
            "PM Risk", {"project": project, "status": ["in", ["Open", "Mitigating"]]}
        ),
        "open_issues": frappe.db.count(
            "PM Issue", {"project": project, "status": ["in", ["Open", "In Progress"]]}
        ),
    }


@frappe.whitelist()
def bulk_update_tasks(tasks, values):
    """Apply the same field values to many tasks. ``tasks``: list of names, ``values``: dict."""
    tasks, values = frappe.parse_json(tasks), frappe.parse_json(values)
    allowed = {"status", "priority", "sprint", "epic", "milestone", "due_date", "start_date"}
    bad = set(values) - allowed
    if bad:
        frappe.throw(_("Fields not allowed in bulk update: {0}").format(", ".join(sorted(bad))))
    updated = []
    for name in tasks:
        doc = frappe.get_doc("PM Task", name)
        doc.check_permission("write")
        doc.update(values)
        doc.save()
        updated.append(name)
    return updated


@frappe.whitelist()
def log_time(project, hours, task=None, notes=None, billable=1):
    """Quick time entry: creates a draft timesheet for today ending now."""
    from frappe.utils import add_to_date, now_datetime

    end = now_datetime()
    ts = frappe.get_doc(
        {
            "doctype": "PM Timesheet",
            "user": frappe.session.user,
            "time_logs": [
                {
                    "project": project,
                    "task": task,
                    "hours": float(hours),
                    "from_time": add_to_date(end, hours=-float(hours)),
                    "to_time": end,
                    "billable": cint(billable),
                    "notes": notes,
                }
            ],
        }
    ).insert()
    return ts.name


@frappe.whitelist()
def start_sprint(sprint):
    """Move a Planned sprint to Active."""
    doc = frappe.get_doc("PM Sprint", sprint)
    doc.check_permission("write")
    if doc.status != "Planned":
        frappe.throw(_("Only a Planned sprint can be started"))
    doc.status = "Active"
    doc.save()
    return doc.name


@frappe.whitelist()
def complete_sprint(sprint, carry_over_to=None):
    """Complete a sprint. Unfinished tasks go to ``carry_over_to`` or back to the backlog."""
    doc = frappe.get_doc("PM Sprint", sprint)
    doc.check_permission("write")
    if doc.status != "Active":
        frappe.throw(_("Only an Active sprint can be completed"))
    if carry_over_to and carry_over_to == sprint:
        frappe.throw(_("Cannot carry over to the same sprint"))
    moved = 0
    for name in frappe.get_all(
        "PM Task", {"sprint": sprint, "status": ["not in", ["Completed", "Cancelled"]]}, pluck="name"
    ):
        frappe.db.set_value("PM Task", name, "sprint", carry_over_to or None)
        moved += 1
    doc.status = "Completed"
    doc.save()
    return {"sprint": doc.name, "carried_over": moved}


@frappe.whitelist()
def start_timer(task):
    """Start a timer on a task; stops any timer already running for the user."""
    from frappe.utils import now_datetime

    stop_timer(silent=True)
    frappe.cache.hset("pm_timer", frappe.session.user, {"task": task, "start": str(now_datetime())})
    return task


@frappe.whitelist()
def stop_timer(silent=False):
    """Stop the running timer and log the elapsed time. Returns the timesheet name."""
    from frappe.utils import get_datetime, now_datetime

    running = frappe.cache.hget("pm_timer", frappe.session.user)
    if not running:
        if cint(silent):
            return None
        frappe.throw(_("No timer is running"))
    frappe.cache.hdel("pm_timer", frappe.session.user)
    hours = max((now_datetime() - get_datetime(running["start"])).total_seconds() / 3600, 0.01)
    project = frappe.db.get_value("PM Task", running["task"], "project")
    return log_time(project, round(hours, 2), task=running["task"], notes=_("Logged by timer"))


@frappe.whitelist()
def running_timer():
    return frappe.cache.hget("pm_timer", frappe.session.user) or None
