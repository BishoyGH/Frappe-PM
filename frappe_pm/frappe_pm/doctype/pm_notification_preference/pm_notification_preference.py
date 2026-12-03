import frappe
from frappe.model.document import Document


class PMNotificationPreference(Document):
    def on_update(self):
        """Email delivery rides on Frappe's own Notification Log emails, so mirror the choice
        into the user's native Notification Settings."""
        if not frappe.db.exists("Notification Settings", self.user):
            frappe.get_doc({"doctype": "Notification Settings", "user": self.user}).insert(
                ignore_permissions=True
            )
        frappe.db.set_value(
            "Notification Settings",
            self.user,
            "enable_email_notifications",
            int(bool(self.email_notifications)),
        )
