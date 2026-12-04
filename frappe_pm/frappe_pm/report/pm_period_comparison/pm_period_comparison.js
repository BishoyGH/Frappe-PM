frappe.query_reports["PM Period Comparison"] = {
	filters: [
		{
			fieldname: "period",
			label: __("Period"),
			fieldtype: "Select",
			options: "Last 7 days\nLast 30 days\nLast 90 days",
			default: "Last 30 days",
		},
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" },
	],
};
