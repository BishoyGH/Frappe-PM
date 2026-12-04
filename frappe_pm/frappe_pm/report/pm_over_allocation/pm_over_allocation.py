import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate

from frappe_pm.resources import fetch_allocations, week_starts, weekly_load


def execute(filters=None):
    filters = filters or {}
    start = getdate(filters.get("from_date") or nowdate())
    end = getdate(filters.get("to_date") or add_days(start, 90))
    weeks = week_starts(start, end)[:52]
    allocs = fetch_allocations(weeks[0], add_days(weeks[-1], 6))
    caps = {
        p.user: flt(p.weekly_capacity_hours) or 40
        for p in frappe.get_all(
            "PM Resource Profile", fields=["user", "weekly_capacity_hours"], limit_page_length=0
        )
    }
    columns = [
        {"label": _("User"), "fieldname": "user", "fieldtype": "Link", "options": "User", "width": 200},
        {"label": _("Week Of"), "fieldname": "week", "fieldtype": "Date", "width": 110},
        {"label": _("Allocated %"), "fieldname": "percent", "fieldtype": "Percent", "width": 110},
        {"label": _("Over By (hours)"), "fieldname": "over_hours", "fieldtype": "Float", "width": 120},
        {"label": _("Projects"), "fieldname": "projects", "fieldtype": "Data", "width": 300},
    ]
    rows = []
    for user in sorted({a.user for a in allocs}):
        mine = [a for a in allocs if a.user == user]
        for ws, pct in zip(weeks, weekly_load(mine, weeks)):
            if pct > 100:
                we = add_days(ws, 6)
                projs = sorted(
                    {a.project for a in mine if getdate(a.start_date) <= we and getdate(a.end_date) >= ws}
                )
                rows.append(
                    {
                        "user": user,
                        "week": ws,
                        "percent": pct,
                        "over_hours": round((pct - 100) / 100 * caps.get(user, 40), 1),
                        "projects": ", ".join(projs),
                    }
                )
    return columns, rows
