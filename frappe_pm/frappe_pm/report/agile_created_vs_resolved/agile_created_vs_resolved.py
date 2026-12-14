from frappe_pm.agile_reports import created_vs_resolved as _r


def execute(filters=None):
    return _r(filters)
