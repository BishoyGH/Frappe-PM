"""Task watchers and per-user notification preferences.

Watchers are stored in Frappe's native ``Document Follow`` doctype. Watching a PM Project
covers every task in it. Watchers get an in-app notification when a task changes status or
is commented on, unless they opted out in their PM Notification Preference.
"""

import frappe
from frappe import _
from frappe.utils import get_link_to_form

PREF = "PM Notification Preference"
EMAIL = "email_notifications"
ALERTS = "notify_due_alerts"
WATCHED = "notify_watched_changes"
ASSIGNED = "notify_assignments"


def wants(user, field):
    """True unless the user opted out of ``field`` (default is opted in)."""
    value = frappe.db.get_value(PREF, {"user": user}, field)
    return value is None or bool(value)


def silence_native_email(user):
    """Switch off Frappe's own Notification Log email for ``user`` so an alert is never emailed twice."""
    if frappe.db.get_value("Notification Settings", user, "enable_email_notifications") != 0:
        if not frappe.db.exists("Notification Settings", user):
            frappe.get_doc({"doctype": "Notification Settings", "user": user}).insert(ignore_permissions=True)
        frappe.db.set_value("Notification Settings", user, "enable_email_notifications", 0)


def send_email(user, subject, task_name, link):
    """Queue the matching email through ``frappe.sendmail`` unless the user opted out of email."""
    if not wants(user, EMAIL):
        return
    try:
        frappe.sendmail(
            recipients=[user],
            subject=subject,
            message=f"<p>{frappe.utils.escape_html(subject)}</p><p>{link}</p>",
            reference_doctype="PM Task",
            reference_name=task_name,
        )
    except frappe.OutgoingEmailError:
        # no outgoing Email Account configured yet; the in-app notification still exists
        frappe.log_error(title="PM notification email not sent")


def deliver(user, subject, task, actor=None):
    """Create the in-app notification and queue the matching email (see ``send_email``)."""
    silence_native_email(user)
    link = get_link_to_form("PM Task", task.name, task.subject)
    frappe.get_doc(
        {
            "doctype": "Notification Log",
            "type": "Alert",
            "for_user": user,
            "from_user": actor,
            "subject": subject,
            "document_type": "PM Task",
            "document_name": task.name,
            "email_content": link,
        }
    ).insert(ignore_permissions=True)
    send_email(user, subject, task.name, link)


def on_assignment(doc, method=None):
    """ToDo created for a PM Task = assigned; a ToDo cancelled by someone else = removed (reassigned)."""
    if doc.reference_type != "PM Task" or not doc.allocated_to:
        return
    user, actor = doc.allocated_to, frappe.session.user
    if user == actor or not wants(user, ASSIGNED):
        return
    if method == "after_insert" and doc.status == "Open":
        verb = _("You were assigned {0}")
    elif method == "on_update" and doc.status == "Cancelled" and doc.has_value_changed("status"):
        verb = _("You were unassigned from {0}")
    else:
        return
    task = frappe.db.get_value("PM Task", doc.reference_name, ["name", "subject", "project"], as_dict=True)
    if task:
        deliver(user, verb.format(task.subject), task, actor)


def mention_prepare(doc, method=None):
    """Runs before Frappe saves a mention: keep its built-in email off, ours follows the user's preference."""
    if doc.type == "Mention" and doc.document_type == "PM Task":
        silence_native_email(doc.for_user)


def mention_email(doc, method=None):
    """Frappe already created the in-app @mention notification; add the preference-aware email."""
    if doc.type != "Mention" or doc.document_type != "PM Task":
        return
    subject = frappe.utils.strip_html(doc.subject or "") or _("You were mentioned")
    link = get_link_to_form("PM Task", doc.document_name)
    send_email(doc.for_user, subject, doc.document_name, link)


def watchers(doctype, name):
    return frappe.get_all(
        "Document Follow", filters={"ref_doctype": doctype, "ref_docname": name}, pluck="user"
    )


def task_watchers(task_name, project=None):
    users = set(watchers("PM Task", task_name))
    project = project or frappe.db.get_value("PM Task", task_name, "project")
    if project:
        users |= set(watchers("PM Project", project))
    return users


def is_watching(doctype, name, user=None):
    return bool(
        frappe.db.exists(
            "Document Follow",
            {"ref_doctype": doctype, "ref_docname": name, "user": user or frappe.session.user},
        )
    )


def _check(doctype, name):
    if doctype not in ("PM Task", "PM Project"):
        frappe.throw(_("Only tasks and projects can be watched"))
    frappe.get_doc(doctype, name).check_permission("read")


@frappe.whitelist()
def watch(doctype, name):
    _check(doctype, name)
    if not is_watching(doctype, name):
        frappe.get_doc(
            {
                "doctype": "Document Follow",
                "ref_doctype": doctype,
                "ref_docname": name,
                "user": frappe.session.user,
            }
        ).insert(ignore_permissions=True)
    return True


@frappe.whitelist()
def unwatch(doctype, name):
    _check(doctype, name)
    frappe.db.delete(
        "Document Follow", {"ref_doctype": doctype, "ref_docname": name, "user": frappe.session.user}
    )
    return False


@frappe.whitelist()
def watching(doctype, name):
    return is_watching(doctype, name)


@frappe.whitelist()
def my_preferences():
    """Name of the current user's preference record, created with defaults on first use."""
    user = frappe.session.user
    if not frappe.db.exists(PREF, user):
        frappe.get_doc({"doctype": PREF, "user": user}).insert(ignore_permissions=True)
    return user


def notify_watchers(task, subject, actor=None):
    """Send an in-app notification to everyone watching ``task`` except the person who made the change."""
    actor = actor or frappe.session.user
    sent = []
    for user in task_watchers(task.name, task.project):
        if user == actor or not wants(user, WATCHED):
            continue
        deliver(user, subject, task, actor)
        sent.append(user)
    return sent


def on_task_update(doc, method=None):
    if doc.is_new() or not doc.has_value_changed("status"):
        return
    before = doc.get_doc_before_save()
    old = before.status if before else None
    notify_watchers(doc, _("{0}: status changed from {1} to {2}").format(doc.subject, old, doc.status))


def on_comment(doc, method=None):
    if doc.comment_type != "Comment" or doc.reference_doctype != "PM Task" or not doc.reference_name:
        return
    task = frappe.db.get_value("PM Task", doc.reference_name, ["name", "subject", "project"], as_dict=True)
    if task:
        notify_watchers(task, _("New comment on {0}").format(task.subject), actor=doc.owner)
