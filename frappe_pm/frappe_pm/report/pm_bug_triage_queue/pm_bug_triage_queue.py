import frappe
from frappe import _
from frappe.utils import date_diff, nowdate

from frappe_pm.utils import report_limit

SEVERITY_RANK = {"Blocker": 0, "Critical": 1, "Major": 2, "Minor": 3}
PRIORITY_RANK = {"Urgent": 0, "High": 1, "Medium": 2, "Low": 3}


def execute(filters=None):
    filters = filters or {}
    flt = {"task_type": "Bug", "status": ["in", ["Backlog", "Open"]], "sprint": ["is", "not set"]}
    if filters.get("project"):
        flt["project"] = filters["project"]
    bugs = frappe.get_list(
        "PM Task",
        filters=flt,
        fields=["name", "subject", "project", "severity", "priority", "status", "reporter", "creation"],
        limit_page_length=report_limit(),
    )
    rows = [
        {
            **b,
            "severity": b.severity or _("Not set"),
            "age": date_diff(nowdate(), b.creation),
            "needs_triage": _("Yes") if not b.severity else _("No"),
        }
        for b in bugs
    ]
    # untriaged bugs first, then worst severity, highest priority, oldest
    rows.sort(
        key=lambda r: (
            r["needs_triage"] != _("Yes"),
            SEVERITY_RANK.get(r["severity"], 9),
            PRIORITY_RANK.get(r["priority"], 9),
            -r["age"],
        )
    )
    columns = [
        {"label": _("Bug"), "fieldname": "name", "fieldtype": "Link", "options": "PM Task", "width": 120},
        {"label": _("Subject"), "fieldname": "subject", "fieldtype": "Data", "width": 260},
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 160,
        },
        {"label": _("Severity"), "fieldname": "severity", "fieldtype": "Data", "width": 100},
        {"label": _("Priority"), "fieldname": "priority", "fieldtype": "Data", "width": 90},
        {"label": _("Needs Triage"), "fieldname": "needs_triage", "fieldtype": "Data", "width": 110},
        {"label": _("Age (days)"), "fieldname": "age", "fieldtype": "Int", "width": 100},
        {
            "label": _("Reported By"),
            "fieldname": "reporter",
            "fieldtype": "Link",
            "options": "User",
            "width": 160,
        },
    ]
    return columns, rows
