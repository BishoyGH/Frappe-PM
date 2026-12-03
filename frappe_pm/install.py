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
