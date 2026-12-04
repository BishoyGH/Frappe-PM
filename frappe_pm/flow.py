"""Flow helpers: reconstruct task status history from Version logs (cumulative flow, cycle time)."""

import json

import frappe
from frappe.utils import getdate

OPEN_STATES = ("Backlog", "Open", "In Progress", "In Review", "Blocked")
STATES = OPEN_STATES + ("Completed",)


def status_timeline(created, current_status, changes):
    """Return [(date, status), ...] oldest first.

    created: creation date; current_status: status now; changes: [(date, old, new), ...] oldest first.
    The first entry is the status the task was created with (the first change's old value).
    """
    first = changes[0][1] if changes else current_status
    timeline = [(getdate(created), first)]
    for date, _old, new in changes:
        timeline.append((getdate(date), new))
    return timeline


def status_on(timeline, day):
    """Status of a task on `day`, or None if it did not exist yet."""
    day = getdate(day)
    status = None
    for date, st in timeline:
        if date <= day:
            status = st
        else:
            break
    return status


def first_reached(timeline, status):
    """First date the task entered `status` after creation (or at creation), else None."""
    for date, st in timeline:
        if st == status:
            return date
    return None


def load_timelines(tasks):
    """tasks: dicts with name, creation, status. Returns {name: timeline} using Version logs."""
    names = [t["name"] for t in tasks]
    changes = {n: [] for n in names}
    if names:
        versions = frappe.get_all(
            "Version",
            filters={"ref_doctype": "PM Task", "docname": ["in", names]},
            fields=["docname", "creation", "data"],
            order_by="creation asc",
            limit_page_length=0,
        )
        for v in versions:
            try:
                data = json.loads(v.data or "{}")
            except ValueError:
                continue
            for row in data.get("changed") or []:
                if row and row[0] == "status":
                    changes[v.docname].append((v.creation, row[1], row[2]))
    return {t["name"]: status_timeline(t["creation"], t["status"], changes[t["name"]]) for t in tasks}
