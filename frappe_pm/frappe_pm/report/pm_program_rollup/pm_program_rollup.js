frappe.query_reports["PM Program Rollup"] = {
	filters: [{ fieldname: "program", label: __("Program"), fieldtype: "Link", options: "PM Project" }],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "health" && data && data.health) {
			const color = { Red: "red", Amber: "orange", Green: "green" }[data.health];
			if (color) value = `<span class="indicator-pill ${color}">${data.health}</span>`;
		}
		return value;
	},
};
