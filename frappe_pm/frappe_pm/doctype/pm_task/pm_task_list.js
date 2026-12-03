frappe.listview_settings["PM Task"] = {
	add_fields: ["status", "priority", "due_date", "is_overdue"],
	get_indicator(doc) {
		const colors = {
			Backlog: "gray",
			Open: "orange",
			"In Progress": "blue",
			"In Review": "purple",
			Blocked: "red",
			Completed: "green",
			Cancelled: "gray",
		};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
	// Gantt view uses start_date / due_date; colour bars by priority.
	gantt: {
		field_map: {
			start: "start_date",
			end: "due_date",
			name: "name",
			id: "name",
			title: "subject",
			progress: "progress",
			dependencies: "depends_on",
		},
		get_bar_class(task) {
			return "bar-" + (task.priority || "medium").toLowerCase();
		},
	},
};
