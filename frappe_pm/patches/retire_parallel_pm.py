"""Move data from the retired parallel PM doctypes into native Project/Task, then remove them.

Idempotent: does nothing on sites that never had the old tables. Data is migrated first and
a doctype is dropped only after its data was copied without error.
"""

import frappe

from frappe_pm.native import create_native_fields

KEEP = {"Agile Sprint", "Agile Epic"}
STATUS = {
    "Backlog": "Open",
    "Open": "Open",
    "In Progress": "Working",
    "In Review": "Pending Review",
    "Blocked": "Open",
    "Completed": "Completed",
    "Cancelled": "Cancelled",
}
PRIORITY = {"Critical": "Urgent", "Urgent": "Urgent", "High": "High", "Medium": "Medium", "Low": "Low"}
TYPE = {"Story": "Story", "Bug": "Bug", "Epic": "Epic"}
SPRINT_STATUS = {"Planned": "Planned", "Active": "Active", "Completed": "Closed", "Closed": "Closed"}
EPIC_STATUS = {"Open": "Open", "In Progress": "In Progress", "Done": "Done", "Completed": "Done"}
DROP_RECORDS = (
    (
        "Workflow",
        ["PM Task Status", "PM Timesheet Approval", "PM Budget Approval", "PM Change Request Approval"],
    ),
    ("Assignment Rule", ["PM Task Round Robin"]),
    ("Kanban Board", ["PM Task Board"]),
    ("Dashboard", ["PM Project Health"]),
    ("Workspace", ["Frappe PM", "PM My Work", "PM Portfolio"]),
    ("Page", ["pm-sprint-planning"]),
    ("Role", ["PM Admin", "PM Viewer", "PM Client"]),
)


def _rows(doctype, fields):
    if not frappe.db.table_exists(doctype):
        return []
    return frappe.get_all(doctype, fields=fields, limit_page_length=0)


def _migrate():
    projects = {}
    for p in _rows(
        "PM Project", ["name", "project_name", "status", "project_manager", "start_date", "end_date"]
    ):
        found = frappe.db.get_value("Project", {"project_name": p.project_name})
        if not found:
            doc = frappe.get_doc(
                {
                    "doctype": "Project",
                    "project_name": p.project_name,
                    "expected_start_date": p.start_date,
                    "expected_end_date": p.end_date,
                    "pm_lead": p.project_manager,
                }
            )
            found = doc.insert(ignore_permissions=True, ignore_mandatory=True).name
        projects[p.name] = found

    sprints = {}
    for s in _rows(
        "PM Sprint", ["name", "sprint_name", "project", "status", "goal", "start_date", "end_date"]
    ):
        if not frappe.db.exists("Agile Sprint", s.name) and projects.get(s.project):
            frappe.get_doc(
                {
                    "doctype": "Agile Sprint",
                    "sprint_name": s.sprint_name,
                    "project": projects[s.project],
                    "status": SPRINT_STATUS.get(s.status, "Planned"),
                    "goal": s.goal,
                    "start_date": s.start_date,
                    "end_date": s.end_date,
                }
            ).insert(ignore_permissions=True)
        sprints[s.name] = frappe.db.get_value(
            "Agile Sprint", {"sprint_name": s.sprint_name, "project": projects.get(s.project)}
        )

    epics = {}
    for e in _rows("PM Epic", ["name", "epic_name", "project", "status", "color"]):
        if projects.get(e.project):
            doc = frappe.get_doc(
                {
                    "doctype": "Agile Epic",
                    "epic_name": e.epic_name,
                    "project": projects[e.project],
                    "status": EPIC_STATUS.get(e.status, "Open"),
                    "color": e.color,
                }
            ).insert(ignore_permissions=True)
            epics[e.name] = doc.name

    fields = [
        "name",
        "subject",
        "project",
        "task_type",
        "status",
        "priority",
        "sprint",
        "epic",
        "start_date",
        "due_date",
        "estimated_hours",
        "story_points",
        "backlog_rank",
        "description",
    ]
    for t in _rows("PM Task", fields):
        frappe.get_doc(
            {
                "doctype": "Task",
                "subject": t.subject,
                "project": projects.get(t.project),
                "status": STATUS.get(t.status, "Open"),
                "priority": PRIORITY.get(t.priority, "Medium"),
                "exp_start_date": t.start_date,
                "exp_end_date": t.due_date,
                "expected_time": t.estimated_hours or 0,
                "description": t.description,
                "pm_issue_type": TYPE.get(t.task_type, "Task"),
                "pm_story_points": t.story_points,
                "pm_rank": t.backlog_rank,
                "pm_sprint": sprints.get(t.sprint),
                "pm_epic": epics.get(t.epic),
            }
        ).insert(ignore_permissions=True, ignore_mandatory=True)


def _our_doctypes():
    return [
        d
        for d in frappe.get_all("DocType", filters={"module": "Frappe PM", "custom": 0}, pluck="name")
        if d not in KEEP
    ]


def execute():
    create_native_fields()
    doctypes = _our_doctypes()
    if not doctypes:
        return
    _migrate()  # raises before anything is dropped if data cannot be copied
    for dt in doctypes:
        frappe.delete_doc("DocType", dt, force=True, ignore_missing=True)
    for dt in ("Report", "Notification", "Number Card", "Dashboard Chart"):
        for name in frappe.get_all(dt, filters={"name": ["like", "PM %"]}, pluck="name"):
            frappe.delete_doc(dt, name, force=True, ignore_missing=True)
    for dt, names in DROP_RECORDS:
        for name in names:
            if frappe.db.exists(dt, name):
                frappe.delete_doc(dt, name, force=True, ignore_missing=True)
    frappe.db.delete("Custom Field", {"dt": "File", "fieldname": "pm_shared_with_client"})
    frappe.clear_cache()
