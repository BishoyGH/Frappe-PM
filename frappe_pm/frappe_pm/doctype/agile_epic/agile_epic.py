import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


def points_progress(tasks):
    """Percent of story points done. Tasks without points count as 1."""
    total = done = 0.0
    for t in tasks:
        pts = t.get("pm_story_points") or 1
        total += pts
        if t.get("status") == "Completed":
            done += pts
    return round(done * 100 / total, 2) if total else 0.0


class AgileEpic(Document):
    def validate(self):
        if self.start_date and self.end_date and getdate(self.end_date) < getdate(self.start_date):
            frappe.throw(_("End Date cannot be before Start Date"))
        if not self.is_new():
            tasks = frappe.get_all(
                "Task",
                filters={"pm_epic": self.name, "status": ["!=", "Cancelled"]},
                fields=["status", "pm_story_points"],
            )
            self.progress = points_progress(tasks)
