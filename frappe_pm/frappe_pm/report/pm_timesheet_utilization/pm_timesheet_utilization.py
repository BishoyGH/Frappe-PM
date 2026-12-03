import frappe
from frappe import _
from frappe.utils import add_days, date_diff, flt, getdate, nowdate

from frappe_pm.utils import report_limit


def execute(filters=None):
    filters = filters or {}
    to_date = getdate(filters.get("to_date") or nowdate())
    from_date = getdate(filters.get("from_date") or add_days(to_date, -27))
    weeks = (date_diff(to_date, from_date) + 1) / 7

    logged = {
        r.user: r
        for r in frappe.db.sql(
            """
            select ts.user, sum(tl.hours) as hours,
                   sum(case when tl.billable = 1 then tl.hours else 0 end) as billable
            from `tabPM Time Log` tl join `tabPM Timesheet` ts on ts.name = tl.parent
            where ts.status != 'Cancelled' and ts.start_date <= %(to)s and ts.end_date >= %(from)s
            group by ts.user""",
            {"from": from_date, "to": to_date},
            as_dict=True,
        )
    }
    profiles = {
        p.user: flt(p.weekly_capacity_hours)
        for p in frappe.get_list(
            "PM Resource Profile", fields=["user", "weekly_capacity_hours"], limit_page_length=report_limit()
        )
    }
    rows = []
    for user in sorted(set(logged) | set(profiles)):
        cap = round(profiles.get(user, 0) * weeks, 1)
        hours = flt(logged[user].hours) if user in logged else 0.0
        billable = flt(logged[user].billable) if user in logged else 0.0
        rows.append(
            {
                "user": user,
                "capacity": cap,
                "hours": hours,
                "billable_hours": billable,
                "utilization": round(hours / cap * 100, 1) if cap else None,
                "billable_utilization": round(billable / cap * 100, 1) if cap else None,
            }
        )
    columns = [
        {"label": _("User"), "fieldname": "user", "fieldtype": "Link", "options": "User", "width": 220},
        {"label": _("Capacity (h)"), "fieldname": "capacity", "fieldtype": "Float", "width": 120},
        {"label": _("Logged (h)"), "fieldname": "hours", "fieldtype": "Float", "width": 110},
        {"label": _("Billable (h)"), "fieldname": "billable_hours", "fieldtype": "Float", "width": 110},
        {"label": _("Utilization %"), "fieldname": "utilization", "fieldtype": "Percent", "width": 120},
        {"label": _("Billable %"), "fieldname": "billable_utilization", "fieldtype": "Percent", "width": 110},
    ]
    chart = {
        "data": {
            "labels": [r["user"] for r in rows],
            "datasets": [
                {"name": _("Capacity"), "values": [r["capacity"] for r in rows]},
                {"name": _("Logged"), "values": [r["hours"] for r in rows]},
                {"name": _("Billable"), "values": [r["billable_hours"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
