frappe.query_reports["PM Cycle Time"] = {
	filters: [
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" },
		{ fieldname: "days", label: __("Completed In Last (Days)"), fieldtype: "Int", default: 90 },
	],
};
