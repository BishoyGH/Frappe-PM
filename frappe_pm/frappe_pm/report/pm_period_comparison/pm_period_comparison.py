import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate

from frappe_pm.utils import report_limit

PERIODS = {"Last 7 days": 7, "Last 30 days": 30, "Last 90 days": 90}


def pct_change(current, previous):
    """Percent change from previous to current; None when there is nothing to compare to."""
    if not previous:
        return None
    return round((flt(current) - flt(previous)) / flt(previous) * 100, 1)


def trend(current, previous, lower_is_better=False):
    if current == previous:
        return "Flat"
    up = current > previous
    return "Improving" if up != lower_is_better else "Declining"


def period_bounds(days, today=None):
    """(current_start, previous_start, today): two adjacent windows of equal length."""
    today = getdate(today or nowdate())
    cur = add_days(today, -(days - 1))
    return cur, add_days(cur, -days), today


def in_window(d, start, end):
    return bool(d) and start <= getdate(d) <= end


def compare(tasks, logs, days, today=None):
    cur, prev, today = period_bounds(days, today)
    prev_end = add_days(cur, -1)

    def count(dates):
        return (
            sum(1 for d in dates if in_window(d, cur, today)),
            sum(1 for d in dates if in_window(d, prev, prev_end)),
        )

    created = count([t["creation"] for t in tasks])
    completed = count([t["completed_on"] for t in tasks])
    hours = (
        sum(flt(h["hours"]) for h in logs if in_window(h["from_time"], cur, today)),
        sum(flt(h["hours"]) for h in logs if in_window(h["from_time"], prev, prev_end)),
    )
    rows = []
    for label, (c, p), lower in (
        (_("Tasks Created"), created, False),
        (_("Tasks Completed"), completed, False),
        (_("Hours Logged"), (round(hours[0], 1), round(hours[1], 1)), False),
    ):
        rows.append(
            {
                "metric": label,
                "current": c,
                "previous": p,
                "change": c - p,
                "change_pct": pct_change(c, p),
                "trend": trend(c, p, lower),
            }
        )
    return rows


def execute(filters=None):
    filters = frappe._dict(filters or {})
    days = PERIODS.get(filters.get("period") or "Last 30 days", 30)
    flt_ = {"project": filters.project} if filters.get("project") else {}
    since = add_days(nowdate(), -(days * 2))
    tasks = frappe.get_list(
        "PM Task",
        filters={**flt_, "modified": [">=", since]},
        fields=["creation", "completed_on"],
        limit_page_length=report_limit(),
    )
    logs = frappe.get_list(
        "PM Time Log",
        filters={**flt_, "from_time": [">=", since]},
        fields=["from_time", "hours"],
        limit_page_length=report_limit(),
    )
    rows = compare(tasks, logs, days)
    columns = [
        {"label": _("Metric"), "fieldname": "metric", "fieldtype": "Data", "width": 160},
        {"label": _("This Period"), "fieldname": "current", "fieldtype": "Float", "width": 110},
        {"label": _("Previous Period"), "fieldname": "previous", "fieldtype": "Float", "width": 130},
        {"label": _("Change"), "fieldname": "change", "fieldtype": "Float", "width": 90},
        {"label": _("Change %"), "fieldname": "change_pct", "fieldtype": "Percent", "width": 100},
        {"label": _("Trend"), "fieldname": "trend", "fieldtype": "Data", "width": 100},
    ]
    chart = {
        "data": {
            "labels": [r["metric"] for r in rows],
            "datasets": [
                {"name": _("Previous Period"), "values": [r["previous"] for r in rows]},
                {"name": _("This Period"), "values": [r["current"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
