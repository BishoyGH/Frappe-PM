frappe.ui.form.on("PM Expense Claim", {
	refresh(frm) {
		if (frm.is_new()) return;
		frappe.xcall("frappe_pm.erpnext.get_status").then((st) => {
			if (!st.enabled) return;
			if (frm.doc.purchase_invoice) {
				frm.add_custom_button(__("Open Purchase Invoice"), () => frappe.set_route("Form", "Purchase Invoice", frm.doc.purchase_invoice), __("ERPNext"));
			} else if (frm.doc.status === "Approved") {
				frm.add_custom_button(__("Create ERPNext Purchase Invoice"), () =>
					frappe.xcall("frappe_pm.erpnext.create_purchase_invoice", { expense: frm.doc.name }).then((name) => {
						frappe.show_alert({ message: __("Created Purchase Invoice {0}", [name]), indicator: "green" });
						frm.reload_doc();
					}), __("ERPNext"));
			}
		}).catch(() => {});
	},
});
