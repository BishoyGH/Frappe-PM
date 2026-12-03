import frappe
from frappe import _
from frappe.utils import flt

from frappe_pm.utils import report_limit


def execute(filters=None):
    filters = filters or {}
    cond = {"status": ["!=", "Cancelled"]}
    if filters.get("project"):
        cond["project"] = filters["project"]
    tasks = frappe.get_list(
        "PM Task",
        cond,
        ["name", "subject", "project", "status", "estimated_hours", "actual_hours"],
        order_by="project, name",
        limit_page_length=report_limit(),
    )
    rows = []
    for t in tasks:
        est, act = flt(t.estimated_hours), flt(t.actual_hours)
        if not est and not act:
            continue
        rows.append(
            {
                **t,
                "variance": round(act - est, 2),
                "variance_pct": round((act - est) / est * 100, 1) if est else None,
            }
        )
    columns = [
        {"label": _("Task"), "fieldname": "name", "fieldtype": "Link", "options": "PM Task", "width": 120},
        {"label": _("Subject"), "fieldname": "subject", "fieldtype": "Data", "width": 240},
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 150,
        },
        {"label": _("Estimated"), "fieldname": "estimated_hours", "fieldtype": "Float", "width": 100},
        {"label": _("Actual"), "fieldname": "actual_hours", "fieldtype": "Float", "width": 100},
        {"label": _("Variance (h)"), "fieldname": "variance", "fieldtype": "Float", "width": 110},
        {"label": _("Variance %"), "fieldname": "variance_pct", "fieldtype": "Percent", "width": 100},
    ]
    chart = {
        "data": {
            "labels": [r["subject"][:18] for r in rows],
            "datasets": [
                {"name": _("Estimated"), "values": [flt(r["estimated_hours"]) for r in rows]},
                {"name": _("Actual"), "values": [flt(r["actual_hours"]) for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
