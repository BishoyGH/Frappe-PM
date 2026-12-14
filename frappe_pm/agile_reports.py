"""Five agile reports on native Task: burndown, sprint report, velocity, created vs resolved, workload."""

import json

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, getdate, today

from frappe_pm.backlog import DONE


def _col(fieldname, label, fieldtype="Data", width=120, options=None):
    return {
        "fieldname": fieldname,
        "label": _(label),
        "fieldtype": fieldtype,
        "width": width,
        "options": options,
    }


def _tasks(**filters):
    return frappe.get_all(
        "Task",
        filters=filters,
        fields=[
            "name",
            "subject",
            "status",
            "pm_story_points as points",
            "completed_on",
            "creation",
            "_assign",
        ],
    )


def _is_done(t):
    return t.status == "Completed"


def sprint_burndown(filters=None):
    """Remaining story points per day against the ideal line."""
    sprint = frappe.get_doc("Agile Sprint", (filters or {}).get("sprint"))
    tasks = _tasks(pm_sprint=sprint.name)
    total = sum(t.points or 0 for t in tasks)
    start = getdate(sprint.start_date or today())
    end = getdate(sprint.end_date or add_days(start, 13))
    days = max(date_diff(end, start), 1)
    rows = []
    for i in range(days + 1):
        day = add_days(start, i)
        remaining = None
        if day <= getdate(today()):
            remaining = sum(
                t.points or 0
                for t in tasks
                if not (_is_done(t) and t.completed_on and getdate(t.completed_on) <= day)
            )
        rows.append({"day": day, "ideal": round(total * (1 - i / days), 2), "remaining": remaining})
    columns = [
        _col("day", "Day", "Date"),
        _col("ideal", "Ideal", "Float"),
        _col("remaining", "Remaining Points", "Float", 150),
    ]
    chart = {
        "data": {
            "labels": [str(r["day"]) for r in rows],
            "datasets": [
                {"name": _("Ideal"), "values": [r["ideal"] for r in rows]},
                {"name": _("Remaining"), "values": [r["remaining"] or 0 for r in rows]},
            ],
        },
        "type": "line",
    }
    return columns, rows, None, chart


def sprint_report(filters=None):
    """Completed and not completed work in a sprint, with point totals."""
    sprint = (filters or {}).get("sprint")
    rows = []
    done = open_ = 0.0
    for t in _tasks(pm_sprint=sprint):
        pts = t.points or 0
        if _is_done(t):
            done += pts
        else:
            open_ += pts
        rows.append(
            {
                "task": t.name,
                "subject": t.subject,
                "status": t.status,
                "points": pts,
                "result": _("Completed") if _is_done(t) else _("Not completed"),
            }
        )
    rows.sort(key=lambda r: (r["result"] != _("Completed"), r["task"]))
    columns = [
        _col("task", "Task", "Link", 110, "Task"),
        _col("subject", "Summary", width=280),
        _col("status", "Status"),
        _col("points", "Points", "Float", 80),
        _col("result", "Result"),
    ]
    summary = [
        {"label": _("Completed points"), "value": done, "datatype": "Float", "indicator": "green"},
        {"label": _("Not completed points"), "value": open_, "datatype": "Float", "indicator": "orange"},
    ]
    chart = {
        "data": {"labels": [_("Completed"), _("Not completed")], "datasets": [{"values": [done, open_]}]},
        "type": "donut",
    }
    return columns, rows, None, chart, summary


def velocity(filters=None):
    """Committed vs completed points for the last closed sprints of a project."""
    f = filters or {}
    sprints = frappe.get_all(
        "Agile Sprint",
        filters={"project": f.get("project"), "status": "Closed"},
        fields=["name", "sprint_name", "end_date"],
        order_by="end_date desc, creation desc",
        limit=int(f.get("limit") or 8),
    )[::-1]
    rows = []
    for s in sprints:
        tasks = _tasks(pm_sprint=s.name)
        rows.append(
            {
                "sprint": s.name,
                "sprint_name": s.sprint_name,
                "committed": sum(t.points or 0 for t in tasks),
                "completed": sum(t.points or 0 for t in tasks if _is_done(t)),
            }
        )
    columns = [
        _col("sprint", "Sprint", "Link", 110, "Agile Sprint"),
        _col("sprint_name", "Name", width=200),
        _col("committed", "Committed", "Float"),
        _col("completed", "Completed", "Float"),
    ]
    chart = {
        "data": {
            "labels": [r["sprint_name"] for r in rows],
            "datasets": [
                {"name": _("Committed"), "values": [r["committed"] for r in rows]},
                {"name": _("Completed"), "values": [r["completed"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart


def created_vs_resolved(filters=None):
    """Tasks created and resolved per day over a date range."""
    f = filters or {}
    to_date = getdate(f.get("to_date") or today())
    from_date = getdate(f.get("from_date") or add_days(to_date, -29))
    base = {"project": f.get("project")} if f.get("project") else {}
    created, resolved = {}, {}
    for t in _tasks(**base):
        c = getdate(t.creation)
        created[c] = created.get(c, 0) + 1
        if _is_done(t) and t.completed_on:
            r = getdate(t.completed_on)
            resolved[r] = resolved.get(r, 0) + 1
    rows = []
    for i in range(date_diff(to_date, from_date) + 1):
        d = add_days(from_date, i)
        rows.append({"day": d, "created": created.get(d, 0), "resolved": resolved.get(d, 0)})
    columns = [
        _col("day", "Day", "Date"),
        _col("created", "Created", "Int"),
        _col("resolved", "Resolved", "Int"),
    ]
    chart = {
        "data": {
            "labels": [str(r["day"]) for r in rows],
            "datasets": [
                {"name": _("Created"), "values": [r["created"] for r in rows]},
                {"name": _("Resolved"), "values": [r["resolved"] for r in rows]},
            ],
        },
        "type": "line",
    }
    return columns, rows, None, chart


def workload(filters=None):
    """Open tasks and open story points per assignee."""
    f = filters or {}
    base = {"status": ["not in", list(DONE)]}
    if f.get("project"):
        base["project"] = f["project"]
    if f.get("sprint"):
        base["pm_sprint"] = f["sprint"]
    per = {}
    for t in _tasks(**base):
        users = json.loads(t._assign or "[]") or [None]
        for u in users:
            row = per.setdefault(u, {"user": u or _("Unassigned"), "tasks": 0, "points": 0})
            row["tasks"] += 1
            row["points"] += t.points or 0
    rows = sorted(per.values(), key=lambda r: -r["points"])
    columns = [
        _col("user", "Assignee", width=220),
        _col("tasks", "Open Tasks", "Int"),
        _col("points", "Open Points", "Float"),
    ]
    chart = {
        "data": {
            "labels": [r["user"] for r in rows],
            "datasets": [{"name": _("Open points"), "values": [r["points"] for r in rows]}],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
