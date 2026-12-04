import frappe
from frappe import _

from frappe_pm.utils import report_limit

OPEN_RISK = ["Open", "Mitigating"]
OPEN_ISSUE = ["Open", "In Progress"]


def execute(filters=None):
    filters = frappe._dict(filters or {})
    flt = {"project": filters.project} if filters.get("project") else {}
    by_project = {}

    def row(project):
        return by_project.setdefault(
            project,
            {
                "project": project,
                "open_risks": 0,
                "high_risks": 0,
                "occurred_risks": 0,
                "open_issues": 0,
                "urgent_issues": 0,
            },
        )

    for r in frappe.get_list(
        "PM Risk", filters=flt, fields=["project", "status", "score"], limit_page_length=report_limit()
    ):
        if r.status in OPEN_RISK:
            row(r.project)["open_risks"] += 1
            if (r.score or 0) >= 9:
                row(r.project)["high_risks"] += 1
        elif r.status == "Occurred":
            row(r.project)["occurred_risks"] += 1
    for i in frappe.get_list(
        "PM Issue", filters=flt, fields=["project", "status", "priority"], limit_page_length=report_limit()
    ):
        if i.status in OPEN_ISSUE:
            row(i.project)["open_issues"] += 1
            if i.priority == "Urgent":
                row(i.project)["urgent_issues"] += 1
    names = {
        p.name: p.project_name
        for p in frappe.get_all(
            "PM Project", filters={"name": ["in", list(by_project) or [""]]}, fields=["name", "project_name"]
        )
    }
    rows = list(by_project.values())
    for r in rows:
        r["project_name"] = names.get(r["project"], r["project"])
    rows.sort(
        key=lambda r: -(r["high_risks"] * 3 + r["urgent_issues"] * 2 + r["open_risks"] + r["open_issues"])
    )
    cols = [
        ("project", "Project", "Link", 140),
        ("project_name", "Name", "Data", 200),
        ("open_risks", "Open Risks", "Int", 100),
        ("high_risks", "High Risks", "Int", 100),
        ("occurred_risks", "Occurred Risks", "Int", 120),
        ("open_issues", "Open Issues", "Int", 100),
        ("urgent_issues", "Urgent Issues", "Int", 110),
    ]
    columns = [
        {
            "label": _(label),
            "fieldname": f,
            "fieldtype": t,
            "width": w,
            **({"options": "PM Project"} if t == "Link" else {}),
        }
        for f, label, t, w in cols
    ]
    chart = {
        "data": {
            "labels": [r["project_name"] for r in rows],
            "datasets": [
                {"name": _("Open Risks"), "values": [r["open_risks"] for r in rows]},
                {"name": _("Open Issues"), "values": [r["open_issues"] for r in rows]},
            ],
        },
        "type": "bar",
    }
    return columns, rows, None, chart
