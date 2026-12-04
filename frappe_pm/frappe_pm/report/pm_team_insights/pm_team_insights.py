import frappe
from frappe import _
from frappe.utils import add_days, flt, nowdate

from frappe_pm.utils import report_limit

WINDOW_DAYS = 30


def insight(open_tasks, completed):
    """Supportive, non-punitive note about a person's workload. Never ranks or scores people."""
    if open_tasks >= 12:
        return "Heavy load - consider rebalancing"
    if open_tasks <= 2 and completed > 0:
        return "Has capacity for more work"
    if open_tasks == 0:
        return "Available"
    return "Healthy load"


def execute(filters=None):
    filters = frappe._dict(filters or {})
    since = add_days(nowdate(), -WINDOW_DAYS)
    cond = "and t.project = %(project)s" if filters.get("project") else ""
    rows = frappe.db.sql(
        f"""select todo.allocated_to as user,
            sum(case when t.status not in ('Completed','Cancelled') then 1 else 0 end) as open_tasks,
            sum(case when t.status = 'Completed' and t.completed_on >= %(since)s then 1 else 0 end) as completed,
            coalesce(sum(case when t.status = 'Completed' and t.completed_on >= %(since)s then t.actual_hours end), 0) as hours
        from `tabToDo` todo join `tabPM Task` t on t.name = todo.reference_name
        where todo.reference_type = 'PM Task' and todo.status != 'Cancelled' {cond}
        group by todo.allocated_to order by todo.allocated_to limit {int(report_limit())}""",
        {"since": since, "project": filters.get("project")},
        as_dict=True,
    )
    for r in rows:
        r["open_tasks"] = int(r["open_tasks"] or 0)
        r["completed"] = int(r["completed"] or 0)
        r["hours"] = flt(r["hours"], 1)
        r["insight"] = insight(r["open_tasks"], r["completed"])
    columns = [
        {
            "label": _("Team Member"),
            "fieldname": "user",
            "fieldtype": "Link",
            "options": "User",
            "width": 220,
        },
        {"label": _("Open Tasks"), "fieldname": "open_tasks", "fieldtype": "Int", "width": 100},
        {"label": _("Completed (30 days)"), "fieldname": "completed", "fieldtype": "Int", "width": 150},
        {"label": _("Hours on Completed"), "fieldname": "hours", "fieldtype": "Float", "width": 150},
        {"label": _("Insight"), "fieldname": "insight", "fieldtype": "Data", "width": 260},
    ]
    chart = {
        "data": {
            "labels": [r["user"] for r in rows],
            "datasets": [
                {"name": _("Open"), "values": [r["open_tasks"] for r in rows]},
                {"name": _("Completed (30 days)"), "values": [r["completed"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
