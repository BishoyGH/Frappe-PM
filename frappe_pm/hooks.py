app_name = "frappe_pm"
app_title = "Frappe PM"
app_publisher = "Frappe PM Contributors"
app_description = "Project management for Frappe"
app_email = "noreply@example.com"
app_license = "MIT"

add_to_apps_screen = [
    {
        "name": "frappe_pm",
        "logo": "/assets/frappe_pm/images/logo.svg",
        "title": "Frappe PM",
        "route": "/app/frappe-pm",
    }
]

app_include_js = "/assets/frappe_pm/js/quick_create.js"
after_install = "frappe_pm.install.after_install"

fixtures = [
    {
        "dt": "Role",
        "filters": [["name", "in", ["PM Admin", "Project Manager", "Team Member", "PM Viewer", "PM Client"]]],
    }
]

doctype_js = {}

website_route_rules = [
    {"from_route": "/pm-projects", "to_route": "pm_projects"},
]

portal_menu_items = [
    {"title": "My Projects", "route": "/pm-projects", "reference_doctype": "", "role": "PM Client"},
]

_LINKED = [
    "PM Task",
    "PM Sprint",
    "PM Milestone",
    "PM Epic",
    "PM Release",
    "PM Issue",
    "PM Risk",
    "PM Change Request",
    "PM Decision",
    "PM Baseline",
    "PM Stakeholder",
    "PM Status Update",
    "PM Meeting Note",
    "PM Retrospective",
    "PM Announcement",
    "PM Project Budget",
    "PM Expense Claim",
    "PM Invoice",
    "PM Resource Allocation",
]
permission_query_conditions = {
    "PM Project": "frappe_pm.permissions.project_query",
    "PM Notification Preference": "frappe_pm.permissions.preference_query",
    **{dt: "frappe_pm.permissions.query_" + dt.lower().replace(" ", "_") for dt in _LINKED},
}
has_permission = {
    "PM Project": "frappe_pm.permissions.has_project_permission",
    "PM Notification Preference": "frappe_pm.permissions.has_preference_permission",
    **{dt: "frappe_pm.permissions.perm_" + dt.lower().replace(" ", "_") for dt in _LINKED},
}

scheduler_events = {
    "daily": ["frappe_pm.tasks.daily"],
}

doc_events = {
    "PM Task": {
        "after_insert": "frappe_pm.automation.on_task_created",
        "on_update": [
            "frappe_pm.automation.on_task_update",
            "frappe_pm.notifications.on_task_update",
        ],
    },
    "Comment": {"after_insert": "frappe_pm.notifications.on_comment"},
    "PM Milestone": {"on_update": "frappe_pm.portal.on_milestone_update"},
    "File": {"on_update": "frappe_pm.portal.on_file_update"},
    "ToDo": {
        "on_update": "frappe_pm.notifications.on_assignment",
    },
    "Notification Log": {
        "before_insert": "frappe_pm.notifications.native_log_prepare",
        "after_insert": "frappe_pm.notifications.native_log_followup",
    },
}
