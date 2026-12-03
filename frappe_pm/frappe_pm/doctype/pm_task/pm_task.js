frappe.ui.form.on("PM Task", {
	refresh(frm) {
		if (frm.is_new()) return;
		const priority = frm.doc.priority;
		const colors = { Low: "gray", Medium: "blue", High: "orange", Urgent: "red" };
		if (priority) frm.page.set_indicator(__("{0} priority", [__(priority)]), colors[priority] || "gray");
		frappe.call("frappe_pm.notifications.watching", { doctype: frm.doctype, name: frm.doc.name }).then((r) => {
			const watching = r.message;
			frm.add_custom_button(watching ? __("Watching") : __("Watch"), () => {
				const method = watching ? "unwatch" : "watch";
				frappe.call(`frappe_pm.notifications.${method}`, { doctype: frm.doctype, name: frm.doc.name }).then(() => {
					frappe.show_alert({
						message: watching ? __("You stopped watching this task") : __("You will be notified about changes to this task"),
						indicator: watching ? "gray" : "green",
					});
					frm.trigger("refresh");
				});
			}).addClass(watching ? "btn-default" : "btn-primary-light");
		});
		frm.add_custom_button(__("Notification Preferences"), () => {
			frappe.call("frappe_pm.notifications.my_preferences").then((r) => frappe.set_route("Form", "PM Notification Preference", r.message));
		}, __("Menu"));
		frappe.call("frappe_pm.api.running_timer").then((r) => {
			const running = r.message;
			if (running && running.task === frm.doc.name) {
				frm.add_custom_button(__("Stop Timer"), () => {
					frappe.call("frappe_pm.api.stop_timer").then((res) => {
						frappe.show_alert({
							message: __("Time logged in {0}", [res.message]),
							indicator: "green",
						});
						frm.reload_doc();
					});
				}).addClass("btn-danger");
				frm.dashboard.set_headline(__("Timer running since {0}", [running.start]));
			} else {
				frm.add_custom_button(__("Start Timer"), () => {
					frappe.call("frappe_pm.api.start_timer", { task: frm.doc.name }).then(() => {
						frappe.show_alert({ message: __("Timer started"), indicator: "blue" });
						frm.trigger("refresh");
					});
				}).addClass("btn-primary");
			}
		});
	},
});
