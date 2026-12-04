frappe.ui.form.on("PM Invoice", {
	refresh(frm) {
		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Get Billable Time"), () => frm.trigger("fetch_time")).addClass("btn-primary");
			frm.add_custom_button(__("Issue Invoice"), () => frm.set_value("status", "Issued").then(() => frm.save()), __("Status"));
		} else if (frm.doc.status === "Issued") {
			frm.add_custom_button(__("Mark as Paid"), () => frm.set_value("status", "Paid").then(() => frm.save()), __("Status"));
		}
		if (["Draft", "Issued"].includes(frm.doc.status) && !frm.is_new()) {
			frm.add_custom_button(__("Cancel Invoice"), () => frm.set_value("status", "Cancelled").then(() => frm.save()), __("Status"));
		}
		if (frm.doc.status === "Paid") frm.dashboard.set_headline_alert(__("Paid"), "green");
	},
	fetch_time(frm) {
		if (!frm.doc.project || !frm.doc.from_date || !frm.doc.to_date) {
			frappe.msgprint(__("Set the project and date range first."));
			return;
		}
		frappe.xcall("frappe_pm.frappe_pm.doctype.pm_invoice.pm_invoice.get_billable_time", {
			project: frm.doc.project, from_date: frm.doc.from_date, to_date: frm.doc.to_date,
		}).then((rows) => {
			frm.clear_table("items");
			rows.forEach((r) => frm.add_child("items", r));
			frm.refresh_field("items");
			frappe.show_alert({ message: __("{0} time entries added", [rows.length]), indicator: "green" });
		});
	},
});
