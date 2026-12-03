import frappe
from frappe import _

from frappe_pm.utils import report_limit


def execute(filters=None):
    filters = filters or {}
    cond = {"status": "Completed"}
    if filters.get("project"):
        cond["project"] = filters["project"]
    rows = frappe.get_all(
        "PM Sprint",
        cond,
        ["name", "sprint_name", "project", "end_date", "committed_points", "completed_points"],
        order_by="end_date",
        limit_page_length=report_limit(),
    )
    columns = [
        {
            "label": _("Sprint"),
            "fieldname": "name",
            "fieldtype": "Link",
            "options": "PM Sprint",
            "width": 140,
        },
        {"label": _("Name"), "fieldname": "sprint_name", "fieldtype": "Data", "width": 180},
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 160,
        },
        {"label": _("End Date"), "fieldname": "end_date", "fieldtype": "Date", "width": 100},
        {"label": _("Committed"), "fieldname": "committed_points", "fieldtype": "Float", "width": 100},
        {"label": _("Completed"), "fieldname": "completed_points", "fieldtype": "Float", "width": 100},
    ]
    chart = {
        "data": {
            "labels": [r.sprint_name or r.name for r in rows],
            "datasets": [
                {"name": _("Committed"), "values": [r.committed_points or 0 for r in rows]},
                {"name": _("Completed"), "values": [r.completed_points or 0 for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
