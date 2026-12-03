frappe.listview_settings["PM Project"] = {
	add_fields: ["status", "health", "is_archived"],
	get_indicator(doc) {
		if (doc.is_archived) return [__("Archived"), "gray", "is_archived,=,1"];
		const colors = { Planning: "orange", Active: "blue", "On Hold": "yellow", Completed: "green", Cancelled: "gray" };
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
