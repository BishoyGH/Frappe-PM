import frappe
from frappe import _
from frappe.utils import date_diff, getdate, nowdate

from frappe_pm.utils import report_limit


def milestone_state(status, due_date, completed_on=None, today=None):
    """Completed, Late (done after due), Overdue, Due Soon (next 7 days) or Upcoming."""
    today = getdate(today or nowdate())
    due = getdate(due_date) if due_date else None
    if status == "Completed":
        return "Late" if due and completed_on and getdate(completed_on) > due else "Completed"
    if not due:
        return "Upcoming"
    if due < today:
        return "Overdue"
    return "Due Soon" if date_diff(due, today) <= 7 else "Upcoming"


def execute(filters=None):
    filters = frappe._dict(filters or {})
    flt = {"project": filters.project} if filters.get("project") else {}
    rows = frappe.get_list(
        "PM Milestone",
        filters=flt,
        fields=["name", "milestone_name", "project", "status", "due_date", "completed_on"],
        order_by="due_date asc",
        limit_page_length=report_limit(),
    )
    states = ["Completed", "Late", "Overdue", "Due Soon", "Upcoming"]
    counts = dict.fromkeys(states, 0)
    for r in rows:
        r["state"] = milestone_state(r.status, r.due_date, r.completed_on)
        r["days_to_due"] = (
            None if r.status == "Completed" or not r.due_date else date_diff(r.due_date, nowdate())
        )
        counts[r["state"]] += 1
    columns = [
        {
            "label": _("Milestone"),
            "fieldname": "name",
            "fieldtype": "Link",
            "options": "PM Milestone",
            "width": 120,
        },
        {"label": _("Title"), "fieldname": "milestone_name", "fieldtype": "Data", "width": 220},
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 140,
        },
        {"label": _("Due Date"), "fieldname": "due_date", "fieldtype": "Date", "width": 100},
        {"label": _("Completed On"), "fieldname": "completed_on", "fieldtype": "Date", "width": 110},
        {"label": _("Status"), "fieldname": "state", "fieldtype": "Data", "width": 100},
        {"label": _("Days To Due"), "fieldname": "days_to_due", "fieldtype": "Int", "width": 100},
    ]
    chart = {
        "data": {"labels": [_(s) for s in states], "datasets": [{"values": [counts[s] for s in states]}]},
        "type": "donut",
    }
    return columns, rows, None, chart
