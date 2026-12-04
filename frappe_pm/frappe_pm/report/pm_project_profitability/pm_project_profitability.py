import frappe
from frappe import _

from frappe_pm.utils import report_limit


def compute_revenue(billing_type, contract_value=0, milestone_billed=0, time_billable=0):
    """Revenue earned so far, by billing type."""
    if billing_type == "Fixed Price":
        return contract_value or 0
    if billing_type == "Milestone":
        return milestone_billed or 0
    if billing_type == "Time & Materials":
        return time_billable or 0
    return 0


def profit_figures(revenue, cost):
    profit = (revenue or 0) - (cost or 0)
    margin = round(profit / revenue * 100, 1) if revenue else None
    return profit, margin


def execute(filters=None):
    filters = frappe._dict(filters or {})
    flt = {"name": filters.project} if filters.get("project") else {}
    projects = frappe.get_list(
        "PM Project",
        filters=flt,
        fields=["name", "project_name", "billing_type", "contract_value", "actual_cost"],
        limit_page_length=report_limit(),
    )
    milestone = dict(
        frappe.db.sql(
            """select project, sum(billing_amount) from `tabPM Milestone`
			where billing_status in ('Ready to Bill', 'Billed') group by project"""
        )
    )
    time_billable = dict(
        frappe.db.sql(
            """select tl.project, sum(tl.hours * tl.billing_rate)
			from `tabPM Time Log` tl join `tabPM Timesheet` ts on ts.name = tl.parent
			where ts.docstatus = 1 and tl.billable = 1 group by tl.project"""
        )
    )
    rows = []
    for p in projects:
        revenue = compute_revenue(
            p.billing_type, p.contract_value, milestone.get(p.name), time_billable.get(p.name)
        )
        profit, margin = profit_figures(revenue, p.actual_cost)
        rows.append(
            {
                "project": p.name,
                "project_name": p.project_name,
                "billing_type": p.billing_type,
                "revenue": revenue,
                "cost": p.actual_cost or 0,
                "profit": profit,
                "margin": margin,
            }
        )
    columns = [
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 130,
        },
        {"label": _("Name"), "fieldname": "project_name", "fieldtype": "Data", "width": 220},
        {"label": _("Billing Type"), "fieldname": "billing_type", "fieldtype": "Data", "width": 130},
        {"label": _("Revenue"), "fieldname": "revenue", "fieldtype": "Currency", "width": 110},
        {"label": _("Cost"), "fieldname": "cost", "fieldtype": "Currency", "width": 110},
        {"label": _("Profit"), "fieldname": "profit", "fieldtype": "Currency", "width": 110},
        {"label": _("Margin %"), "fieldname": "margin", "fieldtype": "Percent", "width": 90},
    ]
    chart = {
        "data": {
            "labels": [r["project_name"] for r in rows],
            "datasets": [
                {"name": _("Revenue"), "values": [r["revenue"] for r in rows]},
                {"name": _("Cost"), "values": [r["cost"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
