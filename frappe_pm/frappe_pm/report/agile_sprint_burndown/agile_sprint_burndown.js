frappe.query_reports["Agile Sprint Burndown"] = {
	filters: [
		{fieldname: "sprint", label: __("Sprint"), fieldtype: "Link", options: "Agile Sprint", reqd: 1},
	],
};
