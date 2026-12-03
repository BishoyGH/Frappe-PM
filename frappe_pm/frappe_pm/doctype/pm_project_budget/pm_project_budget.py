import frappe
from frappe import _
from frappe.model.document import Document


class PMProjectBudget(Document):
    def validate(self):
        self.total_planned = sum(r.planned_amount or 0 for r in self.lines)
        self.total_actual = sum(r.actual_amount or 0 for r in self.lines)
        self.variance = self.total_planned - self.total_actual
        pct = self.alert_threshold_percent or 90
        if self.total_planned and self.total_actual >= self.total_planned * pct / 100:
            frappe.msgprint(
                _("Spend has reached {0}% of the planned budget").format(pct), indicator="orange", alert=True
            )
        self.alert_level = self.compute_alert_level()

    def compute_alert_level(self):
        """0 below the threshold, the threshold percent once reached, 100 once spend passes the plan."""
        if not self.total_planned:
            return 0
        if self.total_actual > self.total_planned:
            return 100
        if self.total_actual >= self.total_planned * (self.alert_threshold_percent or 90) / 100:
            return self.alert_threshold_percent or 90
        return 0

    def on_update(self):
        if self.status == "Approved":
            frappe.db.set_value(
                "PM Project", self.project, "budget", self.total_planned, update_modified=False
            )
        self.send_budget_alert()

    def send_budget_alert(self):
        """Notify the project manager once per level crossed (threshold, then over budget)."""
        level = self.alert_level
        previous = self.last_alert_level or 0
        if level != previous:
            frappe.db.set_value(self.doctype, self.name, "last_alert_level", level, update_modified=False)
            self.last_alert_level = level
        if level <= previous:
            return
        project = frappe.db.get_value(
            "PM Project", self.project, ["project_name", "project_manager"], as_dict=True
        )
        if not project:
            return
        users = {u for u in (project.project_manager, self.owner) if u and u != "Guest"}
        if level >= 100:
            subject = _("Budget exceeded on {0}: spend is over the planned budget").format(
                project.project_name
            )
        else:
            subject = _("Budget alert on {0}: spend reached {1}% of the plan").format(
                project.project_name, level
            )
        for user in users:
            frappe.get_doc(
                {
                    "doctype": "Notification Log",
                    "type": "Alert",
                    "for_user": user,
                    "subject": subject,
                    "document_type": self.doctype,
                    "document_name": self.name,
                }
            ).insert(ignore_permissions=True)
