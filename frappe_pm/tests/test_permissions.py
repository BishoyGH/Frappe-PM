import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm.tests.test_core import make_project, make_task

MEMBER = "pm_perm_member@example.com"
CLIENT = "pm_perm_client@example.com"
MANAGER = "pm_perm_manager@example.com"


def make_user(email, role):
    if not frappe.db.exists("User", email):
        u = frappe.get_doc({"doctype": "User", "email": email, "first_name": "Perm", "send_welcome_email": 0})
        u.append("roles", {"role": role})
        u.insert(ignore_permissions=True)


class TestProjectScope(FrappeTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        make_user(MEMBER, "Team Member")
        make_user(CLIENT, "PM Client")
        make_user(MANAGER, "Project Manager")

    def setUp(self):
        frappe.set_user("Administrator")
        self.mine = make_project(project_name="Scope Mine", members=[{"user": MEMBER}])
        self.other = make_project(project_name="Scope Other")
        self.task_mine = make_task(self.mine.name, subject="mine")
        self.task_other = make_task(self.other.name, subject="other")
        frappe.db.set_single_value("PM Settings", "restrict_to_member_projects", 1)

    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.set_single_value("PM Settings", "restrict_to_member_projects", 1)

    def names(self, doctype, user):
        frappe.set_user(user)
        return {r.name for r in frappe.get_list(doctype, fields=["name"], limit_page_length=0)}

    def test_member_sees_only_own_projects_and_tasks(self):
        projects = self.names("PM Project", MEMBER)
        self.assertIn(self.mine.name, projects)
        self.assertNotIn(self.other.name, projects)
        tasks = self.names("PM Task", MEMBER)
        self.assertIn(self.task_mine.name, tasks)
        self.assertNotIn(self.task_other.name, tasks)

    def test_manager_sees_everything(self):
        self.assertTrue({self.mine.name, self.other.name} <= self.names("PM Project", MANAGER))

    def test_has_permission_blocks_other_project(self):
        frappe.set_user(MEMBER)
        self.assertTrue(frappe.has_permission("PM Task", "read", self.task_mine.name))
        self.assertFalse(frappe.has_permission("PM Task", "read", self.task_other.name))
        self.assertFalse(frappe.has_permission("PM Project", "read", self.other.name))

    def test_other_linked_doctypes_are_scoped(self):
        frappe.set_user("Administrator")
        sprint = lambda p: frappe.get_doc(
            {
                "doctype": "PM Sprint",
                "sprint_name": "S",
                "project": p,
                "start_date": "2026-01-01",
                "end_date": "2026-01-14",
            }
        ).insert()
        mine, other = sprint(self.mine.name), sprint(self.other.name)
        frappe.set_user(MEMBER)
        sprints = self.names("PM Sprint", MEMBER)
        self.assertIn(mine.name, sprints)
        self.assertNotIn(other.name, sprints)
        self.assertFalse(frappe.has_permission("PM Sprint", "read", other.name))

    def test_setting_off_exposes_public_projects(self):
        frappe.db.set_single_value("PM Settings", "restrict_to_member_projects", 0)
        self.assertIn(self.other.name, self.names("PM Project", MEMBER))
        self.assertIn(self.task_other.name, self.names("PM Task", MEMBER))

    def test_private_project_stays_hidden_when_setting_off(self):
        frappe.db.set_single_value("PM Settings", "restrict_to_member_projects", 0)
        self.other.db_set("is_private", 1)
        self.assertNotIn(self.other.name, self.names("PM Project", MEMBER))

    def test_user_without_projects_sees_nothing(self):
        frappe.set_user("Administrator")
        make_user("pm_perm_loner@example.com", "Team Member")
        self.assertEqual(self.names("PM Task", "pm_perm_loner@example.com"), set())


class TestFieldAndClientPermissions(FrappeTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        make_user(MEMBER, "Team Member")
        make_user(CLIENT, "PM Client")
        make_user(MANAGER, "Project Manager")

    def tearDown(self):
        frappe.set_user("Administrator")

    def test_budget_fields_are_permlevel_one(self):
        meta = frappe.get_meta("PM Project")
        self.assertEqual(meta.get_field("budget").permlevel, 1)
        self.assertEqual(meta.get_field("actual_cost").permlevel, 1)

    def test_member_cannot_read_budget_but_manager_can(self):
        p = make_project(project_name="Money", members=[{"user": MEMBER}], budget=5000)
        frappe.set_user(MEMBER)
        doc = frappe.get_doc("PM Project", p.name)
        self.assertFalse(doc.has_permlevel_access_to("budget"))
        self.assertTrue(doc.has_permlevel_access_to("project_name"))
        frappe.set_user(MANAGER)
        self.assertTrue(frappe.get_doc("PM Project", p.name).has_permlevel_access_to("budget"))

    def test_client_has_no_desk_access(self):
        p = make_project(project_name="Client Scope", members=[{"user": CLIENT}])
        t = make_task(p.name)
        frappe.set_user(CLIENT)
        for dt, name in (("PM Project", p.name), ("PM Task", t.name)):
            self.assertFalse(frappe.has_permission(dt, "read", name))
            with self.assertRaises(frappe.PermissionError):
                frappe.get_list(dt)
