"""Read-only client portal helpers. Clients only see non-archived projects they are a member of."""

import frappe
from frappe import _

PROJECT_FIELDS = ["name", "project_name", "status", "health", "percent_complete", "start_date", "end_date"]


def client_projects(user=None):
    user = user or frappe.session.user
    if user == "Guest":
        return []
    names = frappe.get_all(
        "PM Project Member", filters={"user": user, "parenttype": "PM Project"}, pluck="parent"
    )
    if not names:
        return []
    return frappe.get_all(
        "PM Project",
        filters={"name": ["in", names], "is_archived": 0},
        fields=PROJECT_FIELDS,
        order_by="modified desc",
        ignore_permissions=True,
    )


def project_detail(project, user=None):
    user = user or frappe.session.user
    if project not in {p.name for p in client_projects(user)}:
        frappe.throw(_("You are not allowed to view this project"), frappe.PermissionError)
    doc = frappe.db.get_value("PM Project", project, PROJECT_FIELDS, as_dict=True)
    doc["milestones"] = frappe.get_all(
        "PM Milestone",
        {"project": project},
        ["name", "milestone_name", "status", "due_date", "client_approval", "client_feedback"],
        order_by="due_date",
        ignore_permissions=True,
    )
    doc["tasks"] = frappe.get_all(
        "PM Task",
        {"project": project, "status": ["!=", "Cancelled"]},
        ["name", "subject", "status", "due_date", "progress"],
        order_by="due_date",
        ignore_permissions=True,
    )
    for m in doc["milestones"]:
        m["comments"] = client_comments("PM Milestone", m.name)
    for t in doc["tasks"]:
        t["comments"] = client_comments("PM Task", t.name)
    doc["time_summary"] = project_time_summary(project)
    doc["invoices"] = project_invoices(project)
    doc["files"] = shared_files(project)
    return doc


def project_time_summary(project):
    """Billable hours per person from submitted timesheets. No rates or costs are exposed."""
    return frappe.db.sql(
        """select ts.user, sum(tl.hours) as hours, max(date(tl.from_time)) as last_date
        from `tabPM Time Log` tl join `tabPM Timesheet` ts on ts.name = tl.parent
        where ts.docstatus = 1 and tl.project = %s and tl.billable = 1
        group by ts.user order by hours desc""",
        project,
        as_dict=True,
    )


def project_invoices(project):
    """Invoices already issued to the client; drafts and cancelled ones stay internal."""
    return frappe.get_all(
        "PM Invoice",
        {"project": project, "status": ["in", ["Issued", "Paid"]]},
        ["name", "invoice_date", "from_date", "to_date", "total_hours", "total_amount", "status"],
        order_by="invoice_date desc, creation desc",
        ignore_permissions=True,
    )


def shared_files(project):
    """Attachments the team ticked 'Shared with Client'; only these are ever listed or downloadable."""
    return frappe.get_all(
        "File",
        {"attached_to_doctype": "PM Project", "attached_to_name": project, "pm_shared_with_client": 1},
        ["name", "file_name", "file_size", "creation"],
        order_by="creation desc",
        ignore_permissions=True,
    )


@frappe.whitelist()
def download_file(file):
    """Stream a shared project file to a client who is a member of that project."""
    row = frappe.db.get_value(
        "File",
        file,
        ["attached_to_doctype", "attached_to_name", "pm_shared_with_client"],
        as_dict=True,
    )
    if (
        not row
        or row.attached_to_doctype != "PM Project"
        or not row.pm_shared_with_client
        or row.attached_to_name not in {p.name for p in client_projects()}
    ):
        frappe.throw(_("You are not allowed to access this file"), frappe.PermissionError)
    doc = frappe.get_doc("File", file)
    frappe.local.response.filename = doc.file_name
    frappe.local.response.filecontent = doc.get_content()
    frappe.local.response.type = "download"


def client_users(project):
    """Portal users of a project: members holding the PM Client role."""
    members = frappe.get_all(
        "PM Project Member", {"parent": project, "parenttype": "PM Project"}, pluck="user"
    )
    return [u for u in members if "PM Client" in frappe.get_roles(u)]


def notify(user, subject, doctype, name):
    frappe.get_doc(
        {
            "doctype": "Notification Log",
            "type": "Alert",
            "for_user": user,
            "from_user": frappe.session.user,
            "subject": subject,
            "document_type": doctype,
            "document_name": name,
        }
    ).insert(ignore_permissions=True)


def on_milestone_update(doc, method=None):
    """Tell the client a deliverable is waiting for their approval."""
    if doc.client_approval != "Awaiting Client" or not doc.has_value_changed("client_approval"):
        return
    for user in client_users(doc.project):
        notify(
            user,
            _("Deliverable awaiting your approval: {0}").format(doc.milestone_name),
            "PM Milestone",
            doc.name,
        )


def on_file_update(doc, method=None):
    """Tell clients when a file is newly shared with them."""
    if (
        doc.attached_to_doctype != "PM Project"
        or not doc.pm_shared_with_client
        or not doc.has_value_changed("pm_shared_with_client")
    ):
        return
    for user in client_users(doc.attached_to_name):
        notify(
            user, _("New file shared with you: {0}").format(doc.file_name), "PM Project", doc.attached_to_name
        )


@frappe.whitelist()
def my_notifications():
    """Unread portal notifications for the signed-in client (newest first)."""
    if frappe.session.user == "Guest":
        return []
    return frappe.get_all(
        "Notification Log",
        {"for_user": frappe.session.user, "read": 0, "document_type": ["in", ["PM Milestone", "PM Project"]]},
        ["name", "subject", "document_type", "document_name", "creation"],
        order_by="creation desc",
        limit=20,
        ignore_permissions=True,
    )


@frappe.whitelist()
def mark_notifications_read():
    for name in frappe.get_all(
        "Notification Log",
        {"for_user": frappe.session.user, "read": 0, "document_type": ["in", ["PM Milestone", "PM Project"]]},
        pluck="name",
        ignore_permissions=True,
    ):
        frappe.db.set_value("Notification Log", name, "read", 1)


CLIENT_COMMENT = "Client Portal"


def client_comments(doctype, name):
    """Comments posted through the portal; internal desk comments are never exposed."""
    return frappe.get_all(
        "Comment",
        {
            "reference_doctype": doctype,
            "reference_name": name,
            "comment_type": "Comment",
            "subject": CLIENT_COMMENT,
        },
        ["comment_by", "content", "creation"],
        order_by="creation",
        ignore_permissions=True,
    )


def _project_of(doctype, name):
    project = frappe.db.get_value(doctype, name, "project")
    if not project or project not in {p.name for p in client_projects()}:
        frappe.throw(_("You are not allowed to access this item"), frappe.PermissionError)
    return project


@frappe.whitelist()
def add_comment(doctype, name, content):
    """Client comment on a milestone or task of one of their projects."""
    if doctype not in ("PM Milestone", "PM Task"):
        frappe.throw(_("Comments are only allowed on milestones and tasks"))
    _project_of(doctype, name)
    content = (content or "").strip()
    if not content:
        frappe.throw(_("Comment cannot be empty"))
    comment = frappe.get_doc(
        {
            "doctype": "Comment",
            "comment_type": "Comment",
            "subject": CLIENT_COMMENT,
            "reference_doctype": doctype,
            "reference_name": name,
            "comment_email": frappe.session.user,
            "comment_by": frappe.utils.get_fullname(frappe.session.user),
            "content": frappe.utils.escape_html(content[:2000]),
        }
    )
    comment.insert(ignore_permissions=True)
    return comment.name


@frappe.whitelist()
def respond_to_deliverable(milestone, decision, feedback=None):
    """Client approves a deliverable or requests changes (feedback required for changes)."""
    if decision not in ("Approved", "Changes Requested"):
        frappe.throw(_("Invalid decision"))
    _project_of("PM Milestone", milestone)
    if frappe.db.get_value("PM Milestone", milestone, "client_approval") != "Awaiting Client":
        frappe.throw(_("This deliverable is not awaiting your approval"))
    feedback = (feedback or "").strip()
    if decision == "Changes Requested" and not feedback:
        frappe.throw(_("Please tell us what needs to change"))
    frappe.db.set_value(
        "PM Milestone",
        milestone,
        {
            "client_approval": decision,
            "client_feedback": frappe.utils.escape_html(feedback[:1000]),
            "client_responded_by": frappe.session.user,
            "client_responded_on": frappe.utils.now_datetime(),
        },
    )
    return decision


@frappe.whitelist()
def my_projects():
    return client_projects()


@frappe.whitelist()
def get_project(project):
    return project_detail(project)


@frappe.whitelist()
def submit_request(project, title, description=None, priority="Medium"):
    """Client request: creates a PM Issue on a project the client belongs to."""
    if project not in {p.name for p in client_projects()}:
        frappe.throw(_("You are not allowed to submit requests to this project"), frappe.PermissionError)
    if not (title or "").strip():
        frappe.throw(_("Title is required"))
    issue = frappe.get_doc(
        {
            "doctype": "PM Issue",
            "title": title.strip()[:140],
            "project": project,
            "priority": priority,
            "description": frappe.utils.escape_html(description or ""),
        }
    )
    issue.insert(ignore_permissions=True)
    return issue.name
