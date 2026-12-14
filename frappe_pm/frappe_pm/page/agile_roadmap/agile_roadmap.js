frappe.pages["agile-roadmap"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Roadmap"), single_column: true });
	const esc = frappe.utils.escape_html;
	const api = "frappe_pm.roadmap.";
	const $body = $('<div class="agile-roadmap"></div>').appendTo(page.main);
	const project = page.add_field({ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project", change: load });
	if (frappe.route_options && frappe.route_options.project) project.set_value(frappe.route_options.project);
	const ms = (d) => new Date(d).getTime();

	function load() {
		if (!project.get_value()) return $body.html(`<div class="text-muted" style="padding:40px">${__("Choose a project to see its roadmap.")}</div>`);
		frappe.call({ method: api + "get_roadmap", args: { project: project.get_value() } }).then((r) => render(r.message));
	}

	function render(d) {
		if (!d.start) return $body.html(`<div class="text-muted" style="padding:40px">${__("Add start and end dates to epics to see them here.")}</div>`);
		const a = ms(d.start), span = Math.max(ms(d.end) - a, 864e5);
		const pct = (x) => ((ms(x) - a) / span) * 100;
		const markers = d.sprints.map((s) => `<div title="${esc(s.sprint_name)} (${s.start_date})" style="position:absolute;left:${pct(s.start_date)}%;top:0;bottom:0;border-left:1px dashed var(--gray-400)"><span class="text-muted small" style="margin-left:4px">${esc(s.sprint_name)}</span></div>`).join("");
		const rows = d.epics.map((e) => {
			if (!e.start_date || !e.end_date) return `<div class="text-muted small" style="padding:8px 0">${esc(e.epic_name)}: ${__("no dates")}</div>`;
			const l = pct(e.start_date), w = Math.max(pct(e.end_date) - l, 1);
			const c = e.color || "var(--blue-500)";
			return `<div style="display:flex;align-items:center;height:40px">
				<div style="width:180px;flex:none" class="ellipsis">${esc(e.epic_name)}</div>
				<div style="position:relative;flex:1;height:100%">
					<div class="agile-epic-bar" data-epic="${esc(e.name)}" title="${e.progress}% · ${e.task_count} ${__("tasks")}" style="position:absolute;left:${l}%;width:${w}%;top:8px;height:24px;border-radius:6px;background:var(--control-bg);border:1px solid ${c};cursor:pointer;overflow:hidden">
						<div style="width:${e.progress}%;height:100%;background:${c};opacity:.55"></div>
						<span class="small" style="position:absolute;left:8px;top:3px">${e.progress}%</span></div></div></div>`;
		}).join("");
		$body.html(`<div class="frappe-card" style="padding:12px"><div style="display:flex"><div style="width:180px;flex:none"></div>
			<div style="position:relative;flex:1;height:22px">${markers}</div></div>${rows}</div><div class="agile-epic-tasks" style="margin-top:12px"></div>`);
		$body.find(".agile-epic-bar").on("click", function () { show($(this).data("epic")); });
	}

	function show(epic) {
		frappe.call({ method: api + "get_epic_tasks", args: { epic } }).then((r) => {
			const t = r.message;
			$body.find(".agile-epic-tasks").html(`<div class="frappe-card" style="padding:12px"><h6>${esc(epic)}</h6>${t.length ? t.map((x) =>
				`<div style="display:flex;gap:12px;padding:4px 0"><a href="/app/agile-issue/${esc(x.name)}">${esc(x.subject)}</a>
				<span class="text-muted small" style="margin-left:auto">${__(x.status)}${x.pm_story_points ? " · " + flt(x.pm_story_points) : ""}</span></div>`).join("") : `<div class="text-muted">${__("No tasks in this epic.")}</div>`}</div>`);
		});
	}
	load();
};
