frappe.query_reports["PM Board Swimlanes"] = {
	filters: [
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" },
		{
			fieldname: "group_by",
			label: __("Swimlanes"),
			fieldtype: "Select",
			options: "Assignee\nEpic\nPriority",
			default: "Assignee",
		},
	],
};
