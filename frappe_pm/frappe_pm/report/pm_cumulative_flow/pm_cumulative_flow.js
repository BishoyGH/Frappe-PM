frappe.query_reports["PM Cumulative Flow"] = {
	filters: [
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" },
		{ fieldname: "days", label: __("Days"), fieldtype: "Int", default: 30 },
	],
};
