frappe.query_reports["PM Hours Variance"] = {
	filters: [{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" }],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "variance" && data && data.variance > 0) {
			value = `<span style="color: var(--red-500)">${value}</span>`;
		}
		return value;
	},
};
