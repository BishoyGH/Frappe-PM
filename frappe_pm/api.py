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


def _version_text(version):
    """Short description of the first changed field in a Version document."""
    import json

    try:
        changed = json.loads(version.data or "{}").get("changed") or []
    except ValueError:
        return _("updated")
    if not changed:
        return _("updated")
    field, old, new = changed[0][:3]
    label = field.replace("_", " ")
    if old and new:
        return _("changed {0} from {1} to {2} on").format(label, old, new)
    return _("set {0} to {1} on").format(label, new) if new else _("updated {0} on").format(label)


@frappe.whitelist()
def project_activity(project, limit=30):
    """Chronological feed of what happened in a project: task creation, field changes, comments."""
    frappe.get_doc("PM Project", project).check_permission("read")
    limit = min(cint(limit) or 30, 100)
    task_rows = frappe.get_all(
        "PM Task", filters={"project": project}, fields=["name", "subject", "owner", "creation"]
    )
    tasks = {t.name: t.subject for t in task_rows}
    events = []
    for t in task_rows:
        events.append(
            {
                "user": t.owner,
                "when": t.creation,
                "text": _("created task"),
                "doctype": "PM Task",
                "docname": t.name,
                "title": t.subject,
            }
        )
    refs = [("PM Project", [project]), ("PM Task", list(tasks))]
    for doctype, names in refs:
        if not names:
            continue
        for v in frappe.get_all(
            "Version",
            filters={"ref_doctype": doctype, "docname": ["in", names]},
            fields=["name", "owner", "creation", "docname", "data"],
            order_by="creation desc",
            limit=limit,
        ):
            events.append(
                {
                    "user": v.owner,
                    "when": v.creation,
                    "text": _version_text(v) if doctype == "PM Task" else _("updated the project"),
                    "doctype": doctype,
                    "docname": v.docname,
                    "title": tasks.get(v.docname) or v.docname,
                }
            )
        for c in frappe.get_all(
            "Comment",
            filters={
                "reference_doctype": doctype,
                "reference_name": ["in", names],
                "comment_type": ["in", ["Comment", "Info"]],
            },
            fields=["comment_email", "owner", "creation", "reference_name", "content", "comment_type"],
            order_by="creation desc",
            limit=limit,
        ):
            text = frappe.utils.strip_html(c.content or "")[:140]
            events.append(
                {
                    "user": c.comment_email or c.owner,
                    "when": c.creation,
                    "text": _("commented on") if c.comment_type == "Comment" else text,
                    "doctype": doctype,
                    "docname": c.reference_name,
                    "title": tasks.get(c.reference_name) or "",
                    "comment": text if c.comment_type == "Comment" else "",
                }
            )
    events.sort(key=lambda e: e["when"], reverse=True)
    return events[:limit]


def _my_task_count(extra=None):
    names = frappe.get_all(
        "ToDo",
        filters={"allocated_to": frappe.session.user, "reference_type": "PM Task", "status": "Open"},
        pluck="reference_name",
    )
    flt = {"name": ["in", names or [""]], "status": ["not in", ["Completed", "Cancelled"]]}
    flt.update(extra or {})
    return len(frappe.get_list("PM Task", filters=flt, pluck="name"))


@frappe.whitelist()
def my_open_tasks_count():
    """Number card: open tasks assigned to me."""
    return {"value": _my_task_count(), "fieldtype": "Int", "route": ["List", "PM Task", "Report"]}


@frappe.whitelist()
def my_overdue_tasks_count():
    """Number card: overdue tasks assigned to me."""
    return {
        "value": _my_task_count({"is_overdue": 1}),
        "fieldtype": "Int",
        "route": ["List", "PM Task", "Report"],
    }


@frappe.whitelist()
def my_hours_this_week():
    """Number card: hours I logged this week."""
    from frappe.utils import get_first_day_of_week, nowdate

    start = get_first_day_of_week(nowdate())
    rows = frappe.get_all(
        "PM Timesheet",
        filters={"user": frappe.session.user, "start_date": [">=", start], "docstatus": ["<", 2]},
        pluck="total_hours",
    )
    return {"value": round(sum(rows), 1), "fieldtype": "Float", "route": ["List", "PM Timesheet"]}


@frappe.whitelist()
def install_default_templates():
    """Setup wizard step: create the starter project templates that do not exist yet."""
    frappe.only_for(("System Manager", "PM Admin"))
    from frappe_pm.install import create_default_templates

    created = create_default_templates()
    frappe.db.commit()
    return {"created": created}


SCHEDULABLE_REPORTS = [
    "PM Milestone Status",
    "PM Project Progress",
    "PM Risk Issue Summary",
    "PM Task Status Distribution",
    "PM Budget Variance",
    "PM Overdue Tasks",
]


@frappe.whitelist()
def schedule_report_email(report, recipients, frequency="Weekly", project=None, fmt="HTML"):
    """Email a PM report on a schedule using Frappe's Auto Email Report (needs the PM Admin or Project Manager role)."""
    import json

    if not frappe.has_permission("Auto Email Report", "create"):
        frappe.only_for(["PM Admin", "Project Manager", "System Manager"])
    if report not in SCHEDULABLE_REPORTS:
        frappe.throw(_("{0} cannot be scheduled").format(report))
    if frequency not in ("Daily", "Weekly", "Monthly"):
        frappe.throw(_("Frequency must be Daily, Weekly or Monthly"))
    if isinstance(recipients, (list, tuple)):
        recipients = ",".join(recipients)
    doc = frappe.get_doc(
        {
            "doctype": "Auto Email Report",
            "report": report,
            "report_type": "Script Report",
            "user": frappe.session.user,
            "enabled": 1,
            "email_to": recipients.replace(",", "\n"),
            "frequency": frequency,
            "format": fmt,
            "filters": json.dumps({"project": project} if project else {}),
            "description": _("Scheduled {0} for Frappe PM").format(report),
        }
    )
    doc.insert()
    return doc.name
