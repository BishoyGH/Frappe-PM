"""Kanban board on native Task status, scoped to the active sprint."""

import frappe
from frappe import _

# Default workflow: To Do -> In Progress -> In Review -> Done, plus back-steps.
COLUMNS = [
    {"status": "Open", "label": "To Do"},
    {"status": "Working", "label": "In Progress"},
    {"status": "Pending Review", "label": "In Review"},
    {"status": "Completed", "label": "Done"},
]
STATUSES = [c["status"] for c in COLUMNS]
TRANSITIONS = {s: [t for t in STATUSES if t != s] for s in STATUSES}
FIELDS = [
    "name",
    "subject",
    "status",
    "priority",
    "pm_issue_type",
    "pm_story_points",
    "pm_sprint",
    "pm_epic",
    "_assign",
]


def _check(project, perm="read"):
    if not frappe.has_permission("Project", perm, project):
        frappe.throw(_("Not permitted"), frappe.PermissionError)


def _assignees(row):
    return frappe.parse_json(row.get("_assign") or "[]")


@frappe.whitelist()
def get_board(project, sprint=None, assignee=None, epic=None, issue_type=None):
    """Columns with tasks. Defaults to the active sprint; sprint='all' shows every sprint."""
    _check(project)
    sprints = frappe.get_all(
        "Agile Sprint",
        filters={"project": project, "status": ["in", ["Planned", "Active"]]},
        fields=["name", "sprint_name", "status"],
        order_by="start_date asc, creation asc",
    )
    if not sprint:
        active = [s.name for s in sprints if s.status == "Active"]
        sprint = active[0] if active else "all"
    filters = {"project": project, "status": ["in", STATUSES]}
    if sprint != "all":
        filters["pm_sprint"] = sprint
    if epic:
        filters["pm_epic"] = epic
    if issue_type:
        filters["pm_issue_type"] = issue_type
    tasks = frappe.get_all("Task", filters=filters, fields=FIELDS, order_by="pm_rank asc, creation asc")
    if assignee:
        tasks = [t for t in tasks if assignee in _assignees(t)]
    for t in tasks:
        t["assignees"] = _assignees(t)
    columns = [dict(c, tasks=[t for t in tasks if t.status == c["status"]]) for c in COLUMNS]
    epics = frappe.get_all("Agile Epic", filters={"project": project}, fields=["name", "epic_name"])
    return {"sprint": sprint, "sprints": sprints, "columns": columns, "epics": epics}


@frappe.whitelist()
def move_card(task, status):
    """Change a task's status when the default workflow allows it."""
    doc = frappe.get_doc("Task", task)
    _check(doc.project, "write")
    if status not in STATUSES:
        frappe.throw(_("Unknown status {0}").format(status))
    if doc.status != status:
        if status not in TRANSITIONS.get(doc.status, STATUSES):
            frappe.throw(_("Cannot move from {0} to {1}").format(doc.status, status))
        doc.status = status
        doc.save()
    return doc.status
