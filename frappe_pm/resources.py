"""Resource planning helpers: weekly load, availability and rate lookup."""

import frappe
from frappe.utils import add_days, flt, getdate

LEVELS = {"Beginner": 1, "Intermediate": 2, "Advanced": 3, "Expert": 4}


def week_starts(from_date, to_date):
    """Mondays of every week that touches the range."""
    d = getdate(from_date)
    d = add_days(d, -d.weekday())
    end = getdate(to_date)
    out = []
    while d <= end:
        out.append(d)
        d = add_days(d, 7)
    return out


def weekly_load(allocations, weeks):
    """Allocated % per week for one user. Allocations overlapping a week count in full."""
    load = []
    for ws in weeks:
        we = add_days(ws, 6)
        load.append(
            sum(
                flt(a["allocation_percent"])
                for a in allocations
                if getdate(a["start_date"]) <= we and getdate(a["end_date"]) >= ws
            )
        )
    return load


def load_status(pct):
    if pct > 100:
        return "Over"
    if pct >= 80:
        return "Full"
    return "Available"


def fetch_allocations(from_date, to_date, users=None):
    filters = {"start_date": ["<=", to_date], "end_date": [">=", from_date]}
    if users:
        filters["user"] = ["in", users]
    return frappe.get_all(
        "PM Resource Allocation",
        filters=filters,
        fields=["user", "project", "start_date", "end_date", "allocation_percent"],
        limit_page_length=0,
    )


def user_rates(user):
    """(billing, costing) for a user: own rate first, then the rate card of their role."""
    prof = frappe.db.get_value(
        "PM Resource Profile", user, ["billing_rate", "costing_rate", "rate_card"], as_dict=True
    )
    if not prof:
        return 0.0, 0.0
    bill, cost = flt(prof.billing_rate), flt(prof.costing_rate)
    if prof.rate_card and not (bill and cost):
        card = frappe.db.get_value(
            "PM Rate Card", prof.rate_card, ["billing_rate", "costing_rate"], as_dict=True
        )
        if card:
            bill = bill or flt(card.billing_rate)
            cost = cost or flt(card.costing_rate)
    return bill, cost
