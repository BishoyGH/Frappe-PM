frappe.ui.form.on("PM Project", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.is_archived) {
			frm.dashboard.set_headline_alert(__("This project is archived and hidden from the client portal."), "orange");
			frm.add_custom_button(__("Restore"), () => frm.trigger("toggle_archive")).addClass("btn-primary");
		} else if (frm.perm[0] && frm.perm[0].write) {
			frm.add_custom_button(__("Archive"), () => {
				frappe.confirm(__("Archive this project? It will be hidden from lists and the client portal."), () =>
					frm.trigger("toggle_archive")
				);
			});
		}
		frm.trigger("render_activity");
	},
	toggle_archive(frm) {
		const method = frm.doc.is_archived ? "restore" : "archive";
		frappe.call({ doc: frm.doc, method, freeze: true }).then(() => frm.reload_doc());
	},
	render_activity(frm) {
		frappe
			.call({ method: "frappe_pm.api.project_activity", args: { project: frm.doc.name, limit: 15 } })
			.then(({ message }) => {
				const rows = message || [];
				const esc = frappe.utils.escape_html;
				const body = rows.length
					? rows
							.map(
								(r) => `<div class="pm-activity-row" style="display:flex;gap:10px;padding:8px 0;border-bottom:1px solid var(--border-color)">
									<span class="avatar avatar-small">${frappe.avatar(r.user, "avatar-small")}</span>
									<div style="flex:1"><div class="text-sm"><b>${esc(frappe.user.full_name(r.user))}</b> ${esc(r.text)}
									${r.doctype === "PM Task" && r.title ? `<a href="/app/pm-task/${encodeURIComponent(r.docname)}">${esc(r.title)}</a>` : ""}</div>
									${r.comment ? `<div class="text-muted text-sm">“${esc(r.comment)}”</div>` : ""}
									<div class="text-muted text-xs">${frappe.datetime.prettyDate(r.when, true)}</div></div></div>`
							)
							.join("")
					: `<div class="text-muted">${__("No activity yet")}</div>`;
				frm.dashboard.add_section(`<div class="pm-activity-feed">${body}</div>`, __("Activity"));
				frm.dashboard.show();
			});
	},
});
