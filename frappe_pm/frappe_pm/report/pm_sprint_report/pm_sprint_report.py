import frappe
from frappe import _

from frappe_pm.utils import report_limit


def execute(filters=None):
    filters = filters or {}
    cond = {"sprint": filters["sprint"]} if filters.get("sprint") else {"sprint": ["is", "set"]}
    rows = frappe.get_all(
        "PM Task",
        {**cond, "status": ["!=", "Cancelled"]},
        ["name", "subject", "sprint", "status", "story_points", "creation"],
        order_by="sprint, status",
        limit_page_length=report_limit(),
    )
    sprint_start = {
        s.name: s.start_date
        for s in frappe.get_all("PM Sprint", fields=["name", "start_date"], limit_page_length=report_limit())
    }
    for r in rows:
        r["outcome"] = _("Completed") if r.status == "Completed" else _("Incomplete")
        start = sprint_start.get(r.sprint)
        r["added_after_start"] = int(bool(start and r.creation.date() > start))
    columns = [
        {"label": _("Task"), "fieldname": "name", "fieldtype": "Link", "options": "PM Task", "width": 120},
        {"label": _("Subject"), "fieldname": "subject", "fieldtype": "Data", "width": 240},
        {
            "label": _("Sprint"),
            "fieldname": "sprint",
            "fieldtype": "Link",
            "options": "PM Sprint",
            "width": 130,
        },
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
        {"label": _("Points"), "fieldname": "story_points", "fieldtype": "Float", "width": 80},
        {"label": _("Outcome"), "fieldname": "outcome", "fieldtype": "Data", "width": 100},
        {
            "label": _("Added After Start"),
            "fieldname": "added_after_start",
            "fieldtype": "Check",
            "width": 120,
        },
    ]
    return columns, rows
