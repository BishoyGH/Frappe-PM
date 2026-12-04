import frappe
from frappe import _

from frappe_pm.frappe_pm.doctype.pm_project.pm_project import program_rollup
from frappe_pm.utils import report_limit


def execute(filters=None):
    filters = filters or {}
    parents = set(
        frappe.get_all(
            "PM Project", {"parent_project": ["is", "set"]}, pluck="parent_project", ignore_permissions=True
        )
    )
    cond = {"name": ["in", list(parents) or [""]], "is_archived": 0}
    if filters.get("program"):
        cond["name"] = filters["program"]
    programs = frappe.get_list(
        "PM Project",
        cond,
        ["name", "project_name", "status"],
        order_by="project_name",
        limit_page_length=report_limit(),
    )
    rows = []
    for p in programs:
        r = program_rollup(p.name)
        if not r["projects"]:
            continue
        rows.append(
            {
                "program": p.name,
                "status": p.status,
                "projects": r["projects"],
                "percent_complete": r["percent_complete"],
                "tasks": f"{r['completed_tasks']} / {r['total_tasks']}",
                "estimated_hours": r["estimated_hours"],
                "actual_hours": r["actual_hours"],
                "budget": r["budget"],
                "actual_cost": r["actual_cost"],
                "budget_used_pct": r["budget_used_pct"],
                "health": r["health"],
            }
        )
    columns = [
        {
            "label": _("Program"),
            "fieldname": "program",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 190,
        },
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
        {"label": _("Sub-projects"), "fieldname": "projects", "fieldtype": "Int", "width": 110},
        {"label": _("% Complete"), "fieldname": "percent_complete", "fieldtype": "Percent", "width": 110},
        {"label": _("Tasks Done"), "fieldname": "tasks", "fieldtype": "Data", "width": 100},
        {"label": _("Est. Hours"), "fieldname": "estimated_hours", "fieldtype": "Float", "width": 100},
        {"label": _("Actual Hours"), "fieldname": "actual_hours", "fieldtype": "Float", "width": 110},
        {"label": _("Budget"), "fieldname": "budget", "fieldtype": "Currency", "width": 110},
        {"label": _("Actual Cost"), "fieldname": "actual_cost", "fieldtype": "Currency", "width": 110},
        {"label": _("Budget Used %"), "fieldname": "budget_used_pct", "fieldtype": "Percent", "width": 120},
        {"label": _("Health"), "fieldname": "health", "fieldtype": "Data", "width": 90},
    ]
    chart = {
        "data": {
            "labels": [r["program"] for r in rows],
            "datasets": [{"name": _("% Complete"), "values": [r["percent_complete"] for r in rows]}],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
