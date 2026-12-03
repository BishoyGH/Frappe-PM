import frappe

from frappe_pm.install import create_change_request_workflow


def execute():
    frappe.reload_doc("frappe_pm", "doctype", "pm_change_request")
    create_change_request_workflow()
