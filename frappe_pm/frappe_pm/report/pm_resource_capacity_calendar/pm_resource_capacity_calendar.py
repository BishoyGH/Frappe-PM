import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate

from frappe_pm.resources import fetch_allocations, week_starts, weekly_load


def execute(filters=None):
    filters = filters or {}
    start = getdate(filters.get("from_date") or nowdate())
    end = getdate(filters.get("to_date") or add_days(start, 55))
    weeks = week_starts(start, end)[:26]
    profiles = frappe.get_all(
        "PM Resource Profile",
        filters={"team": filters["team"]} if filters.get("team") else {},
        fields=["user", "weekly_capacity_hours"],
        limit_page_length=0,
    )
    allocs = fetch_allocations(weeks[0], add_days(weeks[-1], 6), [p.user for p in profiles])
    columns = [
        {"label": _("User"), "fieldname": "user", "fieldtype": "Link", "options": "User", "width": 200},
        {"label": _("Capacity (h/wk)"), "fieldname": "capacity", "fieldtype": "Float", "width": 110},
    ]
    for i, ws in enumerate(weeks):
        columns.append(
            {"label": ws.strftime("%d %b"), "fieldname": f"w{i}", "fieldtype": "Percent", "width": 80}
        )
    rows = []
    for p in profiles:
        mine = [a for a in allocs if a.user == p.user]
        row = {"user": p.user, "capacity": flt(p.weekly_capacity_hours) or 40}
        for i, pct in enumerate(weekly_load(mine, weeks)):
            row[f"w{i}"] = pct
        rows.append(row)
    return columns, rows
