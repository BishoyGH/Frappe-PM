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
        ["story_points", "status", "completed_on", "creation"],
        limit_page_length=report_limit(),
    )
    today = getdate(nowdate())
    rows = []
    for i in range(max(date_diff(end, start), 1) + 1):
        day = add_days(start, i)
        # scope grows when work is added after the sprint started (a scope-creep line)
        scope = sum(flt(t.story_points) for t in tasks if getdate(t.creation) <= day)
        done = sum(
            flt(t.story_points)
            for t in tasks
            if t.status == "Completed" and t.completed_on and getdate(t.completed_on) <= day
        )
        shown = day <= today
        rows.append(
            {
                "date": day,
                "scope": round(scope, 2) if shown else None,
                "completed": round(done, 2) if shown else None,
            }
        )
    columns = [
        {"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 110},
        {"label": _("Total Scope"), "fieldname": "scope", "fieldtype": "Float", "width": 120},
        {"label": _("Completed"), "fieldname": "completed", "fieldtype": "Float", "width": 120},
    ]
    shown = [r for r in rows if r["scope"] is not None]
    chart = {
        "data": {
            "labels": [str(r["date"]) for r in shown],
            "datasets": [
                {"name": _("Total Scope"), "values": [r["scope"] for r in shown]},
                {"name": _("Completed"), "values": [r["completed"] for r in shown]},
            ],
        },
        "type": "line",
    }
    return columns, rows, None, chart
