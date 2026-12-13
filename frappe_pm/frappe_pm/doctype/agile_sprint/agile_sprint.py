import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class AgileSprint(Document):
    def validate(self):
        if self.start_date and self.end_date and getdate(self.end_date) < getdate(self.start_date):
            frappe.throw(_("End Date cannot be before Start Date"))
        if self.status == "Active":
            other = frappe.db.exists(
                "Agile Sprint", {"project": self.project, "status": "Active", "name": ["!=", self.name]}
            )
            if other:
                frappe.throw(_("Project already has an active sprint: {0}").format(other))
