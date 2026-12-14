import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm import search
from frappe_pm.native import create_native_fields


class TestSearch(FrappeTestCase):
    def setUp(self):
        create_native_fields()
        self.project = frappe.get_doc(
            {"doctype": "Project", "project_name": f"Search Test {frappe.generate_hash(length=6)}"}
        ).insert(ignore_mandatory=True)
        for subject, kind in (("Login crash", "Bug"), ("Add export", "Story")):
            frappe.get_doc(
                {"doctype": "Task", "subject": subject, "project": self.project.name, "pm_issue_type": kind}
            ).insert(ignore_mandatory=True)

    def test_text_and_filters(self):
        base = {"project": self.project.name}
        self.assertEqual(len(search.search(base)), 2)
        self.assertEqual([r.subject for r in search.search(base, "crash")], ["Login crash"])
        self.assertEqual([r.subject for r in search.search({**base, "issue_type": "Story"})], ["Add export"])
        self.assertEqual(len(search.search({**base, "preset": "unassigned"})), 2)

    def test_saved_filters(self):
        name = search.save_filter("Bugs", {"issue_type": "Bug"})
        self.assertIn(name, [s.name for s in search.get_saved()])
        search.save_filter("Bugs", {"issue_type": "Story"})
        self.assertEqual(len(search.get_saved()), 1)
        search.delete_filter(name)
        self.assertEqual(search.get_saved(), [])
