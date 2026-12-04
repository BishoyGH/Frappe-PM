import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, nowdate

MANAGERS = {"System Manager", "PM Admin", "Project Manager"}


def billable_rows(project, from_date, to_date, exclude_invoice=None):
    """Billable, not-yet-invoiced time logs of submitted timesheets for a project and date range."""
    rows = frappe.db.sql(
        """select tl.name, tl.parent, tl.from_time, tl.hours, tl.billing_rate, tl.notes,
			tl.activity_type, tl.task
		from `tabPM Time Log` tl join `tabPM Timesheet` ts on ts.name = tl.parent
		where ts.docstatus = 1 and tl.project = %(project)s and tl.billable = 1
			and (tl.invoice is null or tl.invoice = '' or tl.invoice = %(own)s)
			and date(tl.from_time) between %(f)s and %(t)s
		order by tl.from_time""",
        {"project": project, "f": from_date, "t": to_date, "own": exclude_invoice or ""},
        as_dict=True,
    )
    return [
        {
            "time_log": r.name,
            "timesheet": r.parent,
            "work_date": getdate(r.from_time),
            "description": r.notes or r.activity_type or r.task or _("Time"),
            "hours": flt(r.hours),
            "rate": flt(r.billing_rate),
            "amount": flt(r.hours) * flt(r.billing_rate),
        }
        for r in rows
    ]


@frappe.whitelist()
def get_billable_time(project, from_date, to_date):
    if not frappe.has_permission("PM Invoice", "create"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return billable_rows(project, from_date, to_date)


class PMInvoice(Document):
    def validate(self):
        if getdate(self.from_date) > getdate(self.to_date):
            frappe.throw(_("From Date cannot be after To Date"))
        if not self.invoice_date:
            self.invoice_date = nowdate()
        before = self.get_doc_before_save()
        if before and before.status in ("Paid", "Cancelled") and before.status == self.status:
            frappe.throw(_("A {0} invoice cannot be changed").format(before.status))
        if self.status in ("Issued", "Paid") and not self.items:
            frappe.throw(_("There is no billable time on this invoice"))
        total = hours = 0.0
        for row in self.items:
            row.amount = flt(row.hours) * flt(row.rate)
            hours += flt(row.hours)
            total += row.amount
        self.total_hours, self.total_amount = hours, total
        if self.status != "Draft" and not (MANAGERS & set(frappe.get_roles())):
            frappe.throw(_("Only a project manager can issue or settle invoices"))

    def on_update(self):
        self.sync_time_logs()

    def on_trash(self):
        self.release_time_logs()

    def release_time_logs(self):
        frappe.db.sql("update `tabPM Time Log` set invoice = null where invoice = %s", self.name)

    def sync_time_logs(self):
        self.release_time_logs()
        if self.status == "Cancelled":
            return
        for row in self.items:
            if not row.time_log:
                continue
            taken = frappe.db.get_value("PM Time Log", row.time_log, "invoice")
            if taken and taken != self.name:
                frappe.throw(_("Row {0}: time is already on invoice {1}").format(row.idx, taken))
            frappe.db.set_value("PM Time Log", row.time_log, "invoice", self.name, update_modified=False)


@frappe.whitelist()
def create_invoice(project, from_date, to_date):
    """Draft an invoice from every uninvoiced billable time log in the range."""
    items = billable_rows(project, from_date, to_date)
    if not items:
        frappe.throw(_("No uninvoiced billable time between {0} and {1}").format(from_date, to_date))
    doc = frappe.get_doc(
        {
            "doctype": "PM Invoice",
            "project": project,
            "from_date": from_date,
            "to_date": to_date,
            "items": items,
        }
    ).insert()
    return doc.name
