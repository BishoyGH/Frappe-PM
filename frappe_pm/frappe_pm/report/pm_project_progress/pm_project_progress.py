import frappe
from frappe import _
from frappe.utils import date_diff, flt, getdate, nowdate

from frappe_pm.utils import report_limit


def planned_percent(start, end, today=None):
    """Share of the planned schedule that has elapsed, 0-100."""
    if not start or not end:
        return 0.0
    today = getdate(today or nowdate())
    total = date_diff(end, start)
    if total <= 0:
        return 100.0 if today >= getdate(end) else 0.0
    return round(min(max(date_diff(today, start) / total, 0), 1) * 100, 1)


def execute(filters=None):
    filters = frappe._dict(filters or {})
    flt_ = (
        {"name": filters.project}
        if filters.get("project")
        else {"status": ["in", ["Planning", "Active", "On Hold"]]}
    )
    rows = frappe.get_list(
        "PM Project",
        filters=flt_,
        fields=["name", "project_name", "start_date", "end_date", "percent_complete"],
        limit_page_length=report_limit(),
    )
    for r in rows:
        r["planned"] = planned_percent(r.start_date, r.end_date)
        r["actual"] = flt(r.percent_complete, 1)
        r["variance"] = round(r["actual"] - r["planned"], 1)
        r["schedule"] = "Ahead" if r["variance"] > 5 else "Behind" if r["variance"] < -5 else "On Track"
    rows.sort(key=lambda r: r["variance"])
    columns = [
        {
            "label": _("Project"),
            "fieldname": "name",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 140,
        },
        {"label": _("Name"), "fieldname": "project_name", "fieldtype": "Data", "width": 200},
        {"label": _("Start"), "fieldname": "start_date", "fieldtype": "Date", "width": 100},
        {"label": _("End"), "fieldname": "end_date", "fieldtype": "Date", "width": 100},
        {"label": _("Planned %"), "fieldname": "planned", "fieldtype": "Percent", "width": 100},
        {"label": _("Actual %"), "fieldname": "actual", "fieldtype": "Percent", "width": 100},
        {"label": _("Variance %"), "fieldname": "variance", "fieldtype": "Float", "width": 100},
        {"label": _("Schedule"), "fieldname": "schedule", "fieldtype": "Data", "width": 100},
    ]
    chart = {
        "data": {
            "labels": [r["project_name"] for r in rows],
            "datasets": [
                {"name": _("Planned"), "values": [r["planned"] for r in rows]},
                {"name": _("Actual"), "values": [r["actual"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
