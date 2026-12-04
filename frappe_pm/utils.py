import frappe
from frappe.utils import add_days, getdate

_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def working_days():
    raw = frappe.db.get_single_value("PM Settings", "working_days") or "Mon Tue Wed Thu Fri"
    return {d for d in raw.replace(",", " ").split() if d in _DAYS}


def holiday_dates():
    """Dates of the Holiday List chosen in PM Settings (empty set when none is chosen)."""
    name = frappe.db.get_single_value("PM Settings", "holiday_list")
    if not name:
        return set()
    return {
        getdate(d)
        for d in frappe.get_all(
            "PM Holiday", filters={"parent": name, "parenttype": "PM Holiday List"}, pluck="holiday_date"
        )
    }


def is_working_day(date, days=None, holidays=None):
    """True when the weekday is a working day and the date is not in the PM Settings holiday list."""
    days = days or working_days()
    holidays = holiday_dates() if holidays is None else holidays
    d = getdate(date)
    return _DAYS[d.weekday()] in days and d not in holidays


def add_working_days(date, n):
    """Add n working days (n may be negative); n == 0 returns date unchanged. Skips holidays."""
    days, holidays = working_days(), holiday_dates()
    d = getdate(date)
    step = 1 if n >= 0 else -1
    remaining = abs(n)
    while remaining:
        d = add_days(d, step)
        if is_working_day(d, days, holidays):
            remaining -= 1
    return d


def working_days_between(start, end):
    """Number of working days from start (inclusive) to end (exclusive)."""
    days, holidays = working_days(), holiday_dates()
    d, end, n = getdate(start), getdate(end), 0
    while d < end:
        n += is_working_day(d, days, holidays)
        d = add_days(d, 1)
    return n


def user_timezone(user=None):
    """The user's own time zone, else the system time zone."""
    tz = frappe.db.get_value("User", user or frappe.session.user, "time_zone")
    return tz or frappe.db.get_single_value("System Settings", "time_zone") or "UTC"


def today(user=None, now=None):
    """Today's date in the user's time zone. Due dates are plain dates, so overdue checks compare
    against the user's local calendar day, not the server's (``now`` is a UTC datetime, for tests)."""
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    try:
        zone = ZoneInfo(user_timezone(user))
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo("UTC")
    return (now or datetime.now(timezone.utc)).astimezone(zone).date()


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


def recalculate_project_cost(project):
    """Actual cost = labour from submitted timesheets + approved expense claims."""
    labour = frappe.db.sql(
        """select coalesce(sum(tl.hours * tl.costing_rate),0) from `tabPM Time Log` tl
		join `tabPM Timesheet` ts on ts.name = tl.parent
		where ts.docstatus = 1 and tl.project = %s""",
        project,
    )[0][0]
    expenses = frappe.db.sql(
        "select coalesce(sum(amount),0) from `tabPM Expense Claim` where project = %s and status = 'Approved'",
        project,
    )[0][0]
    frappe.db.set_value("PM Project", project, "actual_cost", labour + expenses, update_modified=False)
