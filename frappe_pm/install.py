from frappe_pm.native import create_native_fields


def after_install():
    create_native_fields()
