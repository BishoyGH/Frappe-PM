frappe.query_reports["PM Time Summary"] = {
	filters: [
		{ fieldname: "group_by", label: __("Group By"), fieldtype: "Select", options: "Project\nUser", default: "Project" },
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" },
		{ fieldname: "user", label: __("User"), fieldtype: "Link", options: "User" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
	],
};
