import frappe
from frappe import _
from frappe.utils import date_diff, getdate, nowdate

from frappe_pm.utils import report_limit


def planned_percent(start, end, today=None):
    """Share of the schedule that should be done by today, linear between start and end (0-100)."""
    if not start or not end:
        return 0.0
    today = getdate(today or nowdate())
    total = date_diff(end, start)
    if total <= 0:
        return 100.0 if today >= getdate(end) else 0.0
    return round(min(max(date_diff(today, start) / total, 0), 1) * 100, 1)


def earned_value(budget, planned_pct, complete_pct, actual_cost):
    """Standard EVM figures. CPI and SPI are None when they cannot be computed."""
    bac = budget or 0
    pv = bac * (planned_pct or 0) / 100
    ev = bac * (complete_pct or 0) / 100
    ac = actual_cost or 0
    cpi = round(ev / ac, 2) if ac else None
    spi = round(ev / pv, 2) if pv else None
    # Estimate at completion assumes the current cost efficiency continues
    eac = round(bac / cpi, 2) if cpi else (ac if ac else bac)
    return {
        "bac": bac,
        "pv": round(pv, 2),
        "ev": round(ev, 2),
        "ac": ac,
        "cv": round(ev - ac, 2),
        "sv": round(ev - pv, 2),
        "cpi": cpi,
        "spi": spi,
        "eac": eac,
        "etc": round(max(eac - ac, 0), 2),
        "vac": round(bac - eac, 2),
    }


def execute(filters=None):
    filters = frappe._dict(filters or {})
    flt = {"name": filters.project} if filters.get("project") else {}
    flt["budget"] = [">", 0]
    projects = frappe.get_list(
        "PM Project",
        filters=flt,
        fields=[
            "name",
            "project_name",
            "start_date",
            "end_date",
            "percent_complete",
            "budget",
            "actual_cost",
        ],
        limit_page_length=report_limit(),
    )
    rows = []
    for p in projects:
        m = earned_value(
            p.budget, planned_percent(p.start_date, p.end_date), p.percent_complete, p.actual_cost
        )
        rows.append({"project": p.name, "project_name": p.project_name, **m})
    cur = lambda label, f: {"label": _(label), "fieldname": f, "fieldtype": "Currency", "width": 110}
    ratio = lambda label, f: {
        "label": _(label),
        "fieldname": f,
        "fieldtype": "Float",
        "precision": 2,
        "width": 80,
    }
    columns = [
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 130,
        },
        {"label": _("Name"), "fieldname": "project_name", "fieldtype": "Data", "width": 200},
        cur("Budget (BAC)", "bac"),
        cur("Planned Value", "pv"),
        cur("Earned Value", "ev"),
        cur("Actual Cost", "ac"),
        ratio("CPI", "cpi"),
        ratio("SPI", "spi"),
        cur("Forecast (EAC)", "eac"),
        cur("To Complete", "etc"),
        cur("Variance (VAC)", "vac"),
    ]
    chart = {
        "data": {
            "labels": [r["project_name"] for r in rows],
            "datasets": [
                {"name": _("Budget"), "values": [r["bac"] for r in rows]},
                {"name": _("Forecast"), "values": [r["eac"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
