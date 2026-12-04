import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, date_diff, flt, getdate, nowdate


class PMProject(Document):
    def validate(self):
        self.validate_dates()
        self.validate_members()
        self.validate_hierarchy()
        self.validate_phases()
        self.update_rollups()

    def validate_hierarchy(self):
        seen = {self.name}
        parent = self.parent_project
        while parent:
            if parent in seen:
                frappe.throw(_("A project cannot be its own parent or sit under one of its sub-projects"))
            seen.add(parent)
            parent = frappe.db.get_value("PM Project", parent, "parent_project")

    def validate_phases(self):
        names = set()
        for ph in self.phases:
            if ph.phase_name in names:
                frappe.throw(_("Phase {0} is added more than once").format(ph.phase_name))
            names.add(ph.phase_name)
            if ph.start_date and ph.end_date and getdate(ph.end_date) < getdate(ph.start_date):
                frappe.throw(_("Phase {0}: end date cannot be before start date").format(ph.phase_name))

    def validate_dates(self):
        if self.start_date and self.end_date and getdate(self.end_date) < getdate(self.start_date):
            frappe.throw(_("Planned End Date cannot be before Start Date"))

    def validate_members(self):
        seen = set()
        for m in self.members:
            if m.user in seen:
                frappe.throw(_("User {0} is added more than once").format(m.user))
            seen.add(m.user)

    def update_rollups(self):
        if self.is_new():
            return
        row = frappe.db.sql(
            """select count(*), sum(status = 'Completed'), coalesce(sum(estimated_hours),0),
				coalesce(sum(actual_hours),0), coalesce(avg(progress),0)
			from `tabPM Task` where project = %s and status != 'Cancelled' and is_group = 0""",
            self.name,
        )[0]
        self.total_tasks = row[0] or 0
        self.completed_tasks = int(row[1] or 0)
        self.estimated_hours = row[2]
        self.actual_hours = row[3]
        self.percent_complete = (self.completed_tasks / self.total_tasks * 100) if self.total_tasks else 0
        self.health = self.compute_health()
        if self.status == "Active" and not self.actual_start_date:
            self.actual_start_date = nowdate()
        if self.status == "Completed" and not self.actual_end_date:
            self.actual_end_date = nowdate()

    def compute_health(self):
        if self.status in ("Completed", "Cancelled"):
            return "Green"
        overdue = frappe.db.count("PM Task", {"project": self.name, "is_overdue": 1})
        late = bool(self.end_date) and getdate(self.end_date) < getdate(nowdate())
        over_budget = bool(self.budget) and (self.actual_cost or 0) > self.budget
        if late or over_budget or overdue >= 5:
            return "Red"
        if overdue or (self.budget and (self.actual_cost or 0) > 0.9 * self.budget):
            return "Amber"
        return "Green"

    @frappe.whitelist()
    def archive(self):
        self._set_archived(1)

    @frappe.whitelist()
    def restore(self):
        self._set_archived(0)

    def _set_archived(self, value):
        self.check_permission("write")
        if cint(self.is_archived) == value:
            return
        self.db_set("is_archived", value)
        self.add_comment("Info", _("Project archived") if value else _("Project restored"))


@frappe.whitelist()
def create_from_template(template, project_name, start_date=None):
    """Create a project and its tasks from a PM Project Template."""
    from frappe_pm.utils import add_working_days

    frappe.has_permission("PM Project", "create", throw=True)
    tpl = frappe.get_doc("PM Project Template", template)
    start = getdate(start_date or nowdate())
    project = frappe.get_doc(
        {
            "doctype": "PM Project",
            "project_name": project_name,
            "project_type": tpl.project_type,
            "start_date": start,
            "template": tpl.name,
        }
    ).insert()
    for row in tpl.tasks:
        s = add_working_days(start, row.offset_days or 0)
        frappe.get_doc(
            {
                "doctype": "PM Task",
                "subject": row.subject,
                "project": project.name,
                "task_type": row.task_type,
                "priority": row.priority,
                "start_date": s,
                "due_date": add_working_days(s, max((row.duration_days or 1) - 1, 0)),
                "estimated_hours": row.estimated_hours,
            }
        ).insert()
    return project.name


@frappe.whitelist()
def toggle_favourite(project):
    """Star or un-star a project for the current user. Returns the new state."""
    frappe.has_permission("PM Project", "read", project, throw=True)
    existing = frappe.db.get_value("PM Project Favourite", {"user": frappe.session.user, "project": project})
    if existing:
        frappe.delete_doc("PM Project Favourite", existing, ignore_permissions=True)
        return 0
    frappe.get_doc(
        {"doctype": "PM Project Favourite", "user": frappe.session.user, "project": project}
    ).insert(ignore_permissions=True)
    return 1


@frappe.whitelist()
def my_favourites():
    return frappe.get_all(
        "PM Project Favourite", {"user": frappe.session.user}, pluck="project", ignore_permissions=True
    )


@frappe.whitelist()
def clone_project(project, project_name, start_date=None, include_tasks=1, include_members=1):
    """Duplicate a project with its phases, tasks and members, shifting every date by the same offset."""
    frappe.has_permission("PM Project", "create", throw=True)
    src = frappe.get_doc("PM Project", project)
    src.check_permission("read")
    delta = date_diff(start_date, src.start_date) if start_date and src.start_date else 0

    def shift(d):
        return add_days(d, delta) if d else None

    new = frappe.get_doc(
        {
            "doctype": "PM Project",
            "project_name": project_name,
            "status": "Planning",
            "priority": src.priority,
            "project_type": src.project_type,
            "project_manager": src.project_manager,
            "customer": src.customer,
            "parent_project": src.parent_project,
            "description": src.description,
            "start_date": shift(src.start_date) if src.start_date else start_date,
            "end_date": shift(src.end_date),
            "cloned_from": src.name,
            "phases": [
                {
                    "phase_name": ph.phase_name,
                    "status": "Planned",
                    "start_date": shift(ph.start_date),
                    "end_date": shift(ph.end_date),
                }
                for ph in src.phases
            ],
            "members": [{"user": m.user, "project_role": m.project_role} for m in src.members]
            if cint(include_members)
            else [],
        }
    ).insert()
    if cint(include_tasks):
        id_map = {}
        tasks = frappe.get_all(
            "PM Task", {"project": src.name, "status": ["!=", "Cancelled"]}, pluck="name", order_by="creation"
        )
        for name in tasks:
            t = frappe.get_doc("PM Task", name)
            copy = frappe.get_doc(
                {
                    "doctype": "PM Task",
                    "subject": t.subject,
                    "project": new.name,
                    "task_type": t.task_type,
                    "priority": t.priority,
                    "is_group": t.is_group,
                    "phase": t.phase,
                    "description": t.description,
                    "estimated_hours": t.estimated_hours,
                    "start_date": shift(t.start_date),
                    "due_date": shift(t.due_date),
                }
            ).insert()
            id_map[name] = copy.name
        for old, new_name in id_map.items():
            parent = frappe.db.get_value("PM Task", old, "parent_pm_task")
            if parent in id_map:
                frappe.db.set_value("PM Task", new_name, "parent_pm_task", id_map[parent])
    return new.name


def _descendants(project):
    """All sub-projects below a program, at any depth (cycles are blocked on save)."""
    found, queue = [], [project]
    while queue:
        kids = frappe.get_all("PM Project", {"parent_project": ["in", queue]}, pluck="name")
        kids = [k for k in kids if k not in found and k != project]
        found += kids
        queue = kids
    return found


@frappe.whitelist()
def program_rollup(project):
    """Combined progress, budget and hours of a program's sub-projects (all depths, archived excluded)."""
    frappe.has_permission("PM Project", "read", project, throw=True)
    names = [
        n
        for n in _descendants(project)
        if frappe.has_permission("PM Project", "read", n)
        and not frappe.db.get_value("PM Project", n, "is_archived")
    ]
    out = {
        "projects": len(names),
        "total_tasks": 0,
        "completed_tasks": 0,
        "estimated_hours": 0.0,
        "actual_hours": 0.0,
        "budget": 0.0,
        "actual_cost": 0.0,
        "health": None,
    }
    if names:
        rows = frappe.get_all(
            "PM Project",
            {"name": ["in", names]},
            [
                "total_tasks",
                "completed_tasks",
                "estimated_hours",
                "actual_hours",
                "budget",
                "actual_cost",
                "health",
            ],
        )
        for r in rows:
            for key in ("total_tasks", "completed_tasks"):
                out[key] += cint(r[key])
            for key in ("estimated_hours", "actual_hours", "budget", "actual_cost"):
                out[key] += flt(r[key])
        healths = {r.health for r in rows}
        out["health"] = next((h for h in ("Red", "Amber", "Green") if h in healths), None)
    out["percent_complete"] = (
        round(out["completed_tasks"] / out["total_tasks"] * 100, 1) if out["total_tasks"] else 0
    )
    out["budget_used_pct"] = round(out["actual_cost"] / out["budget"] * 100, 1) if out["budget"] else None
    return out
