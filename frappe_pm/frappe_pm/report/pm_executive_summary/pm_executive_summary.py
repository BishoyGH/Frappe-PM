import frappe
from frappe import _
from frappe.utils import flt, nowdate

from frappe_pm.utils import report_limit


def summarize(projects, overdue_tasks, open_risks):
    """Portfolio KPIs for executives: one row per measure."""
    active = [p for p in projects if p["status"] in ("Planning", "Active", "On Hold")]
    red = sum(1 for p in active if p["health"] == "Red")
    amber = sum(1 for p in active if p["health"] == "Amber")
    avg = round(sum(flt(p["percent_complete"]) for p in active) / len(active), 1) if active else 0.0
    budget = sum(flt(p["budget"]) for p in active)
    cost = sum(flt(p["actual_cost"]) for p in active)
    return [
        ("Active Projects", len(active), "Planning, Active and On Hold"),
        ("At Risk (Red)", red, "Projects with Red health"),
        ("Needs Attention (Amber)", amber, "Projects with Amber health"),
        ("Average Progress %", avg, "Across active projects"),
        ("Overdue Tasks", overdue_tasks, "Open tasks past their due date"),
        ("Open Risks", open_risks, "Risks not yet closed"),
        ("Budget Used %", round(cost / budget * 100, 1) if budget else 0.0, "Actual cost vs budget"),
    ]


def execute(filters=None):
    projects = frappe.get_list(
        "PM Project",
        filters={"is_archived": 0},
        fields=["status", "health", "percent_complete", "budget", "actual_cost"],
        limit_page_length=report_limit(),
    )
    overdue = frappe.db.count(
        "PM Task",
        {"status": ["not in", ["Completed", "Cancelled"]], "due_date": ["<", nowdate()]},
    )
    risks = frappe.db.count("PM Risk", {"status": ["!=", "Closed"]})
    summary = summarize(projects, overdue, risks)
    columns = [
        {"label": _("Measure"), "fieldname": "measure", "fieldtype": "Data", "width": 220},
        {"label": _("Value"), "fieldname": "value", "fieldtype": "Float", "width": 100},
        {"label": _("Notes"), "fieldname": "notes", "fieldtype": "Data", "width": 260},
    ]
    rows = [{"measure": _(m), "value": v, "notes": _(n)} for m, v, n in summary]
    report_summary = [
        {
            "value": v,
            "label": _(m),
            "datatype": "Float",
            "indicator": "Red" if m.startswith("At Risk") and v else "Blue",
        }
        for m, v, _n in summary[:6]
    ]
    chart = {
        "data": {
            "labels": [_("Red"), _("Amber"), _("Other")],
            "datasets": [
                {
                    "values": [
                        summary[1][1],
                        summary[2][1],
                        max(summary[0][1] - summary[1][1] - summary[2][1], 0),
                    ]
                }
            ],
        },
        "type": "donut",
        "colors": ["#e24c4c", "#f5a623", "#29cd42"],
    }
    return columns, rows, None, chart, report_summary
