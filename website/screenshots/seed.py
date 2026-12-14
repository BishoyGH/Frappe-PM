# Run with: bench --site SITE console < seed.py   (demo data for site screenshots)
import frappe
from frappe.utils import add_days, today

frappe.set_user("Administrator")
frappe.db.set_single_value("System Settings", "setup_complete", 1)
frappe.db.sql("update `tabInstalled Application` set is_setup_complete=1")
frappe.db.set_single_value("System Settings", "enable_onboarding", 0)
frappe.db.set_single_value("Website Settings", "disable_signup", 1) if False else None

if not frappe.db.exists("Company", "Demo Co"):
    frappe.get_doc(
        {
            "doctype": "Company",
            "company_name": "Demo Co",
            "abbr": "DC",
            "default_currency": "USD",
            "country": "United States",
        }
    ).insert()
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
