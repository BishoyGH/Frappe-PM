import json

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from frappe_pm.utils import report_limit


def working_days(start, end):
    """Monday to Friday days in the range, both ends included."""
    from frappe.utils import add_days

    n, d, end = 0, getdate(start), getdate(end)
    while d <= end:
        n += d.weekday() < 5
        d = add_days(d, 1)
    return n


def execute(filters=None):
    filters = filters or {}
    if not filters.get("sprint"):
        frappe.throw(_("Please select a Sprint"))
    sprint = frappe.get_doc("PM Sprint", filters["sprint"])
    days = working_days(sprint.start_date, sprint.end_date)
    tasks = frappe.get_all(
        "PM Task",
        {"sprint": sprint.name, "status": ["!=", "Cancelled"]},
        ["name", "estimated_hours", "story_points", "_assign"],
        limit_page_length=report_limit(),
    )
    committed = {}
    for t in tasks:
        users = json.loads(t._assign or "[]") or [None]
        for u in users:
            row = committed.setdefault(u, {"tasks": 0, "hours": 0.0, "points": 0.0})
            row["tasks"] += 1
            row["hours"] += flt(t.estimated_hours) / len(users)
            row["points"] += flt(t.story_points) / len(users)
    caps = {
        p.user: flt(p.weekly_capacity_hours) or 40
        for p in frappe.get_all(
            "PM Resource Profile", fields=["user", "weekly_capacity_hours"], limit_page_length=0
        )
    }
    rows = []
    for user, c in sorted(committed.items(), key=lambda kv: (kv[0] is None, kv[0] or "")):
        cap_hours = round(caps.get(user, 40) / 5 * days, 1) if user else 0
        rows.append(
            {
                "user": user,
                "tasks": c["tasks"],
                "points": round(c["points"], 1),
                "committed_hours": round(c["hours"], 1),
                "capacity_hours": cap_hours,
                "remaining_hours": round(cap_hours - c["hours"], 1) if user else None,
                "load": round(c["hours"] / cap_hours * 100, 1) if cap_hours else 0,
                "status": (
                    _("Unassigned")
                    if not user
                    else _("Over capacity")
                    if c["hours"] > cap_hours
                    else _("Within capacity")
                ),
            }
        )
    columns = [
        {"label": _("Member"), "fieldname": "user", "fieldtype": "Link", "options": "User", "width": 200},
        {"label": _("Tasks"), "fieldname": "tasks", "fieldtype": "Int", "width": 80},
        {"label": _("Story Points"), "fieldname": "points", "fieldtype": "Float", "width": 110},
        {"label": _("Committed Hours"), "fieldname": "committed_hours", "fieldtype": "Float", "width": 130},
        {"label": _("Capacity Hours"), "fieldname": "capacity_hours", "fieldtype": "Float", "width": 120},
        {"label": _("Remaining Hours"), "fieldname": "remaining_hours", "fieldtype": "Float", "width": 130},
        {"label": _("Load %"), "fieldname": "load", "fieldtype": "Percent", "width": 90},
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 130},
    ]
    named = [r for r in rows if r["user"]]
    chart = {
        "data": {
            "labels": [r["user"] for r in named],
            "datasets": [
                {"name": _("Committed"), "values": [r["committed_hours"] for r in named]},
                {"name": _("Capacity"), "values": [r["capacity_hours"] for r in named]},
            ],
        },
        "type": "bar",
    }
    summary = [
        {"label": _("Working Days"), "value": days, "datatype": "Int"},
        {"label": _("Capacity Points"), "value": cint(sprint.capacity_points), "datatype": "Int"},
        {
            "label": _("Committed Points"),
            "value": round(sum(r["points"] for r in rows), 1),
            "datatype": "Float",
            "indicator": "red"
            if sprint.capacity_points and sum(r["points"] for r in rows) > flt(sprint.capacity_points)
            else "green",
        },
    ]
    return columns, rows, None, chart, summary
