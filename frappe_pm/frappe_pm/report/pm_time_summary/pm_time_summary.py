import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    group = filters.get("group_by") or "Project"
    cond, values = ["ts.docstatus < 2"], {}
    for key, col in (("project", "tl.project"), ("user", "ts.user")):
        if filters.get(key):
            cond.append(f"{col} = %({key})s")
            values[key] = filters[key]
    if filters.get("from_date"):
        cond.append("date(tl.from_time) >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        cond.append("date(tl.from_time) <= %(to_date)s")
        values["to_date"] = filters["to_date"]
    key_col = "tl.project" if group == "Project" else "ts.user"
    rows = frappe.db.sql(
        f"""select {key_col} as grp, sum(tl.hours) as hours,
            sum(case when tl.billable = 1 then tl.hours else 0 end) as billable_hours,
            sum(case when tl.billable = 1 then tl.hours * coalesce(tl.billing_rate, 0) else 0 end) as amount
        from `tabPM Time Log` tl join `tabPM Timesheet` ts on ts.name = tl.parent
        where {" and ".join(cond)}
        group by {key_col} order by hours desc""",  # noqa: S608 (columns are fixed above)
        values,
        as_dict=True,
    )
    for r in rows:
        r["non_billable_hours"] = (r.hours or 0) - (r.billable_hours or 0)
    link = (
        {"fieldtype": "Link", "options": "PM Project"}
        if group == "Project"
        else {"fieldtype": "Link", "options": "User"}
    )
    columns = [
        {"label": _(group), "fieldname": "grp", "width": 220, **link},
        {"label": _("Hours"), "fieldname": "hours", "fieldtype": "Float", "width": 100},
        {"label": _("Billable"), "fieldname": "billable_hours", "fieldtype": "Float", "width": 100},
        {"label": _("Non-billable"), "fieldname": "non_billable_hours", "fieldtype": "Float", "width": 110},
        {"label": _("Billable Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 130},
    ]
    chart = {
        "data": {
            "labels": [r.grp or _("None") for r in rows],
            "datasets": [
                {"name": _("Billable"), "values": [r.billable_hours or 0 for r in rows]},
                {"name": _("Non-billable"), "values": [r.non_billable_hours for r in rows]},
            ],
        },
        "type": "bar",
        "barOptions": {"stacked": 1},
    }
    return columns, rows, None, chart
