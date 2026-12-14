"""Issue search on native Task, with preset filters and per-user saved filters (native List Filter)."""

import frappe
from frappe import _

FIELDS = [
    "name",
    "subject",
    "status",
    "project",
    "pm_issue_type",
    "pm_sprint",
    "pm_epic",
    "pm_story_points",
    "_assign",
    "creation",
]
KEYS = {
    "project": "project",
    "sprint": "pm_sprint",
    "epic": "pm_epic",
    "issue_type": "pm_issue_type",
    "status": "status",
}
PRESETS = ["my_open", "recent", "unassigned"]
LIMIT = 100


def _filters(f, user):
    f = frappe.parse_json(f) or {}
    out = []
    for key, field in KEYS.items():
        if f.get(key):
            out.append(["Task", field, "=", f[key]])
    if f.get("assignee"):
        out.append(["Task", "_assign", "like", f'%"{f["assignee"]}"%'])
    if f.get("preset") == "my_open":
        out += [
            ["Task", "_assign", "like", f'%"{user}"%'],
            ["Task", "status", "not in", ["Completed", "Cancelled"]],
        ]
    elif f.get("preset") == "unassigned":
        out.append(["Task", "_assign", "in", ["", "[]", None]])
    return out


@frappe.whitelist()
def search(filters=None, text=None):
    """Tasks matching the filters and a text query on subject or id. Recently created first."""
    f = frappe.parse_json(filters) or {}
    or_filters = None
    if text and text.strip():
        like = f"%{text.strip()}%"
        or_filters = [["Task", "subject", "like", like], ["Task", "name", "like", like]]
    rows = frappe.get_list(
        "Task",
        filters=_filters(f, frappe.session.user),
        or_filters=or_filters,
        fields=FIELDS,
        order_by="creation desc",
        limit_page_length=LIMIT,
    )
    for r in rows:
        r["assignees"] = frappe.parse_json(r.get("_assign") or "[]")
    return rows


@frappe.whitelist()
def get_saved():
    return frappe.get_all(
        "List Filter",
        filters={
            "reference_doctype": "Task",
            "for_user": frappe.session.user,
            "filter_name": ["like", "agile:%"],
        },
        fields=["name", "filter_name", "filters"],
        order_by="filter_name",
    )


@frappe.whitelist()
def save_filter(name, filters):
    name = (name or "").strip()
    if not name:
        frappe.throw(_("Give the filter a name"))
    title = f"agile:{name}"
    value = frappe.as_json(frappe.parse_json(filters) or {})
    existing = frappe.db.get_value(
        "List Filter", {"reference_doctype": "Task", "for_user": frappe.session.user, "filter_name": title}
    )
    if existing:
        frappe.db.set_value("List Filter", existing, "filters", value)
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "List Filter",
            "reference_doctype": "Task",
            "filter_name": title,
            "filters": value,
            "for_user": frappe.session.user,
        }
    ).insert(ignore_permissions=True)
    return doc.name


@frappe.whitelist()
def delete_filter(name):
    doc = frappe.get_doc("List Filter", name)
    if doc.for_user != frappe.session.user:
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    doc.delete(ignore_permissions=True)
