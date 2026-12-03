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


def wants(user, field):
    """True unless the user opted out of ``field`` (default is opted in)."""
    value = frappe.db.get_value(PREF, {"user": user}, field)
    return value is None or bool(value)


def deliver(user, subject, task, actor=None):
    """Create the in-app notification and, unless the user opted out, queue the matching email.

    The email goes through ``frappe.sendmail`` (Email Queue). Frappe's own Notification Log email is
    switched off for the user first so the same alert is never emailed twice.
    """
    if frappe.db.get_value("Notification Settings", user, "enable_email_notifications") != 0:
        if not frappe.db.exists("Notification Settings", user):
            frappe.get_doc({"doctype": "Notification Settings", "user": user}).insert(ignore_permissions=True)
        frappe.db.set_value("Notification Settings", user, "enable_email_notifications", 0)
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
    if wants(user, EMAIL):
        try:
            frappe.sendmail(
                recipients=[user],
                subject=subject,
                message=f"<p>{frappe.utils.escape_html(subject)}</p><p>{link}</p>",
                reference_doctype="PM Task",
                reference_name=task.name,
            )
        except frappe.OutgoingEmailError:
            # no outgoing Email Account configured yet; the in-app notification still exists
            frappe.log_error(title="PM notification email not sent")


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
