import frappe

from frappe_pm.install import create_timesheet_workflow


def execute():
    frappe.reload_doc("frappe_pm", "doctype", "pm_timesheet")
    create_timesheet_workflow()
