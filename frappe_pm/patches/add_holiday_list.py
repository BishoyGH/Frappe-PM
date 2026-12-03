import frappe


def execute():
    frappe.reload_doc("frappe_pm", "doctype", "pm_holiday")
    frappe.reload_doc("frappe_pm", "doctype", "pm_holiday_list")
    frappe.reload_doc("frappe_pm", "doctype", "pm_settings")
    # the setting used to point at an ERPNext "Holiday List" that may not exist on this site
    current = frappe.db.get_single_value("PM Settings", "holiday_list")
    if current and not frappe.db.exists("PM Holiday List", current):
        frappe.db.set_single_value("PM Settings", "holiday_list", None)
