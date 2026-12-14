import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm.frappe_pm.doctype.agile_epic.agile_epic import points_progress
from frappe_pm.native import CUSTOM_FIELDS, create_native_fields


class TestNativeFoundation(FrappeTestCase):
    def test_fields_defined(self):
        names = {f["fieldname"] for f in CUSTOM_FIELDS["Task"]}
        self.assertTrue({"pm_issue_type", "pm_story_points", "pm_sprint", "pm_epic", "pm_rank"} <= names)
        self.assertTrue({f["fieldname"] for f in CUSTOM_FIELDS["Project"]} >= {"pm_key", "pm_lead"})

    def test_epic_progress(self):
        tasks = [
            {"status": "Completed", "pm_story_points": 3},
            {"status": "Open", "pm_story_points": 1},
        ]
        self.assertEqual(points_progress(tasks), 75.0)
        self.assertEqual(points_progress([]), 0.0)

    def test_erpnext_installed(self):
        self.assertTrue(frappe.db.exists("DocType", "Project"), "CI site must have ERPNext installed")

    def test_native_fields_on_real_erpnext(self):
        self.assertTrue(create_native_fields())
        self.assertTrue(create_native_fields())  # idempotent
        for dt, fn in (("Task", "pm_issue_type"), ("Project", "pm_key")):
            self.assertTrue(frappe.db.exists("Custom Field", f"{dt}-{fn}"))
        self.assertEqual(frappe.db.get_value("Custom Field", "Task-pm_sprint", "options"), "Agile Sprint")
        self.assertEqual(frappe.db.get_value("Custom Field", "Task-pm_epic", "options"), "Agile Epic")

    def test_sprint_and_epic_link_to_native_task(self):
        project = frappe.get_doc({"doctype": "Project", "project_name": "PM Test Project"}).insert(
            ignore_mandatory=True
        )
        sprint = frappe.get_doc(
            {"doctype": "Agile Sprint", "sprint_name": "S1", "project": project.name, "status": "Active"}
        ).insert(ignore_mandatory=True)
        epic = frappe.get_doc({"doctype": "Agile Epic", "epic_name": "E1", "project": project.name}).insert()
        task = frappe.get_doc(
            {
                "doctype": "Task",
                "subject": "T1",
                "project": project.name,
                "pm_sprint": sprint.name,
                "pm_epic": epic.name,
                "pm_story_points": 2,
            }
        ).insert(ignore_mandatory=True)
        self.assertEqual(frappe.db.get_value("Task", task.name, "pm_sprint"), sprint.name)
        epic.reload()
        epic.save()
        self.assertEqual(epic.progress, 0)
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                {"doctype": "Agile Sprint", "sprint_name": "S2", "project": project.name, "status": "Active"}
            ).insert()


class TestRetirePatch(FrappeTestCase):
    def test_patch_is_idempotent_on_clean_site(self):
        from frappe_pm.patches import retire_parallel_pm

        retire_parallel_pm.execute()
        retire_parallel_pm.execute()
        self.assertTrue(frappe.db.exists("DocType", "Agile Sprint"))


class TestRetireMigration(FrappeTestCase):
    """Seed old-style PM rows (rows are mocked, the old tables no longer exist) and migrate them."""

    def test_old_data_lands_in_native_doctypes(self):
        from unittest import mock

        from frappe_pm.patches import retire_parallel_pm as patch

        create_native_fields()
        old = {
            "PM Project": [
                frappe._dict(
                    name="PM-P1",
                    project_name="Legacy Project",
                    status="Open",
                    project_manager="Administrator",
                    start_date="2026-01-01",
                    end_date="2026-06-30",
                )
            ],
            "PM Sprint": [
                frappe._dict(
                    name="PM-S1",
                    sprint_name="Legacy Sprint",
                    project="PM-P1",
                    status="Active",
                    goal="Ship",
                    start_date="2026-01-01",
                    end_date="2026-01-14",
                )
            ],
            "PM Epic": [
                frappe._dict(
                    name="PM-E1", epic_name="Legacy Epic", project="PM-P1", status="Done", color="blue"
                )
            ],
            "PM Task": [
                frappe._dict(
                    name="PM-T1",
                    subject="Legacy bug",
                    project="PM-P1",
                    task_type="Bug",
                    status="In Review",
                    priority="Critical",
                    sprint="PM-S1",
                    epic="PM-E1",
                    start_date=None,
                    due_date=None,
                    estimated_hours=3,
                    story_points=5,
                    backlog_rank=2,
                    description="d",
                )
            ],
        }
        with mock.patch.object(patch, "_rows", lambda dt, fields: old.get(dt, [])):
            patch._migrate()

        project = frappe.db.get_value("Project", {"project_name": "Legacy Project"})
        self.assertTrue(project)
        sprint = frappe.db.get_value("Agile Sprint", {"sprint_name": "Legacy Sprint", "project": project})
        epic = frappe.db.get_value("Agile Epic", {"epic_name": "Legacy Epic", "project": project})
        self.assertTrue(sprint and epic)
        task = frappe.db.get_value(
            "Task",
            {"subject": "Legacy bug", "project": project},
            ["status", "priority", "pm_issue_type", "pm_story_points", "pm_sprint", "pm_epic"],
            as_dict=True,
        )
        self.assertEqual(task.status, "Pending Review")
        self.assertEqual(task.priority, "Urgent")
        self.assertEqual(task.pm_issue_type, "Bug")
        self.assertEqual(task.pm_story_points, 5)
        self.assertEqual((task.pm_sprint, task.pm_epic), (sprint, epic))
