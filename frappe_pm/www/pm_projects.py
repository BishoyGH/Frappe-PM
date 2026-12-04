import frappe

from frappe_pm.portal import client_projects, my_notifications, project_detail

no_cache = 1


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.throw(frappe._("Please log in to view your projects"), frappe.PermissionError)
    context.title = frappe._("My Projects")
    name = frappe.form_dict.get("name")
    context.project = project_detail(name) if name else None
    context.projects = [] if name else client_projects()
    context.notifications = my_notifications()
