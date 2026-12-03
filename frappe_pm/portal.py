"""Read-only client portal helpers. Clients only see non-archived projects they are a member of."""

import frappe
from frappe import _

PROJECT_FIELDS = ["name", "project_name", "status", "health", "percent_complete", "start_date", "end_date"]


def client_projects(user=None):
    user = user or frappe.session.user
    if user == "Guest":
        return []
    names = frappe.get_all(
        "PM Project Member", filters={"user": user, "parenttype": "PM Project"}, pluck="parent"
    )
    if not names:
        return []
    return frappe.get_all(
        "PM Project",
        filters={"name": ["in", names], "is_archived": 0},
        fields=PROJECT_FIELDS,
        order_by="modified desc",
        ignore_permissions=True,
    )


def project_detail(project, user=None):
    user = user or frappe.session.user
    if project not in {p.name for p in client_projects(user)}:
        frappe.throw(_("You are not allowed to view this project"), frappe.PermissionError)
    doc = frappe.db.get_value("PM Project", project, PROJECT_FIELDS, as_dict=True)
    doc["milestones"] = frappe.get_all(
        "PM Milestone",
        {"project": project},
        ["name", "milestone_name", "status", "due_date"],
        order_by="due_date",
        ignore_permissions=True,
    )
    doc["tasks"] = frappe.get_all(
        "PM Task",
        {"project": project, "status": ["!=", "Cancelled"]},
        ["name", "subject", "status", "due_date", "progress"],
        order_by="due_date",
        ignore_permissions=True,
    )
    return doc


@frappe.whitelist()
def my_projects():
    return client_projects()


@frappe.whitelist()
def get_project(project):
    return project_detail(project)


@frappe.whitelist()
def submit_request(project, title, description=None, priority="Medium"):
    """Client request: creates a PM Issue on a project the client belongs to."""
    if project not in {p.name for p in client_projects()}:
        frappe.throw(_("You are not allowed to submit requests to this project"), frappe.PermissionError)
    if not (title or "").strip():
        frappe.throw(_("Title is required"))
    issue = frappe.get_doc(
        {
            "doctype": "PM Issue",
            "title": title.strip()[:140],
            "project": project,
            "priority": priority,
            "description": frappe.utils.escape_html(description or ""),
        }
    )
    issue.insert(ignore_permissions=True)
    return issue.name
