import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm import board
from frappe_pm.native import create_native_fields


class TestBoard(FrappeTestCase):
    def setUp(self):
        create_native_fields()
        self.project = frappe.get_doc(
            {"doctype": "Project", "project_name": f"Board Test {frappe.generate_hash(length=6)}"}
        ).insert(ignore_mandatory=True)
        self.sprint = (
            frappe.get_doc(
                {
                    "doctype": "Agile Sprint",
                    "sprint_name": "S1",
                    "project": self.project.name,
                    "status": "Active",
                }
            )
            .insert(ignore_mandatory=True)
            .name
        )
        self.in_sprint = self._task("A", self.sprint, "Bug")
        self.other = self._task("B", None, "Story")

    def _task(self, subject, sprint, kind):
        return (
            frappe.get_doc(
                {
                    "doctype": "Task",
                    "subject": subject,
                    "project": self.project.name,
                    "pm_sprint": sprint,
                    "pm_issue_type": kind,
                }
            )
            .insert(ignore_mandatory=True)
            .name
        )

    def names(self, **kw):
        data = board.get_board(self.project.name, **kw)
        return [t.name for c in data["columns"] for t in c["tasks"]]

    def test_defaults_to_active_sprint_and_filters(self):
        self.assertEqual(self.names(), [self.in_sprint])
        self.assertEqual(set(self.names(sprint="all")), {self.in_sprint, self.other})
        self.assertEqual(self.names(sprint="all", issue_type="Story"), [self.other])

    def test_move_card(self):
        self.assertEqual(board.move_card(self.in_sprint, "Working"), "Working")
        self.assertEqual(frappe.db.get_value("Task", self.in_sprint, "status"), "Working")
        with self.assertRaises(frappe.ValidationError):
            board.move_card(self.in_sprint, "Cancelled")
