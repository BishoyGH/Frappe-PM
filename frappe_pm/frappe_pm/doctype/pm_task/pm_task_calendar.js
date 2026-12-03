// Enables the Gantt (and Calendar) view for PM Task.
frappe.views.calendar["PM Task"] = {
	field_map: {
		start: "start_date",
		end: "due_date",
		id: "name",
		title: "subject",
		allDay: "allDay",
		progress: "progress",
	},
	gantt: true,
	filters: [{ fieldtype: "Link", fieldname: "project", options: "PM Project", label: __("Project") }],
	get_events_method: "frappe.desk.calendar.get_events",
};
