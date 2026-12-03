frappe.ui.form.on("PM Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Install Default Templates"), () => {
			frappe.call({
				method: "frappe_pm.api.install_default_templates",
				freeze: true,
				callback: (r) => {
					const n = (r.message && r.message.created.length) || 0;
					frappe.show_alert({
						message: n ? __("{0} templates created", [n]) : __("Default templates already installed"),
						indicator: "green",
					});
				},
			});
		}, __("Setup"));
	},
});
