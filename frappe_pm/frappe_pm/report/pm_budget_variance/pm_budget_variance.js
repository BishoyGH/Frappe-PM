frappe.query_reports["PM Budget Variance"] = {
	filters: [
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "PM Project" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nDraft\nPending Approval\nApproved",
		},
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "health" && data) {
			const color = { "Over budget": "red", "At risk": "orange", "On track": "green" }[data.health];
			if (color) value = `<span class="indicator-pill ${color}">${data.health}</span>`;
		}
		return value;
	},
};
