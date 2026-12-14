frappe.query_reports["Agile Workload"] = {
	filters: [
		{fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project", reqd: 0},
		{fieldname: "sprint", label: __("Sprint"), fieldtype: "Link", options: "Agile Sprint", reqd: 0},
	],
};
