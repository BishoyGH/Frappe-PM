import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm import issue
from frappe_pm.native import create_native_fields


class TestIssue(FrappeTestCase):
    def setUp(self):
        create_native_fields()
        self.project = frappe.get_doc(
            {"doctype": "Project", "project_name": f"Issue Test {frappe.generate_hash(length=6)}"}
        ).insert(ignore_mandatory=True)

    def test_create_and_detail(self):
        name = issue.create_issue(self.project.name, " Fix login ", "Bug", story_points=3)
        t = issue.get_issue(name)
        self.assertEqual((t.subject, t.pm_issue_type, t.pm_story_points), ("Fix login", "Bug", 3))
        with self.assertRaises(frappe.ValidationError):
            issue.create_issue(self.project.name, "  ")

    def test_comment_subtask_status(self):
        name = issue.create_issue(self.project.name, "Parent")
        issue.add_comment(name, "hello")
        sub = issue.add_subtask(name, "Child")
        issue.update_issue(name, "status", "Working")
        t = issue.get_issue(name)
        self.assertEqual([c.content for c in t.comments], ["hello"])
        self.assertEqual([s.name for s in t.subtasks], [sub])
        self.assertEqual(t.status, "Working")
        with self.assertRaises(frappe.ValidationError):
            issue.update_issue(name, "project", "x")
