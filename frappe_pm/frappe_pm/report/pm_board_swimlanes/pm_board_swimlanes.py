import frappe
from frappe import _

from frappe_pm.flow import STATES
from frappe_pm.utils import report_limit

PRIORITIES = ("Urgent", "High", "Medium", "Low")


def build_lanes(tasks, lane_of):
    """tasks: dicts with name, status. lane_of(task) -> list of lane names. Returns rows by lane."""
    lanes = {}
    for t in tasks:
        if t["status"] == "Cancelled":
            continue
        for lane in lane_of(t) or [""]:
            row = lanes.setdefault(lane, {"lane": lane, "total": 0, **{s: 0 for s in STATES}})
            if t["status"] in STATES:
                row[t["status"]] += 1
            row["total"] += 1
    return list(lanes.values())


def execute(filters=None):
    filters = frappe._dict(filters or {})
    group_by = filters.get("group_by") or "Assignee"
    flt_ = {"project": filters.project} if filters.get("project") else {}
    tasks = frappe.get_list(
        "PM Task",
        filters=flt_,
        fields=["name", "status", "priority", "epic"],
        limit_page_length=report_limit(),
    )
    if group_by == "Assignee":
        assigned = {}
        for a in frappe.get_all(
            "ToDo",
            filters={
                "reference_type": "PM Task",
                "status": "Open",
                "reference_name": ["in", [t.name for t in tasks]],
            },
            fields=["reference_name", "allocated_to"],
            limit_page_length=0,
        ):
            assigned.setdefault(a.reference_name, []).append(a.allocated_to)

        def lane_of(t):
            return [frappe.utils.get_fullname(u) for u in assigned.get(t["name"], [])] or [_("Unassigned")]
    elif group_by == "Epic":
        names = {e.name: e.epic_name for e in frappe.get_all("PM Epic", fields=["name", "epic_name"])}

        def lane_of(t):
            return [names.get(t["epic"]) or t["epic"] or _("No Epic")]
    else:

        def lane_of(t):
            return [t["priority"] or _("No Priority")]

    rows = build_lanes(tasks, lane_of)
    if group_by == "Priority":
        order = {p: i for i, p in enumerate(PRIORITIES)}
        rows.sort(key=lambda r: order.get(r["lane"], 99))
    else:
        rows.sort(key=lambda r: (-r["total"], r["lane"]))
    columns = [{"label": _(group_by), "fieldname": "lane", "fieldtype": "Data", "width": 200}]
    columns += [{"label": _(s), "fieldname": s, "fieldtype": "Int", "width": 100} for s in STATES]
    columns.append({"label": _("Total"), "fieldname": "total", "fieldtype": "Int", "width": 80})
    chart = {
        "data": {
            "labels": [r["lane"] for r in rows],
            "datasets": [{"name": _(s), "values": [r[s] for r in rows]} for s in STATES],
        },
        "type": "bar",
        "barOptions": {"stacked": 1},
    }
    return columns, rows, None, chart
