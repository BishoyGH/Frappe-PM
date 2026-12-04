import frappe
from frappe import _
from frappe.utils import add_days, date_diff, flt, getdate, nowdate

from frappe_pm.flow import first_reached, load_timelines
from frappe_pm.utils import report_limit


def percentile(values, p):
    """Nearest-rank percentile (p in 0-100) of a list of numbers; None when empty."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, -(-len(ordered) * p // 100))
    return ordered[int(rank) - 1]


def lead_and_cycle(created, completed, started):
    """Lead time = created to completed; cycle time = started to completed (days, never negative)."""
    done = getdate(completed)
    lead = max(date_diff(done, getdate(created)), 0)
    cycle = max(date_diff(done, getdate(started)), 0) if started else None
    return lead, cycle


def stats(values):
    values = [v for v in values if v is not None]
    if not values:
        return {"avg": 0, "median": 0, "p85": 0}
    return {
        "avg": round(sum(values) / len(values), 1),
        "median": percentile(values, 50),
        "p85": percentile(values, 85),
    }


def execute(filters=None):
    filters = frappe._dict(filters or {})
    days = max(1, min(int(filters.get("days") or 90), 3650))
    flt_ = {"status": "Completed", "completed_on": [">=", add_days(nowdate(), -days)]}
    if filters.get("project"):
        flt_["project"] = filters.project
    tasks = frappe.get_list(
        "PM Task",
        filters=flt_,
        fields=["name", "subject", "project", "creation", "status", "start_date", "completed_on"],
        order_by="completed_on asc",
        limit_page_length=report_limit(),
    )
    timelines = load_timelines(tasks)
    rows = []
    for t in tasks:
        started = first_reached(timelines[t.name], "In Progress") or t.start_date
        lead, cycle = lead_and_cycle(t.creation, t.completed_on, started)
        rows.append(
            {
                "task": t.name,
                "subject": t.subject,
                "project": t.project,
                "created": getdate(t.creation),
                "started": started,
                "completed": t.completed_on,
                "lead_days": lead,
                "cycle_days": cycle,
            }
        )
    columns = [
        {"label": _("Task"), "fieldname": "task", "fieldtype": "Link", "options": "PM Task", "width": 130},
        {"label": _("Subject"), "fieldname": "subject", "fieldtype": "Data", "width": 240},
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 150,
        },
        {"label": _("Created"), "fieldname": "created", "fieldtype": "Date", "width": 100},
        {"label": _("Started"), "fieldname": "started", "fieldtype": "Date", "width": 100},
        {"label": _("Completed"), "fieldname": "completed", "fieldtype": "Date", "width": 100},
        {"label": _("Lead Time (days)"), "fieldname": "lead_days", "fieldtype": "Int", "width": 130},
        {"label": _("Cycle Time (days)"), "fieldname": "cycle_days", "fieldtype": "Int", "width": 140},
    ]
    lead = stats([r["lead_days"] for r in rows])
    cycle = stats([r["cycle_days"] for r in rows])
    summary = [
        {"label": _("Tasks Completed"), "value": len(rows), "indicator": "Blue"},
        {"label": _("Avg Lead Time"), "value": flt(lead["avg"]), "datatype": "Float", "indicator": "Blue"},
        {"label": _("Avg Cycle Time"), "value": flt(cycle["avg"]), "datatype": "Float", "indicator": "Green"},
        {
            "label": _("Cycle Time (85th pct)"),
            "value": flt(cycle["p85"]),
            "datatype": "Float",
            "indicator": "Orange",
        },
    ]
    shown = rows[-20:]
    chart = {
        "data": {
            "labels": [r["task"] for r in shown],
            "datasets": [
                {"name": _("Lead Time"), "values": [r["lead_days"] for r in shown]},
                {"name": _("Cycle Time"), "values": [r["cycle_days"] or 0 for r in shown]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart, summary
