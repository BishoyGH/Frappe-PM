"""Epic roadmap: a timeline of Agile Epics with progress from story points."""

import frappe
from frappe import _
from frappe.utils import getdate

DONE = "Completed"


def _check(project):
    if not frappe.has_permission("Project", "read", project):
        frappe.throw(_("Not permitted"), frappe.PermissionError)


def _progress(tasks):
    total = sum(t.pm_story_points or 0 for t in tasks)
    done = sum(t.pm_story_points or 0 for t in tasks if t.status == DONE)
    if total:
        return round(done * 100 / total)
    return round(sum(t.status == DONE for t in tasks) * 100 / len(tasks)) if tasks else 0


@frappe.whitelist()
def get_roadmap(project):
    _check(project)
    epics = frappe.get_all(
        "Agile Epic",
        filters={"project": project},
        fields=["name", "epic_name", "status", "color", "start_date", "end_date"],
        order_by="start_date asc, creation asc",
    )
    tasks = frappe.get_all(
        "Task",
        filters={"project": project, "pm_epic": ["in", [e.name for e in epics] or [""]]},
        fields=["name", "subject", "status", "pm_epic", "pm_story_points"],
    )
    for e in epics:
        mine = [t for t in tasks if t.pm_epic == e.name]
        e["progress"] = _progress(mine)
        e["task_count"] = len(mine)
    sprints = frappe.get_all(
        "Agile Sprint",
        filters={"project": project, "start_date": ["is", "set"]},
        fields=["name", "sprint_name", "status", "start_date", "end_date"],
        order_by="start_date asc",
    )
    dated = [getdate(d) for e in epics for d in (e.start_date, e.end_date) if d]
    dated += [getdate(d) for s in sprints for d in (s.start_date, s.end_date) if d]
    return {
        "epics": epics,
        "sprints": sprints,
        "start": str(min(dated)) if dated else None,
        "end": str(max(dated)) if dated else None,
    }


@frappe.whitelist()
def get_epic_tasks(epic):
    project = frappe.db.get_value("Agile Epic", epic, "project")
    _check(project)
    return frappe.get_all(
        "Task",
        filters={"pm_epic": epic},
        fields=["name", "subject", "status", "pm_story_points"],
        order_by="pm_rank asc, creation asc",
    )
