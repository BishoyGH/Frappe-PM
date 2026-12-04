frappe.query_reports["PM Roadmap"] = {
	filters: [
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" },
		{
			fieldname: "group_by",
			label: __("Group By"),
			fieldtype: "Select",
			options: "Epic\nRelease",
			default: "Epic",
		},
	],
};
