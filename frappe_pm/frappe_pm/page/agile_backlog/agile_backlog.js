frappe.pages["agile-backlog"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Backlog"), single_column: true });
	const api = "frappe_pm.backlog.";
	let project = frappe.route_options && frappe.route_options.project;
	const $body = $('<div class="agile-backlog"></div>').appendTo(page.main);

	const field = page.add_field({
		fieldname: "project",
		label: __("Project"),
		fieldtype: "Link",
		options: "Project",
		default: project,
		change: () => {
			project = field.get_value();
			load();
		},
	});
	page.add_inner_button(__("Search issues"), () => { frappe.route_options = { project }; frappe.set_route("agile-search"); });
	page.add_inner_button(__("Create"), () => frappe_pm.quick_create({ project, on_create: load }));
	page.set_primary_action(__("New Sprint"), () => project && frappe.new_doc("Agile Sprint", { project }), "add");

	const call = (m, args) => frappe.call({ method: api + m, args }).then((r) => r.message);
	const pts = (n) => `<span class="indicator-pill gray">${flt(n)} ${__("pts")}</span>`;
	const row = (t) => `<div class="list-row" data-task="${frappe.utils.escape_html(t.name)}" style="cursor:grab;display:flex;gap:12px;padding:8px 12px;border-bottom:1px solid var(--border-color)">
		<span class="text-muted">${t.name}</span><a href="/app/agile-issue/${t.name}" style="flex:1">${frappe.utils.escape_html(t.subject)}</a>
		<span class="text-muted">${t.pm_issue_type || ""}</span>${t.pm_story_points ? pts(t.pm_story_points) : ""}</div>`;

	function section(id, title, points, tasks, actions) {
		return `<div class="frappe-card" style="margin-bottom:16px"><div style="display:flex;gap:12px;align-items:center;padding:12px">
			<h5 style="margin:0;flex:1">${title}</h5>${pts(points)}${actions || ""}</div>
			<div class="agile-list" data-sprint="${id}" style="min-height:40px">${tasks.map(row).join("") ||
				`<div class="text-muted" style="padding:12px">${__("Drag tasks here")}</div>`}</div></div>`;
	}

	function load() {
		if (!project) return $body.html(`<div class="text-muted" style="padding:40px">${__("Choose a project to plan its backlog.")}</div>`);
		call("get_planning_data", { project }).then((d) => {
			const html = d.sprints.map((s) => {
				const btn = s.status === "Planned"
					? `<button class="btn btn-xs btn-default" data-start="${s.name}">${__("Start")}</button>`
					: `<button class="btn btn-xs btn-primary" data-complete="${s.name}">${__("Complete")}</button>`;
				return section(s.name, `${frappe.utils.escape_html(s.sprint_name || s.name)} <span class="text-muted small">${s.status}</span>`, s.points, s.tasks, btn);
			});
			html.push(section("", __("Backlog"), d.backlog_points, d.backlog));
			$body.html(html.join(""));
			bind(d);
		});
	}

	function bind(d) {
		$body.find("[data-start]").on("click", (e) =>
			call("start_sprint", { sprint: $(e.currentTarget).data("start") }).then(load));
		$body.find("[data-complete]").on("click", (e) => {
			const sprint = $(e.currentTarget).data("complete");
			const next = d.sprints.filter((s) => s.name !== sprint && s.status === "Planned").map((s) => s.name);
			frappe.prompt(
				{ fieldname: "move_to", label: __("Move unfinished tasks to"), fieldtype: "Select", options: ["", ...next].join("\n"), description: __("Leave empty for Backlog") },
				(v) => call("complete_sprint", { sprint, move_to: v.move_to }).then(load),
				__("Complete sprint"), __("Complete"));
		});
		$body.find(".agile-list").each(function () {
			new Sortable(this, {
				group: "agile", animation: 120,
				onEnd: (ev) => {
					const before = $(ev.item).next("[data-task]").data("task") || null;
					call("move_task", { task: $(ev.item).data("task"), sprint: $(ev.to).data("sprint") || null, before }).then(load);
				},
			});
		});
	}
	load();
};
