import frappe
from frappe import _
from frappe.utils import flt

from frappe_pm.utils import report_limit


def accuracy(estimated, actual):
    """Return (accuracy %, label). 100% means the estimate was exact; >100 means it ran over."""
    estimated, actual = flt(estimated), flt(actual)
    if estimated <= 0:
        return None, "No Estimate"
    pct = round(actual / estimated * 100, 1)
    label = "Over" if pct > 115 else "Under" if pct < 85 else "Accurate"
    return pct, label


def execute(filters=None):
    filters = frappe._dict(filters or {})
    flt_ = {"status": "Completed"}
    if filters.get("project"):
        flt_["project"] = filters.project
    tasks = frappe.get_list(
        "PM Task",
        filters=flt_,
        fields=["project", "estimated_hours", "actual_hours"],
        limit_page_length=report_limit(),
    )
    by_project = {}
    for t in tasks:
        if flt(t.estimated_hours) <= 0:
            continue
        p = by_project.setdefault(
            t.project, {"project": t.project, "tasks": 0, "estimated": 0.0, "actual": 0.0}
        )
        p["tasks"] += 1
        p["estimated"] += flt(t.estimated_hours)
        p["actual"] += flt(t.actual_hours)
    rows = []
    for p in by_project.values():
        p["accuracy"], p["verdict"] = accuracy(p["estimated"], p["actual"])
        p["variance"] = round(p["actual"] - p["estimated"], 1)
        rows.append(p)
    rows.sort(key=lambda r: r["project"])
    columns = [
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 160,
        },
        {"label": _("Completed Tasks"), "fieldname": "tasks", "fieldtype": "Int", "width": 130},
        {"label": _("Estimated Hours"), "fieldname": "estimated", "fieldtype": "Float", "width": 130},
        {"label": _("Actual Hours"), "fieldname": "actual", "fieldtype": "Float", "width": 120},
        {"label": _("Variance (h)"), "fieldname": "variance", "fieldtype": "Float", "width": 110},
        {"label": _("Actual / Estimate %"), "fieldname": "accuracy", "fieldtype": "Percent", "width": 150},
        {"label": _("Verdict"), "fieldname": "verdict", "fieldtype": "Data", "width": 110},
    ]
    chart = {
        "data": {
            "labels": [r["project"] for r in rows],
            "datasets": [
                {"name": _("Estimated"), "values": [r["estimated"] for r in rows]},
                {"name": _("Actual"), "values": [r["actual"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
