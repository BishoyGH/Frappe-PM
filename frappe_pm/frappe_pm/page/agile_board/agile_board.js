frappe.pages["agile-board"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Board"), single_column: true });
	const api = "frappe_pm.board.";
	const esc = frappe.utils.escape_html;
	let project = frappe.route_options && frappe.route_options.project;
	const $body = $('<div class="agile-board"></div>').appendTo(page.main);
	const f = {};
	const add = (fieldname, label, fieldtype, options) =>
		(f[fieldname] = page.add_field({ fieldname, label, fieldtype, options, change: () => load(fieldname === "project") }));
	add("project", __("Project"), "Link", "Project");
	if (project) f.project.set_value(project);
	add("sprint", __("Sprint"), "Select");
	add("assignee", __("Assignee"), "Link", "User");
	add("epic", __("Epic"), "Link", "Agile Epic");
	page.add_inner_button(__("Search issues"), () => { frappe.route_options = { project: f.project.get_value() }; frappe.set_route("agile-search"); });
	page.set_primary_action(__("Create"), () => frappe_pm.quick_create({ project: f.project.get_value(), sprint: f.sprint.get_value() !== "all" ? f.sprint.get_value() : null, on_create: () => load() }), "add");
	add("issue_type", __("Type"), "Select", "\nTask\nStory\nBug\nEpic");

	function load(projectChanged) {
		project = f.project.get_value();
		if (!project) return $body.html(`<div class="text-muted" style="padding:40px">${__("Choose a project to see its board.")}</div>`);
		frappe.call({
			method: api + "get_board",
			args: {
				project,
				sprint: projectChanged ? null : f.sprint.get_value() || null,
				assignee: f.assignee.get_value() || null,
				epic: f.epic.get_value() || null,
				issue_type: f.issue_type.get_value() || null,
			},
		}).then((r) => render(r.message));
	}

	const card = (t) => `<div class="frappe-card" data-task="${esc(t.name)}" style="padding:10px;margin-bottom:8px;cursor:grab">
		<a href="/app/agile-issue/${esc(t.name)}">${esc(t.subject)}</a>
		<div class="text-muted small" style="margin-top:6px;display:flex;gap:8px">
			<span>${esc(t.name)}</span><span>${esc(t.pm_issue_type || "")}</span>
			${t.pm_story_points ? `<span class="indicator-pill gray">${flt(t.pm_story_points)}</span>` : ""}
			<span style="margin-left:auto">${t.assignees.map(esc).join(", ")}</span></div></div>`;

	function render(d) {
		const opts = ["all", ...d.sprints.map((s) => s.name)];
		f.sprint.df.options = opts.join("\n");
		f.sprint.refresh();
		f.sprint.set_value(d.sprint, true);
		$body.html(`<div style="display:flex;gap:12px;align-items:flex-start">${d.columns.map((c) => `
			<div style="flex:1;min-width:220px;background:var(--control-bg);border-radius:8px;padding:8px">
				<h6 style="margin:4px 4px 10px">${__(c.label)} <span class="text-muted">${c.tasks.length}</span></h6>
				<div class="agile-col" data-status="${c.status}" style="min-height:60px">${c.tasks.map(card).join("")}</div>
			</div>`).join("")}</div>`);
		$body.find(".agile-col").each(function () {
			new Sortable(this, {
				group: "board", animation: 120,
				onEnd: (ev) => {
					if (ev.from === ev.to) return;
					frappe.call({ method: api + "move_card", args: { task: $(ev.item).data("task"), status: $(ev.to).data("status") } })
						.then(() => load(), () => load());
				},
			});
		});
	}
	load();
};
