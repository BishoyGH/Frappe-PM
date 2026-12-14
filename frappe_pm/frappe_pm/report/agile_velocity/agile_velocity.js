frappe.query_reports["Agile Velocity"] = {
	filters: [
		{fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project", reqd: 1},
	],
};
