frappe.query_reports["PM Resource Availability"] = {
	filters: [
		{ fieldname: "skill", label: __("Skill"), fieldtype: "Link", options: "PM Skill" },
		{ fieldname: "min_proficiency", label: __("Min Proficiency"), fieldtype: "Select", options: "Beginner\nIntermediate\nAdvanced\nExpert", default: "Beginner" },
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), 27) },
	],
};
