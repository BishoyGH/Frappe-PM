"""Demo data used for screenshots and local trials: ``bench --site <site> execute frappe_pm.demo.seed``."""

import frappe
from frappe.utils import add_days, nowdate

CLIENT = "client@example.com"


def seed():
    frappe.set_user("Administrator")
    if not frappe.db.exists("User", CLIENT):
        user = frappe.get_doc(
            {"doctype": "User", "email": CLIENT, "first_name": "Acme Client", "send_welcome_email": 0}
        )
        user.append("roles", {"role": "PM Client"})
        user.insert(ignore_permissions=True)
    from frappe.utils.password import update_password

    update_password(CLIENT, "client-demo-pass")

    project = frappe.get_doc(
        {
            "doctype": "PM Project",
            "project_name": "Website Redesign",
            "status": "Active",
            "start_date": nowdate(),
            "end_date": add_days(nowdate(), 60),
            "members": [{"user": CLIENT}, {"user": "Administrator"}],
        }
    ).insert()
    sprint = frappe.get_doc(
        {
            "doctype": "PM Sprint",
            "sprint_name": "Sprint 1",
            "project": project.name,
            "start_date": nowdate(),
            "end_date": add_days(nowdate(), 14),
        }
    ).insert()
    frappe.get_doc(
        {
            "doctype": "PM Milestone",
            "milestone_name": "Design sign-off",
            "project": project.name,
            "due_date": add_days(nowdate(), 21),
        }
    ).insert()
    for subject, status, points in (
        ("Create wireframes", "Completed", 3),
        ("Build homepage", "In Progress", 5),
        ("Write copy", "Open", 2),
        ("QA pass", "Backlog", 3),
    ):
        frappe.get_doc(
            {
                "doctype": "PM Task",
                "subject": subject,
                "project": project.name,
                "sprint": sprint.name,
                "status": status,
                "story_points": points,
                "start_date": nowdate(),
                "due_date": add_days(nowdate(), 10),
            }
        ).insert()
    frappe.db.commit()
    return {"project": project.name, "sprint": sprint.name}
