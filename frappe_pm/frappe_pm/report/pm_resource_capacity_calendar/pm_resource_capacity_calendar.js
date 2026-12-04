frappe.query_reports["PM Resource Capacity Calendar"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), 55) },
		{ fieldname: "team", label: __("Team"), fieldtype: "Link", options: "PM Team" },
	],
	// Heatmap: green free, amber nearly full, red over-allocated
	formatter(value, row, column, data, default_formatter) {
		let out = default_formatter(value, row, column, data);
		if (column.fieldname && /^w\d+$/.test(column.fieldname)) {
			const v = flt(data && data[column.fieldname]);
			const c = v > 100 ? "var(--red-600)" : v >= 80 ? "var(--orange-600)" : v > 0 ? "var(--green-600)" : "var(--text-muted)";
			out = `<span style="color:${c};font-weight:600">${out}</span>`;
		}
		return out;
	},
};
