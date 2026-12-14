import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from frappe_pm import agile_reports as r
from frappe_pm.native import create_native_fields


class TestAgileReports(FrappeTestCase):
    def setUp(self):
        create_native_fields()
        self.project = frappe.get_doc(
            {"doctype": "Project", "project_name": f"Rep {frappe.generate_hash(length=6)}"}
        ).insert(ignore_mandatory=True)
        self.sprint = frappe.get_doc(
            {
                "doctype": "Agile Sprint",
                "sprint_name": "S1",
                "project": self.project.name,
                "start_date": add_days(today(), -4),
                "end_date": add_days(today(), 4),
            }
        ).insert()
        for subject, pts, status in (("A", 3, "Completed"), ("B", 5, "Open")):
            t = frappe.get_doc(
                {
                    "doctype": "Task",
                    "subject": subject,
                    "project": self.project.name,
                    "pm_sprint": self.sprint.name,
                    "pm_story_points": pts,
                    "status": status,
                }
            ).insert(ignore_mandatory=True)
            if status == "Completed":
                frappe.db.set_value("Task", t.name, "completed_on", today())

    def test_burndown(self):
        _c, rows, *_ = r.sprint_burndown({"sprint": self.sprint.name})
        self.assertEqual(rows[0]["remaining"], 8)
        self.assertEqual(rows[4]["remaining"], 5)
        self.assertEqual(rows[-1]["remaining"], None)
        self.assertEqual(rows[-1]["ideal"], 0)

    def test_sprint_report(self):
        *_a, summary = r.sprint_report({"sprint": self.sprint.name})
        self.assertEqual([s["value"] for s in summary], [3, 5])

    def test_velocity_created_workload(self):
        frappe.db.set_value("Agile Sprint", self.sprint.name, "status", "Closed")
        rows = r.velocity({"project": self.project.name})[1]
        self.assertEqual((rows[0]["committed"], rows[0]["completed"]), (8, 3))
        cr = r.created_vs_resolved({"project": self.project.name})[1][-1]
        self.assertEqual((cr["created"], cr["resolved"]), (2, 1))
        w = r.workload({"project": self.project.name})[1]
        self.assertEqual((w[0]["tasks"], w[0]["points"]), (1, 5))
