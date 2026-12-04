import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate

from frappe_pm.utils import report_limit

WEEKS = 12


def week_start(d):
    """Monday of the week containing d."""
    d = getdate(d)
    return add_days(d, -d.weekday())


def bucket_weeks(created, completed, today=None, weeks=WEEKS):
    """Count created and completed dates per week for the last `weeks` weeks (oldest first)."""
    first = add_days(week_start(today or nowdate()), -7 * (weeks - 1))
    starts = [add_days(first, 7 * i) for i in range(weeks)]
    out = {s: {"week": s, "created": 0, "completed": 0} for s in starts}
    for key, dates in (("created", created), ("completed", completed)):
        for d in dates:
            if d:
                w = week_start(d)
                if w in out:
                    out[w][key] += 1
    rows = [out[s] for s in starts]
    for r in rows:
        r["net"] = r["completed"] - r["created"]
    for i, r in enumerate(rows):
        window = rows[max(0, i - 3) : i + 1]
        r["avg_completed"] = round(sum(x["completed"] for x in window) / len(window), 1)
    return rows


def execute(filters=None):
    filters = frappe._dict(filters or {})
    flt_ = {"project": filters.project} if filters.get("project") else {}
    since = add_days(week_start(nowdate()), -7 * (WEEKS - 1))
    tasks = frappe.get_list(
        "PM Task",
        filters=flt_,
        fields=["creation", "completed_on"],
        limit_page_length=report_limit(),
    )
    created = [t.creation for t in tasks if getdate(t.creation) >= getdate(since)]
    completed = [
        t.completed_on for t in tasks if t.completed_on and getdate(t.completed_on) >= getdate(since)
    ]
    rows = bucket_weeks(created, completed)
    columns = [
        {"label": _("Week Starting"), "fieldname": "week", "fieldtype": "Date", "width": 120},
        {"label": _("Created"), "fieldname": "created", "fieldtype": "Int", "width": 90},
        {"label": _("Completed"), "fieldname": "completed", "fieldtype": "Int", "width": 100},
        {"label": _("Net"), "fieldname": "net", "fieldtype": "Int", "width": 80},
        {
            "label": _("4-week Avg Completed"),
            "fieldname": "avg_completed",
            "fieldtype": "Float",
            "width": 160,
        },
    ]
    chart = {
        "data": {
            "labels": [str(r["week"]) for r in rows],
            "datasets": [
                {"name": _("Created"), "values": [r["created"] for r in rows]},
                {"name": _("Completed"), "values": [r["completed"] for r in rows]},
            ],
        },
        "type": "line",
    }
    return columns, rows, None, chart
