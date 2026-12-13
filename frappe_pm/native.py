"""Custom fields that extend native ERPNext Project and Task for agile work."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

ISSUE_TYPES = "Task\nStory\nBug\nEpic"

CUSTOM_FIELDS = {
    "Project": [
        {
            "fieldname": "pm_section",
            "label": "Agile",
            "fieldtype": "Section Break",
            "insert_after": "notes",
            "collapsible": 1,
        },
        {
            "fieldname": "pm_key",
            "label": "Project Key",
            "fieldtype": "Data",
            "insert_after": "pm_section",
            "length": 10,
            "description": "Short prefix, for example PRJ",
        },
        {
            "fieldname": "pm_lead",
            "label": "Project Lead",
            "fieldtype": "Link",
            "options": "User",
            "insert_after": "pm_key",
        },
    ],
    "Task": [
        {
            "fieldname": "pm_section",
            "label": "Agile",
            "fieldtype": "Section Break",
            "insert_after": "description",
            "collapsible": 1,
        },
        {
            "fieldname": "pm_issue_type",
            "label": "Issue Type",
            "fieldtype": "Select",
            "options": ISSUE_TYPES,
            "default": "Task",
            "insert_after": "pm_section",
            "in_list_view": 1,
            "in_standard_filter": 1,
        },
        {
            "fieldname": "pm_story_points",
            "label": "Story Points",
            "fieldtype": "Float",
            "insert_after": "pm_issue_type",
        },
        {
            "fieldname": "pm_rank",
            "label": "Rank",
            "fieldtype": "Int",
            "insert_after": "pm_story_points",
            "read_only": 1,
            "no_copy": 1,
        },
        {"fieldname": "pm_col", "fieldtype": "Column Break", "insert_after": "pm_rank"},
        {
            "fieldname": "pm_sprint",
            "label": "Sprint",
            "fieldtype": "Link",
            "options": "Agile Sprint",
            "insert_after": "pm_col",
            "in_standard_filter": 1,
        },
        {
            "fieldname": "pm_epic",
            "label": "Epic",
            "fieldtype": "Link",
            "options": "Agile Epic",
            "insert_after": "pm_sprint",
            "in_standard_filter": 1,
        },
    ],
}


def create_native_fields():
    """Idempotent. Skipped when ERPNext is not installed on the site."""
    if not (frappe.db.exists("DocType", "Project") and frappe.db.exists("DocType", "Task")):
        return False
    if not (frappe.db.exists("DocType", "Agile Sprint") and frappe.db.exists("DocType", "Agile Epic")):
        return False
    create_custom_fields(CUSTOM_FIELDS, update=True)
    return True
