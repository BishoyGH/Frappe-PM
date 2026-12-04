"""Row-level visibility: privileged roles see everything, others only projects they belong to.

The rule covers PM Project and every project-linked DocType (tasks, sprints, issues, risks, budgets...)."""

import frappe

PRIVILEGED = {"System Manager", "PM Admin", "Project Manager"}


def _privileged(user):
    return user == "Administrator" or bool(PRIVILEGED & set(frappe.get_roles(user)))


def _member_projects(user):
    rows = frappe.get_all(
        "PM Project Member", filters={"user": user, "parenttype": "PM Project"}, pluck="parent"
    )
    owned = frappe.get_all("PM Project", filters={"project_manager": user}, pluck="name")
    return list(set(rows) | set(owned))


def _restrict_to_members():
    """PM Settings switch: when on, even public projects are limited to the user's own projects."""
    return bool(frappe.db.get_single_value("PM Settings", "restrict_to_member_projects"))


def _visible_projects(user):
    """Names of projects the (non-privileged) user may see."""
    names = set(_member_projects(user))
    if not _restrict_to_members():
        names |= set(frappe.get_all("PM Project", filters={"is_private": 0}, pluck="name"))
    return names


def _allowed(project, user):
    if not project:
        return True
    row = frappe.db.get_value("PM Project", project, ["is_private"], as_dict=True)
    if not row:
        return True
    if project in _member_projects(user):
        return True
    return not row.is_private and not _restrict_to_members()


def project_query(user=None):
    user = user or frappe.session.user
    if _privileged(user):
        return ""
    names = _visible_projects(user)
    if not names:
        return "1=0"
    return "`tabPM Project`.name in ({})".format(", ".join(frappe.db.escape(n) for n in names))


def _linked_query(doctype, user=None):
    user = user or frappe.session.user
    if _privileged(user):
        return ""
    names = _visible_projects(user)
    if not names:
        return "1=0"
    return "ifnull(`tab{}`.project, '') in ('', {})".format(
        doctype, ", ".join(frappe.db.escape(n) for n in names)
    )


def _linked_permission(doc, user=None):
    user = user or frappe.session.user
    return _privileged(user) or _allowed(doc.get("project"), user)


# Every project-linked DocType gets the same row-level rule as PM Task
PROJECT_LINKED = (
    "PM Task",
    "PM Sprint",
    "PM Milestone",
    "PM Epic",
    "PM Release",
    "PM Issue",
    "PM Risk",
    "PM Change Request",
    "PM Decision",
    "PM Baseline",
    "PM Stakeholder",
    "PM Status Update",
    "PM Meeting Note",
    "PM Retrospective",
    "PM Announcement",
    "PM Project Budget",
    "PM Expense Claim",
    "PM Invoice",
    "PM Resource Allocation",
)


def has_project_permission(doc, user=None, permission_type=None):
    user = user or frappe.session.user
    return _privileged(user) or _allowed(doc.name, user)


def has_task_permission(doc, user=None, permission_type=None):
    return _linked_permission(doc, user)


def _slug(dt):
    return dt.lower().replace(" ", "_")


def _make_query(dt):
    def fn(user=None):
        return _linked_query(dt, user)

    fn.__name__ = f"query_{_slug(dt)}"
    return fn


def _make_perm(dt):
    def fn(doc, user=None, permission_type=None):
        return _linked_permission(doc, user)

    fn.__name__ = f"perm_{_slug(dt)}"
    return fn


for _dt in PROJECT_LINKED:
    globals()[f"query_{_slug(_dt)}"] = _make_query(_dt)
    globals()[f"perm_{_slug(_dt)}"] = _make_perm(_dt)


PREF = "PM Notification Preference"
PREF_ADMINS = {"System Manager", "PM Admin"}


def _pref_admin(user):
    return user == "Administrator" or bool(PREF_ADMINS & set(frappe.get_roles(user)))


def preference_query(user=None):
    """Notification preferences are personal: everyone but admins sees only their own."""
    user = user or frappe.session.user
    if _pref_admin(user):
        return ""
    return "`tabPM Notification Preference`.`user` = {}".format(frappe.db.escape(user))


def has_preference_permission(doc, user=None, permission_type=None):
    user = user or frappe.session.user
    return _pref_admin(user) or doc.user == user
