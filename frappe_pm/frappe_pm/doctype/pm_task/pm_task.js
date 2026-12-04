frappe.ui.form.on("PM Task", {
	status(frm) {
		if (frm.is_new() || !["Open", "In Progress"].includes(frm.__last_saved_status === undefined ? "" : frm.doc.status)) return;
		if (["Completed", "Cancelled"].includes(frm.__last_saved_status) && !frm.doc.reopen_reason) {
			frm.scroll_to_field("reopen_reason");
			frappe.show_alert({ message: __("Enter a Reopen Reason before saving"), indicator: "orange" });
		}
	},
	onload_post_render(frm) {
		frm.__last_saved_status = frm.doc.status;
	},
	after_save(frm) {
		frm.__last_saved_status = frm.doc.status;
	},
	refresh(frm) {
		if (frm.is_new()) return;
		const priority = frm.doc.priority;
		const colors = { Low: "gray", Medium: "blue", High: "orange", Urgent: "red" };
		if (priority) frm.page.set_indicator(__("{0} priority", [__(priority)]), colors[priority] || "gray");
		frappe.call("frappe_pm.frappe_pm.doctype.pm_task.pm_task.blocking_info", { task: frm.doc.name }).then((r) => {
			const { blocked_by, blocking } = r.message;
			const link = (t) => `<a href="/app/pm-task/${t.name}">${frappe.utils.escape_html(t.subject)}</a>`;
			const parts = [];
			if (blocked_by.length) parts.push(__("Blocked by: {0}", [blocked_by.map(link).join(", ")]));
			if (blocking.length) parts.push(__("Blocking: {0}", [blocking.map(link).join(", ")]));
			if (parts.length) frm.set_intro(parts.join("<br>"), blocked_by.length ? "red" : "orange");
		});
		frm.add_custom_button(__("Move to Project"), () => {
			frappe.prompt(
				{ fieldname: "project", fieldtype: "Link", options: "PM Project", label: __("Project"), reqd: 1 },
				(v) =>
					frappe
						.call("frappe_pm.frappe_pm.doctype.pm_task.pm_task.move_to_project", { task: frm.doc.name, project: v.project })
						.then((r) => {
							frappe.show_alert({ message: __("Moved {0} task(s) to {1}", [r.message.moved, v.project]), indicator: "green" });
							frm.reload_doc();
						}),
				__("Move Task to Project"),
				__("Move")
			);
		}, __("Menu"));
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
