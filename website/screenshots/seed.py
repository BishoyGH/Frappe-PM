# Demo data for site screenshots. Run from sites/: ../env/bin/python seed.py SITE
import sys

import frappe
from frappe.desk.page.setup_wizard.setup_wizard import setup_complete
from frappe.utils import add_days, today

frappe.init(site=sys.argv[1])
frappe.connect()
frappe.set_user("Administrator")
frappe.flags.in_test = True  # run the wizard synchronously
setup_complete(
    {
        "language": "English",
        "country": "United States",
        "timezone": "America/New_York",
        "currency": "USD",
        "full_name": "Admin",
        "email": "admin@example.com",
        "company_name": "Demo Co",
        "company_abbr": "DC",
        "domains": ["Services"],
        "chart_of_accounts": "Standard",
        "fy_start_date": add_days(today(), -200),
        "fy_end_date": add_days(today(), 165),
    }
)
frappe.flags.in_test = False
frappe.db.commit()
proj = frappe.get_doc(
    {
        "doctype": "Project",
        "company": "Demo Co",
        "project_name": "Mobile App",
        "pm_key": "MOB",
        "pm_lead": "Administrator",
    }
).insert()
epics = {}
for i, n in enumerate(["Onboarding", "Payments", "Notifications"]):
    epics[n] = (
        frappe.get_doc(
            {
                "doctype": "Agile Epic",
                "epic_name": n,
                "project": proj.name,
                "status": "Open",
                "start_date": add_days(today(), i * 14 - 10),
                "end_date": add_days(today(), i * 14 + 20),
            }
        )
        .insert()
        .name
    )


def sprint(name, status, start, end, goal):
    s = frappe.get_doc(
        {
            "doctype": "Agile Sprint",
            "sprint_name": name,
            "project": proj.name,
            "goal": goal,
            "start_date": add_days(today(), start),
            "end_date": add_days(today(), end),
        }
    ).insert()
    return s.name


s1 = sprint("Sprint 1", "Closed", -28, -15, "Ship sign-up")
s2 = sprint("Sprint 2", "Active", -14, 0, "Payments MVP")
s3 = sprint("Sprint 3", "Planned", 1, 14, "Notifications")


def task(subject, kind, pts, status, sprint=None, epic=None):
    t = frappe.get_doc(
        {
            "doctype": "Task",
            "subject": subject,
            "project": proj.name,
            "status": status,
            "pm_issue_type": kind,
            "pm_story_points": pts,
            "pm_sprint": sprint,
            "pm_epic": epic,
            "exp_start_date": add_days(today(), -5),
            "exp_end_date": add_days(today(), 5),
        }
    ).insert()
    return t


ob, pay, noti = epics["Onboarding"], epics["Payments"], epics["Notifications"]
for subj, k, p, st, sp, ep in [
    ("Sign-up form", "Story", 5, "Completed", s1, ob),
    ("Email verification", "Story", 3, "Completed", s1, ob),
    ("Card checkout", "Story", 8, "Working", s2, pay),
    ("Refund flow", "Story", 5, "Open", s2, pay),
    ("Fix rounding on totals", "Bug", 2, "Pending Review", s2, pay),
    ("Saved cards", "Story", 5, "Completed", s2, pay),
    ("Push opt-in screen", "Story", 3, "Open", s3, noti),
    ("Digest email", "Task", 2, "Open", s3, noti),
    ("Dark mode", "Story", 5, "Open", None, None),
    ("Crash on logout", "Bug", 3, "Open", None, None),
    ("Localise strings", "Task", 3, "Open", None, None),
]:
    task(subj, k, p, st, sp, ep)
frappe.db.set_value("Agile Sprint", s1, "status", "Closed")
frappe.db.set_value("Agile Sprint", s2, "status", "Active")
frappe.db.commit()
print("PROJECT", proj.name)
