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
    create_default_boards()
    create_task_workflow()
    create_timesheet_workflow()
    create_budget_workflow()
    create_project_health_dashboard()
    create_assignment_rule_preset()
    frappe.db.commit()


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
