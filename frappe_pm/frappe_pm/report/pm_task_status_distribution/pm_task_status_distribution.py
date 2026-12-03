import frappe
from frappe import _

from frappe_pm.utils import report_limit

STATUSES = ["Backlog", "Open", "In Progress", "In Review", "Blocked", "Completed", "Cancelled"]


def execute(filters=None):
    filters = frappe._dict(filters or {})
    conditions, values = "", {}
    if filters.get("project"):
        conditions = "where t.project = %(project)s"
        values["project"] = filters.project
    counts = frappe.db.sql(
        f"""select t.project, t.status, count(*) as n from `tabPM Task` t {conditions}
        group by t.project, t.status""",
        values,
        as_dict=True,
    )
    by_project = {}
    for c in counts:
        by_project.setdefault(c.project, {})[c.status] = c.n
    names = {
        p.name: p.project_name
        for p in frappe.get_all(
            "PM Project",
            filters={"name": ["in", list(by_project) or [""]]},
            fields=["name", "project_name"],
            limit_page_length=report_limit(),
        )
    }
    rows = []
    for project, statuses in by_project.items():
        row = {"project": project, "project_name": names.get(project, project)}
        row.update({s: statuses.get(s, 0) for s in STATUSES})
        row["total"] = sum(row[s] for s in STATUSES)
        rows.append(row)
    rows.sort(key=lambda r: -r["total"])
    columns = [
        {
            "label": _("Project"),
            "fieldname": "project",
            "fieldtype": "Link",
            "options": "PM Project",
            "width": 140,
        },
        {"label": _("Name"), "fieldname": "project_name", "fieldtype": "Data", "width": 200},
    ]
    columns += [{"label": _(s), "fieldname": s, "fieldtype": "Int", "width": 100} for s in STATUSES]
    columns.append({"label": _("Total"), "fieldname": "total", "fieldtype": "Int", "width": 80})
    chart = {
        "data": {
            "labels": [r["project_name"] for r in rows],
            "datasets": [{"name": _(s), "values": [r[s] for r in rows]} for s in STATUSES],
        },
        "type": "bar",
        "barOptions": {"stacked": 1},
    }
    return columns, rows, None, chart
