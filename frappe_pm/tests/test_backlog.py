import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm import backlog
from frappe_pm.native import create_native_fields


class TestBacklog(FrappeTestCase):
    def setUp(self):
        create_native_fields()
        self.project = frappe.get_doc(
            {"doctype": "Project", "project_name": f"Backlog Test {frappe.generate_hash(length=6)}"}
        ).insert(ignore_mandatory=True)
        self.s1 = self._sprint("S1", "Planned")
        self.s2 = self._sprint("S2", "Planned")
        self.t = [self._task(f"T{i}", i) for i in (1, 2, 3)]

    def _sprint(self, name, status):
        return (
            frappe.get_doc(
                {
                    "doctype": "Agile Sprint",
                    "sprint_name": name,
                    "project": self.project.name,
                    "status": status,
                }
            )
            .insert(ignore_mandatory=True)
            .name
        )

    def _task(self, subject, points):
        return (
            frappe.get_doc(
                {
                    "doctype": "Task",
                    "subject": subject,
                    "project": self.project.name,
                    "pm_story_points": points,
                }
            )
            .insert(ignore_mandatory=True)
            .name
        )

    def test_move_rank_and_totals(self):
        backlog.move_task(self.t[0], self.s1)
        backlog.move_task(self.t[2], None, before=self.t[1])
        data = backlog.get_planning_data(self.project.name)
        self.assertEqual([r.name for r in data["backlog"]], [self.t[2], self.t[1]])
        self.assertEqual(data["backlog_points"], 5)
        self.assertEqual(data["sprints"][0]["points"], 1)

    def test_start_and_complete_rolls_over(self):
        backlog.move_task(self.t[0], self.s1)
        backlog.move_task(self.t[1], self.s1)
        frappe.db.set_value("Task", self.t[1], "status", "Completed")
        backlog.start_sprint(self.s1)
        self.assertEqual(backlog.complete_sprint(self.s1, self.s2)["moved"], 1)
        self.assertEqual(frappe.db.get_value("Task", self.t[0], "pm_sprint"), self.s2)
        self.assertEqual(frappe.db.get_value("Task", self.t[1], "pm_sprint"), self.s1)
        self.assertEqual(frappe.db.get_value("Agile Sprint", self.s1, "status"), "Closed")
        with self.assertRaises(frappe.ValidationError):
            backlog.start_sprint(self.s1)
