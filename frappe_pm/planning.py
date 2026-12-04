"""Backlog and sprint planning API (``/api/method/frappe_pm.planning.<name>``)."""

import json

import frappe
from frappe import _
from frappe.utils import cint, getdate

BOARD_STATUSES = ["Open", "In Progress", "In Review", "Blocked", "Completed"]
CLOSED = ("Completed", "Cancelled")
TASK_FIELDS = ["name", "subject", "status", "priority", "story_points", "backlog_rank", "sprint", "due_date"]


def _points(tasks):
    return sum(cint(t.get("story_points")) for t in tasks)


def _tasks(project, sprint=None):
    """Tasks of a project that sit in ``sprint`` (or in no sprint), readable by the current user."""
    flt = {"project": project, "status": ["not in", list(CLOSED)]}
    flt["sprint"] = sprint if sprint else ["is", "not set"]
    return frappe.get_list(
        "PM Task",
        filters=flt,
        fields=TASK_FIELDS,
        order_by="backlog_rank asc, creation asc",
        limit_page_length=500,
    )


@frappe.whitelist()
def get_planning(project, sprint=None):
    """Backlog, the sprint being planned and the sprints that can be planned into."""
    frappe.get_doc("PM Project", project).check_permission("read")
    sprints = frappe.get_list(
        "PM Sprint",
        filters={"project": project, "status": ["in", ["Planned", "Active"]]},
        fields=["name", "sprint_name", "status", "start_date", "end_date", "capacity_points", "goal"],
        order_by="start_date asc",
    )
    if sprint and sprint not in {s.name for s in sprints}:
        frappe.throw(_("Sprint {0} is not open for planning").format(sprint))
    if not sprint and sprints:
        sprint = next((s.name for s in sprints if s.status == "Planned"), sprints[0].name)
    backlog = _tasks(project)
    in_sprint = _tasks(project, sprint) if sprint else []
    current = next((s for s in sprints if s.name == sprint), None)
    capacity = cint(current.capacity_points) if current else 0
    committed = _points(in_sprint)
    return {
        "sprints": sprints,
        "sprint": sprint,
        "backlog": backlog,
        "sprint_tasks": in_sprint,
        "capacity": capacity,
        "committed": committed,
        "over_capacity": bool(capacity and committed > capacity),
    }


@frappe.whitelist()
def move_task(task, sprint=None, position=None):
    """Plan a task into ``sprint``, or send it back to the backlog when ``sprint`` is empty."""
    doc = frappe.get_doc("PM Task", task)
    doc.check_permission("write")
    values = {"sprint": None}
    if sprint:
        target = frappe.get_doc("PM Sprint", sprint)
        if target.project != doc.project:
            frappe.throw(_("Sprint {0} belongs to another project").format(sprint))
        if target.status == "Completed":
            frappe.throw(_("Cannot plan into a completed sprint"))
        values = {"sprint": sprint, "status": "Open" if doc.status == "Backlog" else doc.status}
    elif doc.status == "Open":
        values["status"] = "Backlog"
    # set directly: planning is a bulk reshuffle, not a workflow transition (same as completing a sprint)
    frappe.db.set_value("PM Task", doc.name, values)
    doc.update(values)
    if position is not None:
        reorder(doc.project, sprint, _ordered(doc.project, sprint, doc.name, cint(position)))
    return {"task": doc.name, "sprint": doc.sprint, "status": doc.status}


def _ordered(project, sprint, task, position):
    names = [t.name for t in _tasks(project, sprint) if t.name != task]
    names.insert(max(0, min(position, len(names))), task)
    return names


@frappe.whitelist()
def reorder(project, sprint, tasks):
    """Persist drag order: ``tasks`` is the full list of names in their new order."""
    names = frappe.parse_json(tasks) if isinstance(tasks, str) else tasks
    for rank, name in enumerate(names, start=1):
        if frappe.db.get_value("PM Task", name, "project") != project:
            frappe.throw(_("Task {0} does not belong to project {1}").format(name, project))
        frappe.get_doc("PM Task", name).check_permission("write")
        frappe.db.set_value("PM Task", name, "backlog_rank", rank, update_modified=False)
    return len(names)


@frappe.whitelist()
def get_board(sprint):
    """Scrum board: the sprint's tasks grouped by status column."""
    doc = frappe.get_doc("PM Sprint", sprint)
    doc.check_permission("read")
    tasks = frappe.get_list(
        "PM Task",
        filters={"sprint": sprint, "status": ["!=", "Cancelled"]},
        fields=TASK_FIELDS + ["progress"],
        order_by="backlog_rank asc, creation asc",
        limit_page_length=500,
    )
    columns = [
        {
            "status": s,
            "tasks": [t for t in tasks if t.status == s or (s == "Open" and t.status == "Backlog")],
        }
        for s in BOARD_STATUSES
    ]
    for c in columns:
        c["points"] = _points(c["tasks"])
    return {"sprint": doc.name, "sprint_name": doc.sprint_name, "goal": doc.goal, "columns": columns}


def _schedule_tasks(project):
    from frappe.utils import date_diff

    rows = frappe.get_all(
        "PM Task",
        filters={
            "project": project,
            "status": ["not in", ["Cancelled"]],
            "start_date": ["is", "set"],
            "due_date": ["is", "set"],
        },
        fields=["name", "subject", "start_date", "due_date", "status"],
    )
    names = {r.name for r in rows}
    deps = {}
    for d in frappe.get_all(
        "PM Task Dependency",
        filters={"parenttype": "PM Task", "parent": ["in", list(names) or [""]]},
        fields=["parent", "depends_on_task", "lag_days"],
    ):
        deps.setdefault(d.parent, []).append((d.depends_on_task, cint(d.lag_days)))
    return rows, deps, date_diff


def _project_insights(project):
    from frappe_pm.graph import critical_path

    rows, deps, date_diff = _schedule_tasks(project)
    tasks = {
        r.name: {"duration": max(date_diff(r.due_date, r.start_date) + 1, 1), "deps": deps.get(r.name, [])}
        for r in rows
    }
    slack = critical_path(tasks)
    linked = {n for n in tasks if deps.get(n)} | {d for v in deps.values() for d, _l in v}
    critical = [n for n in tasks if slack[n] == 0 and n in linked]
    baseline = {}
    snap = frappe.get_all(
        "PM Baseline",
        filters={"project": project},
        fields=["name", "title", "snapshot"],
        order_by="creation desc",
        limit=1,
    )
    if snap:
        for t in json.loads(snap[0].snapshot or "[]"):
            if t.get("start_date") and t.get("due_date"):
                baseline[t["name"]] = {"start": t["start_date"], "end": t["due_date"]}
    return critical, baseline


@frappe.whitelist()
def gantt_insights(projects):
    """Critical path task names and baseline dates per task, for the Gantt view."""
    projects = frappe.parse_json(projects)
    critical, baseline = [], {}
    for project in projects[:20]:
        if not frappe.has_permission("PM Project", "read", project):
            continue
        c, b = _project_insights(project)
        critical += c
        baseline.update(b)
    return {"critical": critical, "baseline": baseline}


@frappe.whitelist()
def auto_schedule(project):
    """Move open tasks later so they start after their predecessors finish. Returns moved tasks."""
    from frappe.utils import add_days

    from frappe_pm.graph import forward_schedule

    rows, deps, date_diff = _schedule_tasks(project)
    if not rows:
        return []
    origin = min(getdate(r.start_date) for r in rows)
    info = {r.name: r for r in rows}
    tasks = {
        r.name: {
            "start": date_diff(r.start_date, origin),
            "duration": max(date_diff(r.due_date, r.start_date) + 1, 1),
            "deps": deps.get(r.name, []),
        }
        for r in rows
    }
    moved = []
    for name, new_start in forward_schedule(tasks).items():
        r = info[name]
        if r.status == "Completed":
            continue
        doc = frappe.get_doc("PM Task", name)
        doc.check_permission("write")
        doc.start_date = add_days(origin, new_start)
        doc.due_date = add_days(doc.start_date, tasks[name]["duration"] - 1)
        doc.save()
        moved.append(
            {"name": name, "subject": r.subject, "start_date": doc.start_date, "due_date": doc.due_date}
        )
    return moved
