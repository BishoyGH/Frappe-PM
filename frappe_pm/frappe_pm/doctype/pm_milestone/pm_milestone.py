import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import nowdate


def has_cycle(name, depends_on, get_parent):
    """True if following depends_on links from `depends_on` leads back to `name`."""
    seen = set()
    while depends_on and depends_on not in seen:
        if depends_on == name:
            return True
        seen.add(depends_on)
        depends_on = get_parent(depends_on)
    return False


def billing_state(status, billing_amount, current):
    """Completing a milestone with an amount makes it Ready to Bill; Billed is never reverted."""
    if current == "Billed":
        return "Billed"
    if status == "Completed" and (billing_amount or 0) > 0:
        return "Ready to Bill"
    return "Not Billable" if not billing_amount else (current or "Not Billable")


class PMMilestone(Document):
    def validate(self):
        self.validate_dependency()
        self.completed_on = (self.completed_on or nowdate()) if self.status == "Completed" else None
        self.billing_status = billing_state(self.status, self.billing_amount, self.billing_status)

    def validate_dependency(self):
        if not self.depends_on:
            return
        parent = frappe.db.get_value("PM Milestone", self.depends_on, ["project", "status"], as_dict=True)
        if not parent:
            return
        if parent.project != self.project:
            frappe.throw(_("A milestone can only depend on a milestone of the same project"))
        if self.name and has_cycle(
            self.name, self.depends_on, lambda m: frappe.db.get_value("PM Milestone", m, "depends_on")
        ):
            frappe.throw(_("Circular milestone dependency"))
        if self.status == "Completed" and parent.status != "Completed":
            frappe.throw(
                _("Complete {0} before completing this milestone").format(self.depends_on),
                title=_("Blocked by dependency"),
            )
