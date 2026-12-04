frappe.query_reports["PM Sprint Burnup"] = {
	filters: [{ fieldname: "sprint", label: __("Sprint"), fieldtype: "Link", options: "PM Sprint", reqd: 1 }],
};
