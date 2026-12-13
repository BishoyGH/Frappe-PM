import frappe

ROLES = ["PM Admin", "Project Manager", "Team Member", "PM Viewer", "PM Client"]


def after_install():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc(
                {"doctype": "Role", "role_name": role, "desk_access": 1 if role != "PM Client" else 0}
            ).insert(ignore_permissions=True)
    if not frappe.db.exists("PM Activity Type", "Development"):
        for name, billable in (
            ("Development", 1),
            ("Design", 1),
            ("Meeting", 0),
            ("Review", 1),
            ("Admin", 0),
        ):
            frappe.get_doc(
                {"doctype": "PM Activity Type", "activity_type": name, "billable": billable}
            ).insert(ignore_permissions=True)
    if not frappe.db.exists("PM Project Type", "Internal"):
        for name in ("Internal", "Client", "R&D", "Support"):
            frappe.get_doc({"doctype": "PM Project Type", "project_type": name}).insert(
                ignore_permissions=True
            )
    create_client_file_field()
    from frappe_pm.native import create_native_fields

    create_native_fields()
    create_default_boards()
    create_task_workflow()
    create_timesheet_workflow()
    create_budget_workflow()
    create_change_request_workflow()
    create_default_templates()
    create_project_health_dashboard()
    create_assignment_rule_preset()
    frappe.db.commit()


def create_client_file_field():
    """Checkbox on File: attachments of a project ticked here are listed on the client portal."""
    from frappe.custom.doctype.custom_field.custom_field import create_custom_field

    if frappe.db.exists("Custom Field", {"dt": "File", "fieldname": "pm_shared_with_client"}):
        return
    create_custom_field(
        "File",
        {
            "fieldname": "pm_shared_with_client",
            "label": "Shared with Client",
            "fieldtype": "Check",
            "insert_after": "is_private",
            "description": "Show this attachment to clients on the project portal (PM Project attachments only)",
        },
    )


STATUS_COLUMNS = (
    ("Backlog", "Gray"),
    ("Open", "Orange"),
    ("In Progress", "Blue"),
    ("In Review", "Purple"),
    ("Blocked", "Red"),
    ("Completed", "Green"),
)


def create_default_boards():
    """Kanban board for PM Task with one column per status (features 77-78)."""
    if frappe.db.exists("Kanban Board", "PM Task Board"):
        return
    frappe.get_doc(
        {
            "doctype": "Kanban Board",
            "kanban_board_name": "PM Task Board",
            "reference_doctype": "PM Task",
            "field_name": "status",
            "private": 0,
            "show_labels": 0,
            "columns": [
                {"column_name": name, "status": "Active", "indicator": color}
                for name, color in STATUS_COLUMNS
            ],
        }
    ).insert(ignore_permissions=True)


# Task status workflow (feature 225). The workflow state field is the existing ``status`` field,
# so Kanban, reports and automation keep working. Team Members move work forward up to review,
# Project Managers approve, complete, cancel and reopen.
TASK_WORKFLOW = "PM Task Status"
TASK_STATES = (
    ("Backlog", "Inverse", "Team Member"),
    ("Open", "Warning", "Team Member"),
    ("In Progress", "Primary", "Team Member"),
    ("In Review", "Info", "Team Member"),
    ("Blocked", "Danger", "Team Member"),
    ("Completed", "Success", "Project Manager"),
    ("Cancelled", "Inverse", "Project Manager"),
)
TM, PM = "Team Member", "Project Manager"
TASK_TRANSITIONS = (
    ("Backlog", "Plan", "Open", TM),
    ("Backlog", "Start Work", "In Progress", TM),
    ("Open", "Start Work", "In Progress", TM),
    ("Open", "Block", "Blocked", TM),
    ("In Progress", "Submit for Review", "In Review", TM),
    ("In Progress", "Block", "Blocked", TM),
    ("In Progress", "Pause", "Open", TM),
    ("Blocked", "Unblock", "In Progress", TM),
    ("In Review", "Approve", "Completed", PM),
    ("In Review", "Request Changes", "In Progress", PM),
    ("Open", "Complete", "Completed", PM),
    ("In Progress", "Complete", "Completed", PM),
    ("Completed", "Reopen", "In Progress", PM),
    ("Cancelled", "Reopen", "Open", PM),
    ("Backlog", "Cancel", "Cancelled", PM),
    ("Open", "Cancel", "Cancelled", PM),
    ("In Progress", "Cancel", "Cancelled", PM),
    ("Blocked", "Cancel", "Cancelled", PM),
)


def create_task_workflow():
    """Idempotently create the PM Task status workflow."""
    if frappe.db.exists("Workflow", TASK_WORKFLOW):
        return
    for state, style, _role in TASK_STATES:
        if not frappe.db.exists("Workflow State", state):
            frappe.get_doc(
                {"doctype": "Workflow State", "workflow_state_name": state, "style": style}
            ).insert(ignore_permissions=True)
    for action in {t[1] for t in TASK_TRANSITIONS}:
        if not frappe.db.exists("Workflow Action Master", action):
            frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
                ignore_permissions=True
            )
    frappe.get_doc(
        {
            "doctype": "Workflow",
            "workflow_name": TASK_WORKFLOW,
            "document_type": "PM Task",
            "workflow_state_field": "status",
            "is_active": 1,
            "send_email_alert": 0,
            "states": [
                {"state": s, "doc_status": "0", "allow_edit": "Team Member"} for s, _style, _r in TASK_STATES
            ],
            "transitions": [
                {"state": a, "action": act, "next_state": b, "allowed": role, "allow_self_approval": 1}
                for a, act, b, role in TASK_TRANSITIONS
            ],
        }
    ).insert(ignore_permissions=True)


# Timesheet approval workflow (features 122/226). Team Members submit for approval, Project Managers
# approve (which submits the document), reject, or cancel an approved timesheet.
TIMESHEET_WORKFLOW = "PM Timesheet Approval"
# (state, docstatus, style, role allowed to edit)
TIMESHEET_STATES = (
    ("Draft", "0", "Inverse", TM),
    ("Pending Approval", "0", "Warning", PM),
    ("Approved", "1", "Success", PM),
    ("Rejected", "0", "Danger", TM),
    ("Cancelled", "2", "Inverse", PM),
)
TIMESHEET_TRANSITIONS = (
    ("Draft", "Submit for Approval", "Pending Approval", TM),
    ("Pending Approval", "Withdraw", "Draft", TM),
    ("Pending Approval", "Approve", "Approved", PM),
    ("Pending Approval", "Reject", "Rejected", PM),
    ("Rejected", "Revise", "Draft", TM),
    ("Approved", "Cancel", "Cancelled", PM),
)


# Approvers may not approve or reject a timesheet they own.
SELF_APPROVAL_BLOCKED = ("Approve", "Reject")


def block_timesheet_self_approval():
    """Idempotently forbid self-approval on an already installed timesheet workflow."""
    if not frappe.db.exists("Workflow", TIMESHEET_WORKFLOW):
        return
    frappe.db.sql(
        """update `tabWorkflow Transition` set allow_self_approval = 0
        where parent = %s and action in %s""",
        (TIMESHEET_WORKFLOW, SELF_APPROVAL_BLOCKED),
    )
    frappe.clear_cache(doctype="PM Timesheet")


def _ensure_workflow_masters(states, actions):
    for state, style in states:
        if not frappe.db.exists("Workflow State", state):
            frappe.get_doc(
                {"doctype": "Workflow State", "workflow_state_name": state, "style": style}
            ).insert(ignore_permissions=True)
    for action in actions:
        if not frappe.db.exists("Workflow Action Master", action):
            frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
                ignore_permissions=True
            )


def create_timesheet_workflow():
    """Idempotently create the PM Timesheet approval workflow and backfill existing timesheets."""
    if not frappe.db.exists("Workflow", TIMESHEET_WORKFLOW):
        _ensure_workflow_masters(
            [(s, st) for s, _d, st, _r in TIMESHEET_STATES], {t[1] for t in TIMESHEET_TRANSITIONS}
        )
        frappe.get_doc(
            {
                "doctype": "Workflow",
                "workflow_name": TIMESHEET_WORKFLOW,
                "document_type": "PM Timesheet",
                "workflow_state_field": "workflow_state",
                "is_active": 1,
                "send_email_alert": 0,
                "states": [
                    {"state": s, "doc_status": d, "allow_edit": role} for s, d, _st, role in TIMESHEET_STATES
                ],
                "transitions": [
                    {
                        "state": a,
                        "action": act,
                        "next_state": b,
                        "allowed": role,
                        "allow_self_approval": 0 if act in SELF_APPROVAL_BLOCKED else 1,
                    }
                    for a, act, b, role in TIMESHEET_TRANSITIONS
                ],
            }
        ).insert(ignore_permissions=True)
    for docstatus, state in ((0, "Draft"), (1, "Approved"), (2, "Cancelled")):
        frappe.db.sql(
            "update `tabPM Timesheet` set workflow_state=%s where docstatus=%s and ifnull(workflow_state,'')=''",
            (state, docstatus),
        )


# Budget approval workflow (feature 164). Budgets stay editable documents; the workflow drives ``status``.
BUDGET_WORKFLOW = "PM Budget Approval"
BUDGET_STATES = (
    ("Draft", "Inverse", TM),
    ("Pending Approval", "Warning", PM),
    ("Approved", "Success", PM),
    ("Rejected", "Danger", TM),
)
BUDGET_TRANSITIONS = (
    ("Draft", "Submit for Approval", "Pending Approval", TM),
    ("Pending Approval", "Withdraw", "Draft", TM),
    ("Pending Approval", "Approve", "Approved", PM),
    ("Pending Approval", "Reject", "Rejected", PM),
    ("Rejected", "Revise", "Draft", TM),
    ("Approved", "Reopen", "Draft", PM),
)


def create_budget_workflow():
    """Idempotently create the PM Project Budget approval workflow (no self-approval)."""
    if frappe.db.exists("Workflow", BUDGET_WORKFLOW):
        return
    _ensure_workflow_masters([(s, st) for s, st, _r in BUDGET_STATES], {t[1] for t in BUDGET_TRANSITIONS})
    frappe.get_doc(
        {
            "doctype": "Workflow",
            "workflow_name": BUDGET_WORKFLOW,
            "document_type": "PM Project Budget",
            "workflow_state_field": "status",
            "is_active": 1,
            "send_email_alert": 0,
            "states": [{"state": s, "doc_status": "0", "allow_edit": role} for s, _st, role in BUDGET_STATES],
            "transitions": [
                {
                    "state": a,
                    "action": act,
                    "next_state": b,
                    "allowed": role,
                    "allow_self_approval": 0 if act in SELF_APPROVAL_BLOCKED else 1,
                }
                for a, act, b, role in BUDGET_TRANSITIONS
            ],
        }
    ).insert(ignore_permissions=True)


# Change request approval workflow (feature 226). The workflow drives the existing ``status`` field;
# once approved, a Project Manager marks the request Implemented.
CR_WORKFLOW = "PM Change Request Approval"
CR_STATES = (
    ("Draft", "Inverse", TM),
    ("Pending Approval", "Warning", PM),
    ("Approved", "Success", PM),
    ("Rejected", "Danger", TM),
    ("Implemented", "Primary", PM),
)
CR_TRANSITIONS = (
    ("Draft", "Submit for Approval", "Pending Approval", TM),
    ("Pending Approval", "Withdraw", "Draft", TM),
    ("Pending Approval", "Approve", "Approved", PM),
    ("Pending Approval", "Reject", "Rejected", PM),
    ("Rejected", "Revise", "Draft", TM),
    ("Approved", "Mark Implemented", "Implemented", PM),
    ("Approved", "Reopen", "Draft", PM),
)


def create_change_request_workflow():
    """Idempotently create the PM Change Request approval workflow (no self-approval)."""
    if frappe.db.exists("Workflow", CR_WORKFLOW):
        return
    _ensure_workflow_masters([(s, st) for s, st, _r in CR_STATES], {t[1] for t in CR_TRANSITIONS})
    frappe.get_doc(
        {
            "doctype": "Workflow",
            "workflow_name": CR_WORKFLOW,
            "document_type": "PM Change Request",
            "workflow_state_field": "status",
            "is_active": 1,
            "send_email_alert": 0,
            "states": [{"state": s, "doc_status": "0", "allow_edit": role} for s, _st, role in CR_STATES],
            "transitions": [
                {
                    "state": a,
                    "action": act,
                    "next_state": b,
                    "allowed": role,
                    "allow_self_approval": 0 if act in SELF_APPROVAL_BLOCKED else 1,
                }
                for a, act, b, role in CR_TRANSITIONS
            ],
        }
    ).insert(ignore_permissions=True)


# Default project templates (feature 314): (name, project type, description, tasks).
# Task rows: (subject, type, priority, offset_days, duration_days, estimated_hours)
DEFAULT_TEMPLATES = (
    (
        "Software Delivery",
        "Internal",
        "Discovery to release for a software feature or product.",
        (
            ("Requirements and scoping", "Story", "High", 0, 3, 16),
            ("Design and architecture", "Task", "High", 3, 4, 24),
            ("Implementation", "Epic", "Medium", 7, 10, 80),
            ("Testing and QA", "Task", "Medium", 17, 4, 24),
            ("Release", "Milestone", "High", 21, 1, 4),
        ),
    ),
    (
        "Client Onboarding",
        "Client",
        "Kick off a new client engagement.",
        (
            ("Kick-off meeting", "Task", "High", 0, 1, 2),
            ("Collect access and requirements", "Task", "Medium", 1, 3, 8),
            ("Project plan sign-off", "Milestone", "High", 4, 1, 2),
            ("First status report", "Task", "Low", 9, 1, 2),
        ),
    ),
    (
        "Marketing Campaign",
        "Internal",
        "Plan, produce and launch a campaign.",
        (
            ("Campaign brief", "Task", "High", 0, 2, 8),
            ("Content creation", "Task", "Medium", 2, 7, 40),
            ("Review and approval", "Task", "Medium", 9, 2, 6),
            ("Launch", "Milestone", "High", 11, 1, 2),
            ("Results review", "Chore", "Low", 18, 1, 4),
        ),
    ),
)


def create_default_templates():
    """Idempotently create the starter PM Project Templates (the setup wizard step).

    Existing templates are never touched, so a site can edit or delete the defaults safely.
    Returns the names of the templates created.
    """
    created = []
    for name, ptype, description, tasks in DEFAULT_TEMPLATES:
        if frappe.db.exists("PM Project Template", name):
            continue
        if ptype and not frappe.db.exists("PM Project Type", ptype):
            ptype = None
        frappe.get_doc(
            {
                "doctype": "PM Project Template",
                "template_name": name,
                "project_type": ptype,
                "description": description,
                "tasks": [
                    {
                        "subject": s,
                        "task_type": t,
                        "priority": p,
                        "offset_days": o,
                        "duration_days": d,
                        "estimated_hours": h,
                    }
                    for s, t, p, o, d, h in tasks
                ],
            }
        ).insert(ignore_permissions=True)
        created.append(name)
    return created


HEALTH_DASHBOARD = "PM Project Health"


def create_project_health_dashboard():
    """Idempotently create the project health / portfolio dashboard (features 263-264)."""
    if frappe.db.exists("Dashboard", HEALTH_DASHBOARD):
        return
    doc = frappe.get_doc(
        {
            "doctype": "Dashboard",
            "dashboard_name": HEALTH_DASHBOARD,
            "cards": [
                {"card": c}
                for c in (
                    "PM Active Projects",
                    "PM Red Projects",
                    "PM Amber Projects",
                    "PM Overdue Tasks Count",
                    "PM Blocked Tasks",
                )
            ],
            "charts": [
                {"chart": c, "width": "Half"}
                for c in (
                    "PM Projects By Health",
                    "PM Tasks By Status",
                    "PM Tasks By Priority",
                    "PM Issues By Priority",
                )
            ],
        }
    )
    # charts and cards are synced after after_install runs, so links cannot be validated yet
    doc.flags.ignore_links = True
    doc.insert(ignore_permissions=True)


ASSIGNMENT_RULE = "PM Task Round Robin"


def create_assignment_rule_preset():
    """Idempotently create a disabled round-robin Assignment Rule for new PM Tasks (feature 229).

    It ships disabled and with no users: an admin adds the team and enables it.
    """
    if frappe.db.exists("Assignment Rule", ASSIGNMENT_RULE):
        return
    frappe.get_doc(
        {
            "doctype": "Assignment Rule",
            "name": ASSIGNMENT_RULE,
            "document_type": "PM Task",
            "rule": "Round Robin",
            "assign_condition": "status == 'Open'",
            "unassign_condition": "status == 'Completed'",
            "description": "Assign new Open tasks to the team in turn. Add users, then enable.",
            "priority": 0,
            "disabled": 1,
        }
    ).insert(ignore_permissions=True, ignore_mandatory=True)
