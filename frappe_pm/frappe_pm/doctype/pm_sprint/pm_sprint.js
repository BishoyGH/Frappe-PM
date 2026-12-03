frappe.ui.form.on("PM Sprint", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status === "Planned") {
			frm.add_custom_button(__("Start Sprint"), () => {
				frappe.call({
					method: "frappe_pm.api.start_sprint",
					args: { sprint: frm.doc.name },
					freeze: true,
				}).then(() => frm.reload_doc());
			}).addClass("btn-primary");
		}
		if (frm.doc.status === "Active") {
			frm.add_custom_button(__("Complete Sprint"), () => {
				frappe.prompt(
					{
						fieldname: "carry_over_to",
						label: __("Carry unfinished tasks to"),
						fieldtype: "Link",
						options: "PM Sprint",
						description: __("Leave empty to move them back to the backlog"),
						get_query: () => ({
							filters: { project: frm.doc.project, status: "Planned" },
						}),
					},
					(values) =>
						frappe
							.call({
								method: "frappe_pm.api.complete_sprint",
								args: { sprint: frm.doc.name, carry_over_to: values.carry_over_to },
								freeze: true,
							})
							.then((r) => {
								frappe.show_alert({
									message: __("{0} tasks carried over", [r.message.carried_over]),
									indicator: "green",
								});
								frm.reload_doc();
							}),
					__("Complete Sprint"),
					__("Complete")
				);
			});
		}
		frm.add_custom_button(__("Kanban Board"), () =>
			frappe.set_route("List", "PM Task", "Kanban", { sprint: frm.doc.name })
		, __("View"));
		frm.add_custom_button(__("Gantt"), () =>
			frappe.set_route("List", "PM Task", "Gantt", { sprint: frm.doc.name })
		, __("View"));
	},
});
