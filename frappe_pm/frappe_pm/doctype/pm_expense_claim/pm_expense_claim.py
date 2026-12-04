import frappe
from frappe import _
from frappe.model.document import Document

APPROVERS = {"System Manager", "PM Admin", "Project Manager"}


class PMExpenseClaim(Document):
    def validate(self):
        if (self.amount or 0) <= 0:
            frappe.throw(_("Amount must be greater than zero"))
        if not self.claimed_by:
            self.claimed_by = frappe.session.user
        if self.task and frappe.db.get_value("PM Task", self.task, "project") != self.project:
            frappe.throw(_("Task does not belong to this project"))
        before = self.get_doc_before_save()
        old = before.status if before else "Draft"
        if self.status != old or (not before and self.status != "Draft"):
            if self.status in ("Approved", "Rejected"):
                if frappe.session.user != "Administrator" and not APPROVERS & set(frappe.get_roles()):
                    frappe.throw(_("Only a project manager can approve or reject expense claims"))
                self.approved_by = frappe.session.user
            else:
                self.approved_by = None

    def on_update(self):
        self.refresh_project_cost()

    def after_delete(self):
        self.refresh_project_cost()

    def refresh_project_cost(self):
        from frappe_pm.utils import recalculate_project_cost

        recalculate_project_cost(self.project)
