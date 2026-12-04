import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate

from frappe_pm.resources import LEVELS, fetch_allocations, week_starts, weekly_load


def execute(filters=None):
    filters = filters or {}
    start = getdate(filters.get("from_date") or nowdate())
    end = getdate(filters.get("to_date") or add_days(start, 27))
    weeks = week_starts(start, end)[:26]
    min_level = LEVELS.get(filters.get("min_proficiency") or "Beginner", 1)
    profiles = frappe.get_all(
        "PM Resource Profile",
        fields=["name", "user", "job_title", "weekly_capacity_hours"],
        limit_page_length=0,
    )
    skills = {}
    for s in frappe.get_all(
        "PM Resource Skill",
        filters={"parenttype": "PM Resource Profile"},
        fields=["parent", "skill", "proficiency"],
        limit_page_length=0,
    ):
        skills.setdefault(s.parent, {})[s.skill] = s.proficiency
    wanted = filters.get("skill")
    allocs = fetch_allocations(weeks[0], add_days(weeks[-1], 6))
    columns = [
        {"label": _("User"), "fieldname": "user", "fieldtype": "Link", "options": "User", "width": 200},
        {"label": _("Job Title"), "fieldname": "job_title", "fieldtype": "Data", "width": 150},
        {"label": _("Skill Level"), "fieldname": "proficiency", "fieldtype": "Data", "width": 110},
        {"label": _("Peak Load %"), "fieldname": "peak", "fieldtype": "Percent", "width": 100},
        {"label": _("Free % (min)"), "fieldname": "free_percent", "fieldtype": "Percent", "width": 100},
        {"label": _("Free Hours/Week"), "fieldname": "free_hours", "fieldtype": "Float", "width": 120},
    ]
    rows = []
    for p in profiles:
        level = (skills.get(p.name) or {}).get(wanted) if wanted else None
        if wanted and LEVELS.get(level or "", 0) < min_level:
            continue
        peak = max(weekly_load([a for a in allocs if a.user == p.user], weeks) or [0])
        free = max(0.0, 100 - peak)
        if free <= 0:
            continue
        rows.append(
            {
                "user": p.user,
                "job_title": p.job_title,
                "proficiency": level or "",
                "peak": peak,
                "free_percent": free,
                "free_hours": round(free / 100 * (flt(p.weekly_capacity_hours) or 40), 1),
            }
        )
    rows.sort(key=lambda r: -r["free_percent"])
    return columns, rows
