"""Backlog and sprint planning on native Task, Agile Sprint and Agile Epic."""

import frappe
from frappe import _
from frappe.utils import flt

DONE = ("Completed", "Cancelled")
FIELDS = [
    "name",
    "subject",
    "status",
    "priority",
    "pm_issue_type",
    "pm_story_points",
    "pm_sprint",
    "pm_epic",
    "pm_rank",
]


def _check(project, perm="write"):
    if not frappe.has_permission("Project", perm, project):
        frappe.throw(_("Not permitted"), frappe.PermissionError)


def _total(rows):
    return sum(flt(r.get("pm_story_points")) for r in rows)


@frappe.whitelist()
def get_planning_data(project):
    _check(project, "read")
    tasks = frappe.get_all(
        "Task",
        filters={"project": project, "status": ["not in", list(DONE)]},
        fields=FIELDS,
        order_by="pm_rank asc, creation asc",
    )
    sprints = frappe.get_all(
        "Agile Sprint",
        filters={"project": project, "status": ["in", ["Planned", "Active"]]},
        fields=["name", "sprint_name", "status", "goal", "start_date", "end_date"],
        order_by="start_date asc, creation asc",
    )
    for s in sprints:
        s["tasks"] = [t for t in tasks if t.pm_sprint == s.name]
        s["points"] = _total(s["tasks"])
    backlog = [t for t in tasks if not t.pm_sprint]
    return {"sprints": sprints, "backlog": backlog, "backlog_points": _total(backlog)}


@frappe.whitelist()
def move_task(task, sprint=None, before=None):
    """Put `task` into `sprint` (empty = backlog), placed before task `before` (or last)."""
    doc = frappe.get_doc("Task", task)
    _check(doc.project)
    if sprint and frappe.db.get_value("Agile Sprint", sprint, "project") != doc.project:
        frappe.throw(_("Sprint belongs to another project"))
    doc.pm_sprint = sprint or None
    doc.save()
    return reorder(doc.project, task, before)


def reorder(project, task, before=None):
    ids = frappe.get_all(
        "Task",
        filters={"project": project, "name": ["!=", task]},
        order_by="pm_rank asc, creation asc",
        pluck="name",
    )
    ids.insert(ids.index(before) if before in ids else len(ids), task)
    for i, name in enumerate(ids, 1):
        frappe.db.set_value("Task", name, "pm_rank", i, update_modified=False)
    return ids


@frappe.whitelist()
def start_sprint(sprint):
    doc = frappe.get_doc("Agile Sprint", sprint)
    _check(doc.project)
    if doc.status != "Planned":
        frappe.throw(_("Only a planned sprint can be started"))
    doc.status = "Active"
    doc.save()
    return doc.status


@frappe.whitelist()
def complete_sprint(sprint, move_to=None):
    """Close sprint. Unfinished tasks go to sprint `move_to`, or back to the backlog."""
    doc = frappe.get_doc("Agile Sprint", sprint)
    _check(doc.project)
    if doc.status != "Active":
        frappe.throw(_("Only an active sprint can be completed"))
    if move_to and frappe.db.get_value("Agile Sprint", move_to, "project") != doc.project:
        frappe.throw(_("Sprint belongs to another project"))
    moved = frappe.get_all(
        "Task", filters={"pm_sprint": sprint, "status": ["not in", list(DONE)]}, pluck="name"
    )
    for t in moved:
        frappe.db.set_value("Task", t, "pm_sprint", move_to or None)
    doc.status = "Closed"
    doc.save()
    return {"moved": len(moved)}
