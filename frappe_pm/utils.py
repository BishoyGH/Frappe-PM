import frappe
from frappe.utils import add_days, getdate

_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def working_days():
    raw = frappe.db.get_single_value("PM Settings", "working_days") or "Mon Tue Wed Thu Fri"
    return {d for d in raw.replace(",", " ").split() if d in _DAYS}


def is_working_day(date, days=None):
    days = days or working_days()
    return _DAYS[getdate(date).weekday()] in days


def add_working_days(date, n):
    """Add n working days (n may be negative); n == 0 returns date unchanged."""
    days = working_days()
    d = getdate(date)
    step = 1 if n >= 0 else -1
    remaining = abs(n)
    while remaining:
        d = add_days(d, step)
        if is_working_day(d, days):
            remaining -= 1
    return d


def approve_timesheet(name):
    """Run a draft PM Timesheet through the approval workflow (submit for approval, then approve)."""
    from frappe.model.workflow import apply_workflow

    doc = frappe.get_doc("PM Timesheet", name)
    doc = apply_workflow(doc, "Submit for Approval")
    return apply_workflow(doc, "Approve")


DEFAULT_REPORT_LIMIT = 5000


def report_limit():
    """Max rows a report reads. Override with ``pm_report_row_limit`` in site_config.json."""
    limit = frappe.conf.get("pm_report_row_limit")
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        return DEFAULT_REPORT_LIMIT
    return limit if limit > 0 else DEFAULT_REPORT_LIMIT
