import frappe
from frappe import _
from frappe.utils import add_days, add_months, getdate, nowdate
from frappe.utils.nestedset import NestedSet

from frappe_pm.graph import has_cycle
from frappe_pm.utils import today as user_today

CLOSED = ("Completed", "Cancelled")


class PMTask(NestedSet):
    nsm_parent_field = "parent_pm_task"

    def validate_workflow(self):
        # new tasks may start in any status (imports, templates, automation); the workflow
        # governs changes to existing tasks
        if self.is_new():
            return
        super().validate_workflow()

    def validate(self):
        self.validate_dates()
        self.validate_parent()
        self.validate_dependencies()
        self.validate_links()
        self.validate_reopen()
        self.validate_wip_limit()
        self.sync_status_progress()
        self.is_overdue = int(
            bool(self.due_date) and self.status not in CLOSED and getdate(self.due_date) < user_today()
        )

    def validate_dates(self):
        if self.start_date and self.due_date and getdate(self.due_date) < getdate(self.start_date):
            frappe.throw(_("Due Date cannot be before Start Date"))

    def validate_parent(self):
        if self.parent_pm_task:
            if self.parent_pm_task == self.name:
                frappe.throw(_("A task cannot be its own parent"))
            parent_project = frappe.db.get_value("PM Task", self.parent_pm_task, "project")
            if parent_project != self.project:
                frappe.throw(_("Parent task must belong to the same project"))

    def validate_dependencies(self):
        for dep in self.depends_on:
            if dep.depends_on_task == self.name:
                frappe.throw(_("A task cannot depend on itself"))
        if not self.name or self.is_new() or not self.depends_on:
            return
        edges = {self.name: [d.depends_on_task for d in self.depends_on]}
        for row in frappe.get_all(
            "PM Task Dependency", fields=["parent", "depends_on_task"], filters={"parenttype": "PM Task"}
        ):
            if row.parent != self.name:
                edges.setdefault(row.parent, []).append(row.depends_on_task)
        if has_cycle(edges, self.name):
            frappe.throw(_("Circular dependency detected"))

    def validate_links(self):
        seen = set()
        for row in self.task_links:
            if row.linked_task == self.name:
                frappe.throw(_("A task cannot be linked to itself"))
            key = (row.link_type, row.linked_task)
            if key in seen:
                frappe.throw(_("Row {0}: duplicate link to {1}").format(row.idx, row.linked_task))
            seen.add(key)

    def validate_reopen(self):
        """Moving a closed task back to an active status needs a reason (feature 63)."""
        self.flags.reopened = False
        if self.is_new() or not self.has_value_changed("status"):
            return
        before = self.get_doc_before_save()
        if before and before.status in CLOSED and self.status not in CLOSED:
            if not (self.reopen_reason or "").strip():
                frappe.throw(_("Please enter a Reopen Reason to reopen a {0} task").format(before.status))
            self.flags.reopened = True

    def validate_wip_limit(self):
        """Block moving a task into a status whose project WIP limit is already full (feature 80)."""
        if not self.project or not self.status or self.status in CLOSED:
            return
        if not self.is_new() and not (self.has_value_changed("status") or self.has_value_changed("project")):
            return
        limit = frappe.db.get_value(
            "PM WIP Limit",
            {"parent": self.project, "parenttype": "PM Project", "status": self.status},
            "wip_limit",
        )
        if not limit:
            return
        count = frappe.db.count(
            "PM Task", {"project": self.project, "status": self.status, "name": ["!=", self.name or ""]}
        )
        if count >= limit:
            frappe.throw(
                _("WIP limit reached: {0} allows at most {1} tasks in {2}").format(
                    self.project, limit, self.status
                ),
                title=_("WIP Limit"),
            )

    def sync_status_progress(self):
        if self.status == "Completed":
            self.progress = 100
            self.completed_on = self.completed_on or nowdate()
        else:
            self.completed_on = None
            if self.status == "Open" and not self.progress and self.checklist:
                done = sum(1 for c in self.checklist if c.done)
                self.progress = done / len(self.checklist) * 100

    def before_save(self):
        if self.status == "Completed" and self.is_group:
            open_children = frappe.db.count(
                "PM Task", {"parent_pm_task": self.name, "status": ["not in", list(CLOSED)]}
            )
            if open_children:
                frappe.throw(_("Complete all subtasks first"))

    def on_update(self):
        super().on_update()
        self.rollup_parent()
        self.refresh_project()
        self.auto_close_parent()
        if self.flags.reopened:
            self.add_comment("Comment", _("Reopened: {0}").format(self.reopen_reason))
        if self.has_value_changed("status") and self.status == "Completed" and self.is_recurring:
            self.spawn_next_occurrence()

    def on_trash(self):
        super().on_trash()
        self.refresh_project()

    def rollup_parent(self):
        if not self.parent_pm_task:
            return
        sibs = frappe.get_all(
            "PM Task",
            filters={"parent_pm_task": self.parent_pm_task, "status": ["!=", "Cancelled"]},
            fields=["status", "progress"],
        )
        if not sibs:
            return
        progress = sum(s.progress or 0 for s in sibs) / len(sibs)
        frappe.db.set_value("PM Task", self.parent_pm_task, "progress", progress, update_modified=False)

    def auto_close_parent(self):
        """Complete a parent once all its subtasks are closed (feature 54)."""
        if not self.parent_pm_task or self.status not in CLOSED:
            return
        if not frappe.db.get_single_value("PM Settings", "auto_close_parent_tasks"):
            return
        siblings = frappe.get_all("PM Task", filters={"parent_pm_task": self.parent_pm_task}, pluck="status")
        if siblings and all(s in CLOSED for s in siblings) and any(s == "Completed" for s in siblings):
            parent = frappe.get_doc("PM Task", self.parent_pm_task)
            if parent.status not in CLOSED:
                parent.status = "Completed"
                parent.save(ignore_permissions=True)

    def refresh_project(self):
        if self.project and frappe.db.exists("PM Project", self.project):
            proj = frappe.get_doc("PM Project", self.project)
            proj.update_rollups()
            proj.db_set(
                {
                    "total_tasks": proj.total_tasks,
                    "completed_tasks": proj.completed_tasks,
                    "percent_complete": proj.percent_complete,
                    "estimated_hours": proj.estimated_hours,
                    "actual_hours": proj.actual_hours,
                    "health": proj.health,
                },
                update_modified=False,
            )

    def spawn_next_occurrence(self):
        if not self.recurrence:
            return
        step = {
            "Daily": lambda d: add_days(d, 1),
            "Weekly": lambda d: add_days(d, 7),
            "Monthly": lambda d: add_months(d, 1),
        }[self.recurrence]
        nxt = step(self.due_date or nowdate())
        if self.recurrence_end and getdate(nxt) > getdate(self.recurrence_end):
            return
        new = frappe.copy_doc(self)
        new.status = "Open"
        new.progress = 0
        new.completed_on = None
        new.start_date = step(self.start_date) if self.start_date else None
        new.due_date = nxt
        new.insert(ignore_permissions=True)


def get_children(doctype, parent="", project=None, is_root=False, **filters):
    return frappe.get_all(
        "PM Task",
        fields=["name as value", "subject as title", "is_group as expandable"],
        filters={
            "parent_pm_task": ["=", parent or ""] if not is_root else ["is", "not set"],
            **({"project": project} if project else {}),
        },
        order_by="backlog_rank asc, creation asc",
    )


@frappe.whitelist()
def set_status(task, status):
    doc = frappe.get_doc("PM Task", task)
    doc.check_permission("write")
    doc.status = status
    doc.save()
    return doc.status


@frappe.whitelist()
def move_to_project(task, project):
    """Move a task (and its subtasks) to another project (feature 47)."""
    doc = frappe.get_doc("PM Task", task)
    doc.check_permission("write")
    if doc.project == project:
        frappe.throw(_("Task is already in {0}").format(project))
    if not frappe.db.exists("PM Project", project):
        frappe.throw(_("Project {0} not found").format(project))
    if not frappe.has_permission("PM Project", "write", project):
        frappe.throw(_("You need write access to the target project"), frappe.PermissionError)
    old = doc.project
    names = [task] + [d for d in _descendants(task)]
    for name in names:
        t = frappe.get_doc("PM Task", name)
        t.project = project
        t.sprint = t.epic = t.milestone = None
        if name == task:
            t.parent_pm_task = None
        t.flags.ignore_permissions = True
        t.save()
    doc.add_comment("Comment", _("Moved from project {0} to {1}").format(old, project))
    doc.reload()
    doc.project = old
    doc.refresh_project()
    return {"moved": len(names), "project": project}


def _descendants(task):
    out = []
    for child in frappe.get_all("PM Task", filters={"parent_pm_task": task}, pluck="name"):
        out.append(child)
        out.extend(_descendants(child))
    return out


@frappe.whitelist()
def blocking_info(task):
    """Tasks this one waits on, and tasks waiting on it (feature 39)."""
    doc = frappe.get_doc("PM Task", task)
    doc.check_permission("read")
    blocked_by = frappe.db.sql(
        """select t.name, t.subject, t.status from `tabPM Task Dependency` d
        join `tabPM Task` t on t.name = d.depends_on_task
        where d.parent = %s and d.parenttype = 'PM Task' and t.status not in ('Completed','Cancelled')""",
        task,
        as_dict=True,
    )
    blocking = frappe.db.sql(
        """select t.name, t.subject, t.status from `tabPM Task Dependency` d
        join `tabPM Task` t on t.name = d.parent
        where d.depends_on_task = %s and d.parenttype = 'PM Task' and t.status not in ('Completed','Cancelled')""",
        task,
        as_dict=True,
    )
    return {"blocked_by": blocked_by, "blocking": blocking}


def on_doctype_update():
    """Composite indexes for the most common task filters (boards, lists, overdue job)."""
    frappe.db.add_index("PM Task", ["project", "status"])
    frappe.db.add_index("PM Task", ["status", "due_date"])
    frappe.db.add_index("PM Task", ["sprint", "status"])
