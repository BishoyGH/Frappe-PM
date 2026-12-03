import frappe
from frappe import _
from frappe.utils import add_days, date_diff, flt, getdate, nowdate

from frappe_pm.utils import report_limit


def execute(filters=None):
    filters = filters or {}
    if not filters.get("sprint"):
        frappe.throw(_("Please select a Sprint"))
    sprint = frappe.get_doc("PM Sprint", filters["sprint"])
    start, end = getdate(sprint.start_date), getdate(sprint.end_date)
    tasks = frappe.get_all(
        "PM Task",
        {"sprint": sprint.name, "status": ["!=", "Cancelled"]},
        ["story_points", "status", "completed_on"],
        limit_page_length=report_limit(),
    )
    total = sum(flt(t.story_points) for t in tasks)
    days = max(date_diff(end, start), 1)
    today = getdate(nowdate())
    rows = []
    for i in range(days + 1):
        day = add_days(start, i)
        done = sum(
            flt(t.story_points)
            for t in tasks
            if t.status == "Completed" and t.completed_on and getdate(t.completed_on) <= day
        )
        rows.append(
            {
                "date": day,
                "ideal": round(total - total * i / days, 2),
                "remaining": round(total - done, 2) if day <= today else None,
            }
        )
    columns = [
        {"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 110},
        {"label": _("Ideal Remaining"), "fieldname": "ideal", "fieldtype": "Float", "width": 130},
        {"label": _("Actual Remaining"), "fieldname": "remaining", "fieldtype": "Float", "width": 130},
    ]
    chart = {
        "data": {
            "labels": [str(r["date"]) for r in rows],
            "datasets": [
                {"name": _("Ideal"), "values": [r["ideal"] for r in rows]},
                {
                    "name": _("Remaining"),
                    "values": [r["remaining"] or 0 for r in rows if r["remaining"] is not None],
                },
            ],
        },
        "type": "line",
    }
    return columns, rows, None, chart
