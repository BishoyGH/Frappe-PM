import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate

from frappe_pm.flow import STATES, load_timelines, status_on
from frappe_pm.utils import report_limit


def build_rows(timelines, days, today=None):
    """Count tasks per status on each of the last `days` days (oldest first)."""
    end = getdate(today or nowdate())
    rows = []
    for i in range(days - 1, -1, -1):
        day = add_days(end, -i)
        row = {"date": day, **{s: 0 for s in STATES}}
        for tl in timelines.values():
            st = status_on(tl, day)
            if st in row:
                row[st] += 1
        rows.append(row)
    return rows


def execute(filters=None):
    filters = frappe._dict(filters or {})
    days = max(2, min(int(filters.get("days") or 30), 180))
    flt_ = {"project": filters.project} if filters.get("project") else {}
    flt_["status"] = ["!=", "Cancelled"]
    tasks = frappe.get_list(
        "PM Task", filters=flt_, fields=["name", "creation", "status"], limit_page_length=report_limit()
    )
    rows = build_rows(load_timelines(tasks), days)
    columns = [{"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 110}]
    columns += [{"label": _(s), "fieldname": s, "fieldtype": "Int", "width": 100} for s in STATES]
    chart = {
        "data": {
            "labels": [str(r["date"]) for r in rows],
            "datasets": [{"name": _(s), "values": [r[s] for r in rows]} for s in reversed(STATES)],
        },
        "type": "bar",
        "barOptions": {"stacked": 1, "spaceRatio": 0.1},
    }
    return columns, rows, None, chart
