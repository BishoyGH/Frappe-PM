frappe.query_reports["Agile Created vs Resolved"] = {
	filters: [
		{fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project", reqd: 0},
		{fieldname: "from_date", label: __("From"), fieldtype: "Date", reqd: 0},
		{fieldname: "to_date", label: __("To"), fieldtype: "Date", reqd: 0},
	],
};
