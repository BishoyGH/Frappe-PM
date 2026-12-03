import frappe
from frappe import _
from frappe.utils import add_days, getdate

from frappe_pm.utils import report_limit
from frappe_pm.utils import today as user_today

BUCKETS = ("Overdue", "Due Today", "Upcoming", "No Due Date")


def execute(filters=None):
    names = frappe.get_all(
        "ToDo",
        {"allocated_to": frappe.session.user, "reference_type": "PM Task", "status": "Open"},
        pluck="reference_name",
        limit_page_length=report_limit(),
    )
    tasks = (
        frappe.get_list(
            "PM Task",
            {"name": ["in", names], "status": ["not in", ["Completed", "Cancelled"]]},
            ["name", "subject", "project", "status", "priority", "due_date"],
            order_by="due_date asc",
            limit_page_length=report_limit(),
        )
        if names
        else []
    )
    today, soon = user_today(), add_days(user_today(), 7)
    rows = []
    for t in tasks:
        if not t.due_date:
            bucket = "No Due Date"
        elif getdate(t.due_date) < today:
            bucket = "Overdue"
        elif getdate(t.due_date) == today:
            bucket = "Due Today"
        elif getdate(t.due_date) <= soon:
            bucket = "Upcoming"
        else:
            continue
        rows.append({**t, "bucket": _(bucket), "_order": BUCKETS.index(bucket)})
    rows.sort(key=lambda r: (r["_order"], str(r.get("due_date") or "")))
    columns = [
        {"label": _("When"), "fieldname": "bucket", "fieldtype": "Data", "width": 110},
        {"label": _("Task"), "fieldname": "name", "fieldtype": "Link", "options": "PM Task", "width": 120},
        {"label": _("Subject"), "fieldname": "subject", "fieldtype": "Data", "width": 260},
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 150,
        },
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
        {"label": _("Priority"), "fieldname": "priority", "fieldtype": "Data", "width": 90},
        {"label": _("Due"), "fieldname": "due_date", "fieldtype": "Date", "width": 100},
    ]
    counts = {b: sum(1 for r in rows if r["_order"] == i) for i, b in enumerate(BUCKETS)}
    chart = {
        "data": {
            "labels": [_(b) for b in BUCKETS],
            "datasets": [{"name": _("Tasks"), "values": [counts[b] for b in BUCKETS]}],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
