frappe.query_reports["PM Sprint Burndown"] = {
	filters: [
		{
			fieldname: "sprint",
			label: __("Sprint"),
			fieldtype: "Link",
			options: "PM Sprint",
			reqd: 1,
		},
	],
};
