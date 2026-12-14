frappe.pages["agile-search"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Search issues"), single_column: true });
	const api = "frappe_pm.search.";
	const esc = frappe.utils.escape_html;
	const opts = frappe.route_options || {};
	const $saved = $('<div class="agile-saved" style="margin-bottom:12px;display:flex;gap:8px;flex-wrap:wrap"></div>').appendTo(page.main);
	const $body = $('<div class="agile-search"></div>').appendTo(page.main);
	const f = {};
	const add = (fieldname, label, fieldtype, options) =>
		(f[fieldname] = page.add_field({ fieldname, label, fieldtype, options, change: () => load() }));
	add("text", __("Search"), "Data");
	add("project", __("Project"), "Link", "Project");
	add("sprint", __("Sprint"), "Link", "Agile Sprint");
	add("epic", __("Epic"), "Link", "Agile Epic");
	add("issue_type", __("Type"), "Select", "\nTask\nStory\nBug\nEpic");
	add("status", __("Status"), "Select", "\nOpen\nWorking\nPending Review\nCompleted\nCancelled");
	add("assignee", __("Assignee"), "Link", "User");
	let preset = null;
	const vals = () => {
		const o = { preset };
		["project", "sprint", "epic", "issue_type", "status", "assignee"].forEach((k) => (o[k] = f[k].get_value() || null));
		return o;
	};
	const setVals = (o) => {
		preset = o.preset || null;
		["text", "project", "sprint", "epic", "issue_type", "status", "assignee"].forEach((k) => f[k].set_value(o[k] || ""));
		load();
	};
	[["my_open", __("My open issues")], ["recent", __("Recently created")], ["unassigned", __("Unassigned")]].forEach(([key, label]) =>
		page.add_inner_button(label, () => setVals({ preset: key }), __("Presets"))
	);
	page.set_primary_action(__("Save filter"), () =>
		frappe.prompt({ fieldname: "name", label: __("Name"), fieldtype: "Data", reqd: 1 }, (v) =>
			frappe.call({ method: api + "save_filter", args: { name: v.name, filters: vals() } }).then(loadSaved), __("Save filter"))
	);

	function loadSaved() {
		frappe.call({ method: api + "get_saved" }).then((r) => {
			$saved.html((r.message || []).map((s) => `<span class="indicator-pill blue" data-f="${esc(s.name)}" style="cursor:pointer">${esc(s.filter_name.replace("agile:", ""))}
				<a class="del" data-f="${esc(s.name)}" style="margin-left:6px">&times;</a></span>`).join(""));
			$saved.find("[data-f]").on("click", function (e) {
				const name = $(this).data("f");
				if ($(e.target).hasClass("del")) {
					return frappe.call({ method: api + "delete_filter", args: { name } }).then(loadSaved);
				}
				const s = r.message.find((x) => x.name === name);
				setVals(JSON.parse(s.filters || "{}"));
			});
		});
	}

	function load() {
		frappe.call({ method: api + "search", args: { filters: vals(), text: f.text.get_value() || null } }).then((r) => render(r.message || []));
	}

	function render(rows) {
		if (!rows.length) return $body.html(`<div class="text-muted" style="padding:40px">${__("No issues match. Clear a filter or try another search.")}</div>`);
		$body.html(`<table class="table table-bordered"><thead><tr><th>${__("Key")}</th><th>${__("Summary")}</th><th>${__("Type")}</th><th>${__("Status")}</th><th>${__("Assignee")}</th></tr></thead><tbody>${rows.map((t) => `<tr>
			<td><a href="/app/agile-issue/${esc(t.name)}">${esc(t.name)}</a></td><td>${esc(t.subject)}</td><td>${esc(t.pm_issue_type || "")}</td>
			<td>${esc(t.status)}</td><td>${t.assignees.map(esc).join(", ")}</td></tr>`).join("")}</tbody></table>`);
	}

	loadSaved();
	setVals(Object.keys(opts).length ? opts : { preset: "recent" });
};
