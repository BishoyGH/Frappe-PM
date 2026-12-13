import frappe
from frappe.tests.utils import FrappeTestCase

from frappe_pm.native import CUSTOM_FIELDS, create_native_fields


class TestNativeFoundation(FrappeTestCase):
    def test_fields_defined(self):
        names = {f["fieldname"] for f in CUSTOM_FIELDS["Task"]}
        self.assertTrue({"pm_issue_type", "pm_story_points", "pm_sprint", "pm_epic", "pm_rank"} <= names)
        self.assertEqual({f["fieldname"] for f in CUSTOM_FIELDS["Project"]} >= {"pm_key", "pm_lead"}, True)

    def test_create_is_idempotent(self):
        has_erp = bool(frappe.db.exists("DocType", "Task"))
        self.assertEqual(create_native_fields(), has_erp)
        self.assertEqual(create_native_fields(), has_erp)
        if has_erp:
            self.assertTrue(frappe.db.exists("Custom Field", "Task-pm_issue_type"))
