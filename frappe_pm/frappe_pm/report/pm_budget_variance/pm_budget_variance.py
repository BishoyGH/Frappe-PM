import frappe
from frappe import _
from frappe.utils import flt

from frappe_pm.utils import report_limit


def execute(filters=None):
    filters = filters or {}
    cond = {}
    if filters.get("project"):
        cond["project"] = filters["project"]
    if filters.get("status"):
        cond["status"] = filters["status"]
    budgets = frappe.get_list(
        "PM Project Budget",
        cond,
        ["name", "project", "status", "total_planned", "total_actual", "alert_threshold_percent"],
        order_by="project, name",
        limit_page_length=report_limit(),
    )
    rows = []
    for b in budgets:
        planned, actual = flt(b.total_planned), flt(b.total_actual)
        used = round(actual / planned * 100, 1) if planned else None
        threshold = flt(b.alert_threshold_percent) or 90
        if used is None:
            health = "No budget"
        elif used > 100:
            health = "Over budget"
        elif used >= threshold:
            health = "At risk"
        else:
            health = "On track"
        rows.append(
            {
                "budget": b.name,
                "project": b.project,
                "status": b.status,
                "planned": planned,
                "actual": actual,
                "variance": planned - actual,
                "used_pct": used,
                "health": health,
            }
        )
    columns = [
        {
            "label": _("Budget"),
            "fieldname": "budget",
            "fieldtype": "Link",
            "options": "PM Project Budget",
            "width": 130,
        },
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 170,
        },
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 130},
        {"label": _("Planned"), "fieldname": "planned", "fieldtype": "Currency", "width": 120},
        {"label": _("Actual"), "fieldname": "actual", "fieldtype": "Currency", "width": 120},
        {"label": _("Variance"), "fieldname": "variance", "fieldtype": "Currency", "width": 120},
        {"label": _("Used %"), "fieldname": "used_pct", "fieldtype": "Percent", "width": 90},
        {"label": _("Health"), "fieldname": "health", "fieldtype": "Data", "width": 110},
    ]
    chart = {
        "data": {
            "labels": [r["project"] for r in rows],
            "datasets": [
                {"name": _("Planned"), "values": [r["planned"] for r in rows]},
                {"name": _("Actual"), "values": [r["actual"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
