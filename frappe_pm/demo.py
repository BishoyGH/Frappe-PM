"""Demo data used for screenshots and local trials: ``bench --site <site> execute frappe_pm.demo.seed``."""

import frappe
from frappe.desk.form import assign_to
from frappe.utils import add_days, getdate, nowdate

CLIENT = "client@example.com"


def ensure_outbound_email():
    """Demo sites have no mail server; add a default outgoing account so emails reach the Email Queue."""
    if frappe.db.exists("Email Account", {"default_outgoing": 1}):
        return
    frappe.flags.in_patch = True  # skip the live SMTP connection check
    frappe.get_doc(
        {
            "doctype": "Email Account",
            "email_id": "notifications@example.com",
            "email_account_name": "PM Demo Outbound",
            "enable_outgoing": 1,
            "default_outgoing": 1,
            "smtp_server": "localhost",
            "smtp_port": 25,
            "always_use_account_email_id_as_sender": 1,
        }
    ).insert(ignore_permissions=True)
    frappe.flags.in_patch = False


def seed():
    frappe.set_user("Administrator")
    _skip_setup_wizard()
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
            "phases": [
                {
                    "phase_name": "Discovery",
                    "status": "Completed",
                    "start_date": nowdate(),
                    "end_date": add_days(nowdate(), 14),
                },
                {
                    "phase_name": "Design",
                    "status": "In Progress",
                    "start_date": add_days(nowdate(), 15),
                    "end_date": add_days(nowdate(), 35),
                },
                {
                    "phase_name": "Build",
                    "status": "Planned",
                    "start_date": add_days(nowdate(), 36),
                    "end_date": add_days(nowdate(), 60),
                },
            ],
        }
    ).insert()
    frappe.get_doc(
        {"doctype": "PM Project Favourite", "user": "Administrator", "project": project.name}
    ).insert(ignore_permissions=True)
    sprint = frappe.get_doc(
        {
            "doctype": "PM Sprint",
            "sprint_name": "Sprint 1",
            "project": project.name,
            "start_date": nowdate(),
            "end_date": add_days(nowdate(), 14),
        }
    ).insert()
    frappe.db.set_value("PM Sprint", sprint.name, "capacity_points", 13)
    sprint2 = frappe.get_doc(
        {
            "doctype": "PM Sprint",
            "sprint_name": "Sprint 2",
            "project": project.name,
            "start_date": add_days(nowdate(), 15),
            "end_date": add_days(nowdate(), 29),
            "capacity_points": 10,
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
    frappe.get_doc(
        {
            "doctype": "File",
            "file_name": "Brand-guidelines.txt",
            "content": b"Brand guidelines v1",
            "attached_to_doctype": "PM Project",
            "attached_to_name": project.name,
            "is_private": 1,
            "pm_shared_with_client": 1,
        }
    ).insert(ignore_permissions=True)
    frappe.db.set_value("PM Project", project.name, {"billing_type": "Milestone", "actual_cost": 14500})
    kickoff = None
    for title, due, status, amount in [
        ("Kick-off", -20, "Completed", 10000),
        ("Content freeze", -3, "Pending", 15000),
        ("Launch", 40, "Pending", 25000),
    ]:
        ms = frappe.get_doc(
            {
                "doctype": "PM Milestone",
                "milestone_name": title,
                "project": project.name,
                "due_date": add_days(nowdate(), due),
                "status": status,
                "completed_on": add_days(nowdate(), due) if status == "Completed" else None,
                "billing_amount": amount,
                "depends_on": kickoff,
            }
        ).insert()
        kickoff = kickoff or ms.name
        if title == "Content freeze":
            ms.client_approval = "Awaiting Client"
            ms.save()
            frappe.get_doc(
                {
                    "doctype": "Comment",
                    "comment_type": "Comment",
                    "subject": "Client Portal",
                    "reference_doctype": "PM Milestone",
                    "reference_name": ms.name,
                    "comment_email": "client@example.com",
                    "comment_by": "Demo Client",
                    "content": "Can we get one more review round on the homepage copy?",
                }
            ).insert(ignore_permissions=True)
    frappe.get_doc(
        {
            "doctype": "PM Risk",
            "title": "Vendor delay",
            "project": project.name,
            "probability": "High",
            "impact": "Critical",
        }
    ).insert()
    frappe.get_doc(
        {
            "doctype": "PM Risk",
            "title": "Scope creep",
            "project": project.name,
            "probability": "Medium",
            "impact": "Medium",
        }
    ).insert()
    frappe.get_doc(
        {
            "doctype": "PM Issue",
            "title": "Checkout fails on Safari",
            "project": project.name,
            "priority": "Urgent",
        }
    ).insert()
    task_names = {}
    priorities = {
        "Create wireframes": "Low",
        "Build homepage": "Urgent",
        "Write copy": "Medium",
        "QA pass": "High",
    }
    for subject, status, points in (
        ("Create wireframes", "Completed", 3),
        ("Build homepage", "In Progress", 5),
        ("Write copy", "Open", 2),
        ("QA pass", "Backlog", 3),
    ):
        task = frappe.get_doc(
            {
                "doctype": "PM Task",
                "subject": subject,
                "project": project.name,
                "sprint": sprint.name,
                "status": status,
                "priority": priorities[subject],
                "story_points": points,
                "estimated_hours": points * 2,
                "start_date": add_days(nowdate(), -5),
                "due_date": add_days(
                    nowdate(), {"Completed": -1, "In Progress": 0, "Open": 3}.get(status, 10)
                ),
            }
        ).insert()
        task_names[subject] = task.name
        if status != "Completed" or subject == "Create wireframes":
            assign_to.add({"assign_to": ["Administrator"], "doctype": "PM Task", "name": task.name})
    # Administrator watches a task; the client's comment and a status change notify them
    from frappe_pm.notifications import notify_watchers

    watched = frappe.get_doc("PM Task", task_names["Build homepage"])
    frappe.get_doc(
        {
            "doctype": "Document Follow",
            "ref_doctype": "PM Task",
            "ref_docname": watched.name,
            "user": "Administrator",
        }
    ).insert(ignore_permissions=True)
    watched.add_comment("Comment", "Can we see a preview before Friday?")
    notify_watchers(watched, f"{watched.subject}: status changed from Open to In Progress", actor=CLIENT)
    notify_watchers(watched, f"New comment on {watched.subject}", actor=CLIENT)
    frappe.db.set_single_value("PM Settings", "allow_overlapping_time", 1)
    from frappe_pm.api import log_time
    from frappe_pm.utils import approve_timesheet

    for hours, task, notes, billable in (
        (6, "Build homepage", "Layout", 1),
        (3, "Create wireframes", "Wireframes", 0),
    ):
        ts = log_time(project.name, hours, task=task_names[task], notes=notes, billable=billable)
        approve_timesheet(ts)
    from frappe.model.workflow import apply_workflow

    pending = log_time(project.name, 2, task=task_names["Build homepage"], notes="Review fixes", billable=1)
    apply_workflow(frappe.get_doc("PM Timesheet", pending), "Submit for Approval")
    budget = frappe.get_doc(
        {
            "doctype": "PM Project Budget",
            "project": project.name,
            "status": "Draft",
            "alert_threshold_percent": 90,
            "lines": [
                {"category": "Labor", "planned_amount": 12000, "actual_amount": 11500},
                {"category": "Software", "planned_amount": 2500, "actual_amount": 2700},
                {"category": "Travel", "planned_amount": 1500, "actual_amount": 400},
            ],
        }
    ).insert()
    apply_workflow(budget, "Submit for Approval")
    seed_expenses_and_cost_metrics(project.name)
    seed_invoice(project.name)
    if not frappe.db.exists("PM Resource Profile", {"user": "Administrator"}):
        frappe.get_doc(
            {"doctype": "PM Resource Profile", "user": "Administrator", "weekly_capacity_hours": 40}
        ).insert()
    seed_resource_planning(project.name)
    seed_backlog(project.name, sprint2.name)
    seed_roadmap(project.name)
    seed_permissions(project.name)
    seed_archived_project()
    seed_change_request_and_holidays(project.name)
    seed_task_links(project.name)
    seed_gantt_chain(project.name)
    seed_program(project.name)
    frappe.db.commit()
    return {"project": project.name, "sprint": sprint.name}


def seed_gantt_chain(project):
    """A dependency chain with a baseline, so the Gantt shows critical path and baseline overlay."""
    spec = [
        ("Gantt: Research", 1, 5, []),
        ("Gantt: Build prototype", 6, 14, [0]),
        ("Gantt: Write copy", 6, 8, [0]),
        ("Gantt: Launch review", 15, 17, [1, 2]),
    ]
    tasks = []
    for subject, s0, s1, deps in spec:
        tasks.append(
            frappe.get_doc(
                {
                    "doctype": "PM Task",
                    "subject": subject,
                    "project": project,
                    "start_date": add_days(nowdate(), s0),
                    "due_date": add_days(nowdate(), s1),
                    "depends_on": [{"depends_on_task": tasks[i].name} for i in deps],
                }
            ).insert()
        )
    frappe.get_doc({"doctype": "PM Baseline", "title": "Gantt demo baseline", "project": project}).insert()
    # the plan slips after the baseline was taken
    for task, shift in ((tasks[1], 3), (tasks[3], 5)):
        task.reload()
        task.start_date = add_days(task.start_date, shift)
        task.due_date = add_days(task.due_date, shift)
        task.save()


def seed_task_links(project):
    """A blocked task with linked tasks, for the task depth screenshot."""
    base = frappe.get_doc(
        {
            "doctype": "PM Task",
            "subject": "Finalise brand guidelines",
            "project": project,
            "status": "In Progress",
        }
    ).insert()
    other = frappe.get_doc({"doctype": "PM Task", "subject": "Logo exploration", "project": project}).insert()
    frappe.get_doc(
        {
            "doctype": "PM Task",
            "subject": "Design landing page hero",
            "project": project,
            "status": "Open",
            "depends_on": [{"depends_on_task": base.name}],
            "task_links": [{"link_type": "Relates To", "linked_task": other.name}],
        }
    ).insert()


def seed_change_request_and_holidays(project):
    """A change request waiting for approval, and a holiday list used for working-day math."""
    from frappe.model.workflow import apply_workflow

    cr = frappe.get_doc(
        {
            "doctype": "PM Change Request",
            "title": "Add multi-language support",
            "project": project,
            "schedule_impact_days": 5,
            "cost_impact": 4200,
            "justification": "Two new markets need translated content.",
        }
    ).insert()
    apply_workflow(cr, "Submit for Approval")
    if not frappe.db.exists("PM Holiday List", "PM Demo Holidays"):
        year = getdate(nowdate()).year
        frappe.get_doc(
            {
                "doctype": "PM Holiday List",
                "list_name": "PM Demo Holidays",
                "holidays": [
                    {"holiday_date": f"{year}-01-01", "description": "New Year"},
                    {"holiday_date": f"{year}-12-25", "description": "Christmas"},
                ],
            }
        ).insert()
    frappe.db.set_single_value("PM Settings", "holiday_list", "PM Demo Holidays")


def seed_archived_project():
    """A finished project that was archived, so the Archived indicator and Restore button have data."""
    project = frappe.get_doc(
        {
            "doctype": "PM Project",
            "project_name": "Legacy Intranet",
            "status": "Completed",
            "start_date": add_days(nowdate(), -120),
            "end_date": add_days(nowdate(), -30),
        }
    ).insert()
    project.archive()
    return project.name


def seed_backlog(project, sprint2):
    """Groomed backlog (ranked, unscheduled) plus a task already planned into the next sprint."""
    for rank, (subject, points, priority) in enumerate(
        (
            ("Set up analytics", 3, "High"),
            ("Redesign footer", 2, "Medium"),
            ("Accessibility audit", 5, "High"),
            ("Add dark mode", 8, "Low"),
            ("Migrate blog posts", 5, "Medium"),
        ),
        start=1,
    ):
        frappe.get_doc(
            {
                "doctype": "PM Task",
                "subject": subject,
                "project": project,
                "status": "Backlog",
                "priority": priority,
                "story_points": points,
                "backlog_rank": rank,
            }
        ).insert()
    frappe.get_doc(
        {
            "doctype": "PM Task",
            "subject": "Newsletter signup form",
            "project": project,
            "sprint": sprint2,
            "status": "Open",
            "priority": "Medium",
            "story_points": 3,
        }
    ).insert()
    for subject, severity, priority in (
        ("Checkout button unresponsive on Safari", "Critical", "Urgent"),
        ("Footer links overlap on mobile", "Minor", "Low"),
        ("Search returns stale results", "", "High"),
    ):
        frappe.get_doc(
            {
                "doctype": "PM Task",
                "subject": subject,
                "project": project,
                "task_type": "Bug",
                "status": "Open",
                "severity": severity,
                "priority": priority,
            }
        ).insert()
    # WIP limit last so the seeded board is not rejected while it is being built
    doc = frappe.get_doc("PM Project", project)
    doc.append("wip_limits", {"status": "In Review", "wip_limit": 3})
    doc.append("wip_limits", {"status": "In Progress", "wip_limit": 5})
    doc.save()


def seed_assignment_alerts():
    """Seed the assignment and @mention alerts a teammate would send Administrator, so those alerts show in the bell."""
    task = frappe.get_all("PM Task", fields=["name", "subject"], limit=1)[0]
    frappe.get_doc(
        {
            "doctype": "Notification Log",
            "type": "Assignment",
            "for_user": "Administrator",
            "from_user": CLIENT,
            "subject": f"Acme Client assigned a new task {task.subject} to you",
            "document_type": "PM Task",
            "document_name": task.name,
        }
    ).insert(ignore_permissions=True)
    frappe.get_doc(
        {
            "doctype": "Notification Log",
            "type": "Mention",
            "for_user": "Administrator",
            "from_user": CLIENT,
            "subject": f"Acme Client mentioned you in a comment on {task.subject}",
            "document_type": "PM Task",
            "document_name": task.name,
        }
    ).insert(ignore_permissions=True)
    frappe.db.commit()


def _skip_setup_wizard():
    """Mark every installed app as set up so Desk opens instead of the setup wizard."""
    frappe.db.set_single_value(
        "System Settings",
        {
            "setup_complete": 1,
            "language": "en",
            "time_zone": "UTC",
            "country": "United States",
            "date_format": "yyyy-mm-dd",
            "number_format": "#,###.##",
        },
    )
    frappe.db.set_value("User", "Administrator", {"language": "en", "time_zone": "UTC"})
    frappe.db.sql("update `tabInstalled Application` set is_setup_complete = 1")
    frappe.db.commit()
    frappe.clear_cache()


MEMBER = "member@example.com"


def seed_permissions(shared_project):
    """A Team Member who belongs to one project, plus a second project they must not see."""
    if not frappe.db.exists("User", MEMBER):
        user = frappe.get_doc(
            {"doctype": "User", "email": MEMBER, "first_name": "Maya Member", "send_welcome_email": 0}
        )
        user.append("roles", {"role": "Team Member"})
        user.insert(ignore_permissions=True)
    from frappe.utils.password import update_password

    update_password(MEMBER, "member-demo-pass")
    mine = frappe.get_doc(
        {
            "doctype": "PM Project",
            "project_name": "Mobile App",
            "status": "Active",
            "budget": 45000,
            "members": [{"user": MEMBER}, {"user": "Administrator"}],
        }
    ).insert()
    frappe.get_doc({"doctype": "PM Task", "subject": "Build login screen", "project": mine.name}).insert()
    frappe.get_doc(
        {
            "doctype": "PM Project",
            "project_name": "Confidential Acquisition",
            "status": "Active",
            "is_private": 1,
            "budget": 250000,
            "members": [{"user": "Administrator"}],
        }
    ).insert()


def seed_program(shared_project):
    """A program grouping two sub-projects so the portfolio rollup has data."""
    program = frappe.get_doc(
        {"doctype": "PM Project", "project_name": "Digital Transformation Program", "status": "Active"}
    ).insert()
    frappe.db.set_value("PM Project", shared_project, "parent_project", program.name)
    mobile = frappe.db.get_value("PM Project", {"project_name": "Mobile App"})
    if mobile:
        frappe.db.set_value("PM Project", mobile, "parent_project", program.name)
        frappe.get_doc("PM Project", mobile).save()
    frappe.get_doc("PM Project", shared_project).save()
    return program.name


def seed_expenses_and_cost_metrics(project):
    """Approved expense claims plus a budget and progress so earned value shows real figures."""
    from frappe_pm.utils import recalculate_project_cost

    for desc, category, amount, status in [
        ("Design tool licences", "Software", 2700, "Approved"),
        ("Client workshop travel", "Travel", 400, "Approved"),
        ("Stock photography", "Other", 650, "Draft"),
    ]:
        frappe.get_doc(
            {
                "doctype": "PM Expense Claim",
                "project": project,
                "description": desc,
                "category": category,
                "amount": amount,
                "expense_date": nowdate(),
                "status": status,
            }
        ).insert()
    recalculate_project_cost(project)
    cost = frappe.db.get_value("PM Project", project, "actual_cost") or 0
    # labour cost from timesheets is small in the demo, so top up to a believable spend
    frappe.db.set_value(
        "PM Project", project, {"budget": 16000, "percent_complete": 40, "actual_cost": cost + 9000}
    )


def seed_invoice(project):
    """Draft an invoice from the demo project's submitted billable time, if there is any."""
    from frappe_pm.frappe_pm.doctype.pm_invoice.pm_invoice import billable_rows

    dates = frappe.db.sql(
        """select min(date(tl.from_time)), max(date(tl.from_time)) from `tabPM Time Log` tl
		join `tabPM Timesheet` ts on ts.name = tl.parent
		where ts.docstatus = 1 and tl.project = %s and tl.billable = 1""",
        project,
    )[0]
    if not dates[0] or not billable_rows(project, dates[0], dates[1]):
        return
    frappe.get_doc(
        {
            "doctype": "PM Invoice",
            "project": project,
            "from_date": dates[0],
            "to_date": dates[1],
            "items": billable_rows(project, dates[0], dates[1]),
            "status": "Issued",
            "invoice_date": frappe.utils.today(),
        }
    ).insert()


def seed_roadmap(project):
    """Epics and releases with scheduled tasks so the roadmap and swimlane reports have data."""
    epics = [
        frappe.get_doc({"doctype": "PM Epic", "epic_name": n, "project": project, "status": "Open"}).insert()
        for n in ("Brand Refresh", "Checkout Experience")
    ]
    releases = [
        frappe.get_doc(
            {
                "doctype": "PM Release",
                "version": v,
                "project": project,
                "status": "Planned",
                "release_date": add_days(nowdate(), days),
            }
        ).insert()
        for v, days in (("v1.0", 30), ("v1.1", 55))
    ]
    tasks = frappe.get_all(
        "PM Task", {"project": project, "task_type": ["!=", "Epic"]}, pluck="name", order_by="creation asc"
    )
    for i, name in enumerate(tasks):
        task = frappe.get_doc("PM Task", name)
        task.epic = epics[i % 2].name
        task.release = releases[0].name if i % 3 else releases[1].name
        if not task.start_date:
            task.start_date = add_days(nowdate(), i * 3)
            task.due_date = add_days(nowdate(), i * 3 + 10)
        task.save()


def seed_resource_planning(project):
    """Rate card, a skill and overlapping allocations so the capacity reports have data."""
    if not frappe.db.exists("PM Rate Card", "Senior Developer"):
        frappe.get_doc(
            {
                "doctype": "PM Rate Card",
                "role_name": "Senior Developer",
                "billing_rate": 120,
                "costing_rate": 70,
            }
        ).insert()
    if not frappe.db.exists("PM Skill", "Python"):
        frappe.get_doc({"doctype": "PM Skill", "skill_name": "Python"}).insert()
    prof = frappe.get_doc("PM Resource Profile", "Administrator")
    prof.rate_card = "Senior Developer"
    prof.job_title = "Senior Developer"
    if not prof.skills:
        prof.append("skills", {"skill": "Python", "proficiency": "Expert"})
    prof.save()
    for pct, offset, length in ((70, 0, 27), (60, 14, 27)):
        frappe.get_doc(
            {
                "doctype": "PM Resource Allocation",
                "user": "Administrator",
                "project": project,
                "start_date": add_days(nowdate(), offset),
                "end_date": add_days(nowdate(), offset + length),
                "allocation_percent": pct,
            }
        ).insert()
