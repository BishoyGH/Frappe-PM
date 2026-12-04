"""Optional ERPNext integration: customers, sales invoices and expense purchase invoices.

Everything here degrades gracefully: when the ERPNext app is not installed (or the integration is
switched off in PM Settings) the status call reports it, listings are empty and pushes raise a clear
validation message instead of touching missing DocTypes.
"""

import frappe
from frappe import _
from frappe.utils import flt, nowdate

MANAGERS = {"System Manager", "PM Admin", "Project Manager"}


def installed():
    return "erpnext" in frappe.get_installed_apps()


def enabled():
    return installed() and bool(frappe.db.get_single_value("PM Settings", "enable_erpnext"))


def require_enabled():
    if not installed():
        frappe.throw(_("ERPNext is not installed on this site"))
    if not enabled():
        frappe.throw(_("Enable the ERPNext integration in PM Settings first"))
    if not (MANAGERS & set(frappe.get_roles())):
        frappe.throw(_("Only a project manager can use the ERPNext integration"), frappe.PermissionError)


def setting(field, label):
    value = frappe.db.get_single_value("PM Settings", field)
    if not value:
        frappe.throw(_("Set {0} in PM Settings first").format(label))
    return value


@frappe.whitelist()
def get_status():
    """State of the integration, for the UI to show or hide ERPNext actions."""
    return {"installed": installed(), "enabled": enabled()}


@frappe.whitelist()
def list_customers(txt=""):
    if not enabled():
        return []
    return frappe.get_all(
        "Customer",
        filters={"disabled": 0, "customer_name": ["like", f"%{txt or ''}%"]},
        fields=["name", "customer_name"],
        limit_page_length=20,
        order_by="customer_name",
    )


@frappe.whitelist()
def create_sales_invoice(invoice):
    """Create a draft ERPNext Sales Invoice from an issued or paid PM Invoice."""
    require_enabled()
    doc = frappe.get_doc("PM Invoice", invoice)
    if doc.sales_invoice:
        frappe.throw(_("Already sent to ERPNext as {0}").format(doc.sales_invoice))
    if doc.status not in ("Issued", "Paid"):
        frappe.throw(_("Issue the invoice before sending it to ERPNext"))
    if not doc.customer or not frappe.db.exists("Customer", doc.customer):
        frappe.throw(_("Set a valid ERPNext customer on the project first"))
    item = setting("erpnext_time_item", _("Item for Billable Time"))
    si = frappe.get_doc(
        {
            "doctype": "Sales Invoice",
            "customer": doc.customer,
            "company": setting("erpnext_company", _("Company")),
            "posting_date": doc.invoice_date or nowdate(),
            "set_posting_time": 1,
            "items": [
                {
                    "item_code": item,
                    "description": r.description,
                    "qty": flt(r.hours),
                    "rate": flt(r.rate),
                }
                for r in doc.items
            ],
        }
    ).insert()
    doc.db_set("sales_invoice", si.name)
    return si.name


@frappe.whitelist()
def create_purchase_invoice(expense):
    """Create a draft ERPNext Purchase Invoice from an approved expense claim."""
    require_enabled()
    doc = frappe.get_doc("PM Expense Claim", expense)
    if doc.purchase_invoice:
        frappe.throw(_("Already sent to ERPNext as {0}").format(doc.purchase_invoice))
    if doc.status != "Approved":
        frappe.throw(_("Only approved expenses can be sent to ERPNext"))
    pi = frappe.get_doc(
        {
            "doctype": "Purchase Invoice",
            "supplier": setting("erpnext_supplier", _("Default Expense Supplier")),
            "company": setting("erpnext_company", _("Company")),
            "posting_date": doc.expense_date or nowdate(),
            "set_posting_time": 1,
            "bill_no": doc.name,
            "items": [
                {
                    "item_code": setting("erpnext_expense_item", _("Item for Expenses")),
                    "description": doc.description,
                    "qty": 1,
                    "rate": flt(doc.amount),
                }
            ],
        }
    ).insert()
    doc.db_set("purchase_invoice", pi.name)
    return pi.name
