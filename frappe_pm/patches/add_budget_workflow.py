import frappe

from frappe_pm.install import create_budget_workflow


def execute():
    frappe.reload_doc("frappe_pm", "doctype", "pm_project_budget")
    create_budget_workflow()
