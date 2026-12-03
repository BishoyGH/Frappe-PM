import frappe
from frappe.model.document import Document


class PMTimeLog(Document):
    pass


def on_doctype_update():
    """Indexes for time reports, which filter by project and task."""
    frappe.db.add_index("PM Time Log", ["project", "task"])
