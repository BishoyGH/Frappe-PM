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
		frm.trigger("render_favourite");
		frm.trigger("render_hierarchy");
		frm.trigger("render_rollup");
		frm.add_custom_button(__("Clone Project"), () => frm.trigger("clone_dialog"), __("Actions"));
		frm.add_custom_button(__("Invoice Billable Time"), () => frm.trigger("invoice_dialog"), __("Actions"));
		frm.trigger("render_activity");
		frappe.xcall("frappe_pm.erpnext.get_status").then((st) => {
			if (!st.enabled) return;
			frm.add_custom_button(__("Pick ERPNext Customer"), () => frm.trigger("erpnext_customer_dialog"), __("ERPNext"));
		}).catch(() => {});
	},
	erpnext_customer_dialog(frm) {
		const d = new frappe.ui.Dialog({
			title: __("Pick ERPNext Customer"),
			fields: [{
				fieldname: "customer", label: __("Customer"), fieldtype: "Autocomplete", reqd: 1,
				options: [],
			}],
			primary_action_label: __("Set Customer"),
			primary_action: (v) => frm.set_value("customer", v.customer).then(() => { d.hide(); frm.save(); }),
		});
		const load = (txt) => frappe.xcall("frappe_pm.erpnext.list_customers", { txt }).then((rows) => {
			d.fields_dict.customer.set_data(rows.map((r) => ({ label: r.customer_name, value: r.name })));
		});
		d.show();
		load("");
		d.fields_dict.customer.$input.on("input", frappe.utils.debounce((e) => load(e.target.value), 300));
	},
	invoice_dialog(frm) {
		frappe.prompt(
			[
				{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date", reqd: 1, default: frappe.datetime.month_start() },
				{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", reqd: 1, default: frappe.datetime.get_today() },
			],
			(v) =>
				frappe
					.xcall("frappe_pm.frappe_pm.doctype.pm_invoice.pm_invoice.create_invoice", { project: frm.doc.name, ...v })
					.then((name) => frappe.set_route("Form", "PM Invoice", name)),
			__("Invoice Billable Time"),
			__("Create Draft Invoice")
		);
	},
	render_favourite(frm) {
		frappe.xcall("frappe_pm.frappe_pm.doctype.pm_project.pm_project.my_favourites").then((favs) => {
			const on = favs.includes(frm.doc.name);
			frm.add_custom_button(on ? __("★ Favourite") : __("☆ Add to Favourites"), () =>
				frappe.xcall("frappe_pm.frappe_pm.doctype.pm_project.pm_project.toggle_favourite", { project: frm.doc.name }).then((state) => {
					frappe.show_alert({ message: state ? __("Added to favourites") : __("Removed from favourites"), indicator: "green" });
					frm.reload_doc();
				})
			);
		});
	},
	render_rollup(frm) {
		frappe.xcall("frappe_pm.frappe_pm.doctype.pm_project.pm_project.program_rollup", { project: frm.doc.name }).then((r) => {
			if (!r.projects) return;
			const fmt = (v) => frappe.format(v, { fieldtype: "Currency", options: frm.doc.currency });
			const cell = (label, value, sub) => `<div class="col-sm-3" style="margin-bottom:8px"><div class="text-muted small">${label}</div><div class="h4" style="margin:2px 0">${value}</div><div class="text-muted small">${sub || "&nbsp;"}</div></div>`;
			const bar = `<div class="progress" style="height:6px;margin:0 0 12px"><div class="progress-bar bg-success" style="width:${r.percent_complete}%"></div></div>`;
			const html = bar + `<div class="row">` +
				cell(__("Progress"), `${r.percent_complete}%`, __("{0} of {1} tasks done", [r.completed_tasks, r.total_tasks])) +
				cell(__("Hours"), `${flt(r.actual_hours).toFixed(1)}`, __("of {0} estimated", [flt(r.estimated_hours).toFixed(1)])) +
				cell(__("Budget"), fmt(r.budget), r.budget_used_pct == null ? "" : __("{0}% used", [r.budget_used_pct])) +
				cell(__("Actual Cost"), fmt(r.actual_cost), __("{0} sub-projects", [r.projects])) + `</div>`;
			frm.dashboard.add_section(html, __("Program Rollup"));
			frm.dashboard.show();
		});
	},
	render_hierarchy(frm) {
		frappe.db.get_list("PM Project", { filters: { parent_project: frm.doc.name }, fields: ["name", "project_name", "status"] }).then((kids) => {
			if (!kids.length) return;
			const esc = frappe.utils.escape_html;
			const rows = kids
				.map((k) => `<a class="btn btn-xs btn-default" style="margin:0 6px 6px 0" href="/app/pm-project/${encodeURIComponent(k.name)}">${esc(k.project_name)} <span class="text-muted">· ${esc(__(k.status))}</span></a>`)
				.join("");
			frm.dashboard.add_section(`<div>${rows}</div>`, __("Sub-projects"));
			frm.dashboard.show();
		});
	},
	clone_dialog(frm) {
		const d = new frappe.ui.Dialog({
			title: __("Clone Project"),
			fields: [
				{ fieldname: "project_name", label: __("New Project Name"), fieldtype: "Data", reqd: 1, default: __("{0} (Copy)", [frm.doc.project_name]) },
				{ fieldname: "start_date", label: __("New Start Date"), fieldtype: "Date", reqd: 1, default: frappe.datetime.get_today(), description: __("All task, phase and project dates shift by the same amount") },
				{ fieldname: "include_tasks", label: __("Include Tasks"), fieldtype: "Check", default: 1 },
				{ fieldname: "include_members", label: __("Include Members"), fieldtype: "Check", default: 1 },
			],
			primary_action_label: __("Clone"),
			primary_action(values) {
				frappe.xcall("frappe_pm.frappe_pm.doctype.pm_project.pm_project.clone_project", { project: frm.doc.name, ...values }).then((name) => {
					d.hide();
					frappe.set_route("Form", "PM Project", name);
				});
			},
		});
		d.show();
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
