import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from frappe_pm.utils import report_limit

CLOSED = ("Completed", "Cancelled")


def roadmap_state(percent, end, today=None):
    """Plain-language schedule state for a roadmap bar."""
    if percent >= 100:
        return "Done"
    if end and getdate(end) < getdate(today or nowdate()):
        return "Overdue"
    return "In Progress" if percent > 0 else "Not Started"


def build_rows(tasks, groups, key, today=None):
    """tasks: dicts with start_date, due_date, status, <key>. groups: {name: {label, project, end}}."""
    buckets = {}
    for t in tasks:
        if t.get("status") == "Cancelled":
            continue
        buckets.setdefault(t.get(key) or "", []).append(t)
    rows = []
    for name, items in buckets.items():
        info = groups.get(name, {})
        starts = [getdate(t["start_date"]) for t in items if t.get("start_date")]
        ends = [getdate(t["due_date"]) for t in items if t.get("due_date")]
        if info.get("end"):
            ends.append(getdate(info["end"]))
        done = sum(1 for t in items if t.get("status") == "Completed")
        percent = round(done * 100.0 / len(items), 1)
        end = max(ends) if ends else None
        rows.append(
            {
                "group": name or "",
                "label": info.get("label") or _("No {0}").format(_(key.title())),
                "project": info.get("project"),
                "start": min(starts) if starts else None,
                "end": end,
                "tasks": len(items),
                "done": done,
                "percent": percent,
                "state": roadmap_state(percent, end, today),
            }
        )
    rows.sort(key=lambda r: (r["start"] is None, r["start"] or "", r["label"]))
    return rows


def execute(filters=None):
    filters = frappe._dict(filters or {})
    by_release = filters.get("group_by") == "Release"
    key = "release" if by_release else "epic"
    flt_ = {"project": filters.project} if filters.get("project") else {}
    tasks = frappe.get_list(
        "PM Task",
        filters=flt_,
        fields=["name", "start_date", "due_date", "status", key],
        limit_page_length=report_limit(),
    )
    if by_release:
        raw = frappe.get_all(
            "PM Release", filters=flt_, fields=["name", "version", "project", "release_date"]
        )
        groups = {r.name: {"label": r.version, "project": r.project, "end": r.release_date} for r in raw}
    else:
        raw = frappe.get_all("PM Epic", filters=flt_, fields=["name", "epic_name", "project"])
        groups = {r.name: {"label": r.epic_name, "project": r.project} for r in raw}
    rows = build_rows(tasks, groups, key)
    columns = [
        {
            "label": _("Release") if by_release else _("Epic"),
            "fieldname": "label",
            "fieldtype": "Data",
            "width": 220,
        },
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 160,
        },
        {"label": _("Start"), "fieldname": "start", "fieldtype": "Date", "width": 110},
        {"label": _("End"), "fieldname": "end", "fieldtype": "Date", "width": 110},
        {"label": _("Tasks"), "fieldname": "tasks", "fieldtype": "Int", "width": 80},
        {"label": _("Done"), "fieldname": "done", "fieldtype": "Int", "width": 80},
        {"label": _("Complete"), "fieldname": "percent", "fieldtype": "Percent", "width": 100},
        {"label": _("State"), "fieldname": "state", "fieldtype": "Data", "width": 110},
    ]
    chart = {
        "data": {
            "labels": [r["label"] for r in rows],
            "datasets": [{"name": _("Complete %"), "values": [flt(r["percent"]) for r in rows]}],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
