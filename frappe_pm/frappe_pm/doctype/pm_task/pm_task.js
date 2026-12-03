frappe.ui.form.on("PM Task", {
	refresh(frm) {
		if (frm.is_new()) return;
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
