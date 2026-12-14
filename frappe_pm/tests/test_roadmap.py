import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm import roadmap
from frappe_pm.native import create_native_fields


class TestRoadmap(FrappeTestCase):
    def test_progress_from_points(self):
        create_native_fields()
        p = frappe.get_doc(
            {"doctype": "Project", "project_name": f"Road {frappe.generate_hash(length=6)}"}
        ).insert(ignore_mandatory=True)
        e = frappe.get_doc(
            {
                "doctype": "Agile Epic",
                "epic_name": "E1",
                "project": p.name,
                "start_date": "2026-01-01",
                "end_date": "2026-03-01",
            }
        ).insert(ignore_mandatory=True)
        for pts, status in ((3, "Completed"), (1, "Open")):
            frappe.get_doc(
                {
                    "doctype": "Task",
                    "subject": "t",
                    "project": p.name,
                    "pm_epic": e.name,
                    "pm_story_points": pts,
                    "status": status,
                }
            ).insert(ignore_mandatory=True)
        d = roadmap.get_roadmap(p.name)
        self.assertEqual(d["epics"][0]["progress"], 75)
        self.assertEqual(d["start"], "2026-01-01")
        self.assertEqual(len(roadmap.get_epic_tasks(e.name)), 2)
