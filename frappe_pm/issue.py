"""Issue quick-create and detail on native Task, Comment and Timesheet."""

import frappe
from frappe import _
from frappe.utils import flt, get_datetime, now_datetime

DETAIL_FIELDS = [
    "name",
    "subject",
    "description",
    "status",
    "priority",
    "project",
    "parent_task",
    "pm_issue_type",
    "pm_story_points",
    "pm_sprint",
    "pm_epic",
    "_assign",
    "actual_time",
]


def _check(task, perm="read"):
    if not frappe.has_permission("Task", perm, task):
        frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist()
def create_issue(project, subject, issue_type="Task", assignee=None, sprint=None, story_points=None):
    """Two-click create: only project and summary are required."""
    if not subject or not subject.strip():
        frappe.throw(_("Summary is required"))
    doc = frappe.get_doc(
        {
            "doctype": "Task",
            "project": project,
            "subject": subject.strip(),
            "pm_issue_type": issue_type or "Task",
            "pm_sprint": sprint or None,
            "pm_story_points": flt(story_points),
        }
    )
    doc.insert()
    if assignee:
        from frappe.desk.form.assign_to import add

        add({"doctype": "Task", "name": doc.name, "assign_to": [assignee]})
    return doc.name


@frappe.whitelist()
def get_issue(task):
    _check(task)
    t = frappe.db.get_value("Task", task, DETAIL_FIELDS, as_dict=True)
    t["assignees"] = frappe.parse_json(t.pop("_assign") or "[]")
    t["subtasks"] = frappe.get_all(
        "Task", filters={"parent_task": task}, fields=["name", "subject", "status"], order_by="creation"
    )
    t["comments"] = frappe.get_all(
        "Comment",
        filters={"reference_doctype": "Task", "reference_name": task, "comment_type": "Comment"},
        fields=["name", "content", "comment_email", "creation"],
        order_by="creation asc",
    )
    t["work"] = frappe.db.sql(
        """select tl.hours, tl.from_time, tl.description, ts.owner
        from `tabTimesheet Detail` tl join `tabTimesheet` ts on ts.name = tl.parent
        where tl.task = %s and ts.docstatus < 2 order by tl.from_time desc""",
        task,
        as_dict=True,
    )
    return t


@frappe.whitelist()
def update_issue(task, field, value):
    _check(task, "write")
    if field not in (
        "subject",
        "description",
        "status",
        "priority",
        "pm_issue_type",
        "pm_story_points",
        "pm_sprint",
        "pm_epic",
    ):
        frappe.throw(_("Field {0} cannot be edited here").format(field))
    doc = frappe.get_doc("Task", task)
    doc.set(field, value or None)
    doc.save()
    return True


@frappe.whitelist()
def add_comment(task, content):
    _check(task)
    if not (content or "").strip():
        frappe.throw(_("Comment is empty"))
    return frappe.get_doc("Task", task).add_comment("Comment", content.strip()).name


@frappe.whitelist()
def add_subtask(task, subject):
    _check(task, "write")
    parent = frappe.db.get_value("Task", task, ["project", "pm_sprint"], as_dict=True)
    frappe.db.set_value("Task", task, "is_group", 1)
    doc = frappe.get_doc(
        {
            "doctype": "Task",
            "subject": subject,
            "parent_task": task,
            "project": parent.project,
            "pm_sprint": parent.pm_sprint,
            "pm_issue_type": "Task",
        }
    )
    doc.insert()
    return doc.name


@frappe.whitelist()
def log_work(task, hours, description=None):
    """Log time on a native Timesheet for the current user."""
    _check(task, "write")
    hours = flt(hours)
    if hours <= 0:
        frappe.throw(_("Hours must be more than zero"))
    project = frappe.db.get_value("Task", task, "project")
    ts = frappe.get_doc(
        {
            "doctype": "Timesheet",
            "time_logs": [
                {
                    "task": task,
                    "project": project,
                    "hours": hours,
                    "from_time": get_datetime(now_datetime()),
                    "description": description,
                }
            ],
        }
    )
    ts.insert(ignore_permissions=False)
    return ts.name
