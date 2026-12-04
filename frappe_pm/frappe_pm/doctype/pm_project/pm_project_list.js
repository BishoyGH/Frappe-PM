frappe.listview_settings["PM Project"] = {
	add_fields: ["status", "health", "is_archived"],
	get_indicator(doc) {
		if (doc.is_archived) return [__("Archived"), "gray", "is_archived,=,1"];
		const colors = { Planning: "orange", Active: "blue", "On Hold": "yellow", Completed: "green", Cancelled: "gray" };
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
	onload(listview) {
		listview.page.add_inner_button(__("My Favourites"), () =>
			frappe.xcall("frappe_pm.frappe_pm.doctype.pm_project.pm_project.my_favourites").then((favs) => {
				if (!favs.length) return frappe.show_alert({ message: __("No favourites yet. Open a project and star it."), indicator: "orange" });
				listview.filter_area.clear().then(() => listview.filter_area.add([["PM Project", "name", "in", favs]]));
			})
		);
	},
};
