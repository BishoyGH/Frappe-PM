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
        "route": "/app/projects",
    }
]

app_include_js = "/assets/frappe_pm/js/quick_create.js"
after_install = "frappe_pm.install.after_install"
