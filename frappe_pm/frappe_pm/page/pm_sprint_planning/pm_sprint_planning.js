frappe.pages["pm-sprint-planning"].on_page_load = function (wrapper) {
	new PMSprintPlanning(wrapper);
};

class PMSprintPlanning {
	constructor(wrapper) {
		this.page = frappe.ui.make_app_page({ parent: wrapper, title: __("Sprint Planning"), single_column: true });
		this.view = "planning";
		this.data = null;
		this.$bar = $('<div class="pm-bar-fields"></div>').appendTo(this.page.main);
		const make = (df) => {
			const $w = $('<div class="pm-field"></div>').appendTo(this.$bar);
			const c = frappe.ui.form.make_control({ df, parent: $w, render_input: true });
			c.refresh();
			return c;
		};
		this.project_field = make({
			fieldname: "project",
			label: __("Project"),
			fieldtype: "Link",
			options: "PM Project",
			change: () => {
				const v = this.project_field.get_value();
				if (v && v !== this.project) {
					this.project = v;
					this.sprint = null;
					this.refresh();
				}
			},
		});
		this.sprint_field = make({
			fieldname: "sprint",
			label: __("Sprint"),
			fieldtype: "Link",
			options: "PM Sprint",
			get_query: () => ({ filters: { project: this.project, status: ["in", ["Planned", "Active"]] } }),
			change: () => {
				const v = this.sprint_field.get_value();
				if (v && v !== this.sprint) {
					this.sprint = v;
					this.refresh();
				}
			},
		});
		this.page.set_primary_action(__("New Sprint"), () => {
			frappe.new_doc("PM Sprint", { project: this.project });
		});
		this.$body = $('<div class="pm-plan"></div>').appendTo(this.page.main);
		this.add_styles();
		const route_project = (frappe.route_options || {}).project;
		frappe.route_options = null;
		if (route_project) {
			this.project = route_project;
			this.project_field.set_value(route_project);
			this.refresh();
		} else {
			frappe.db.get_list("PM Project", { fields: ["name"], filters: { status: "Active" }, limit: 1 }).then((r) => {
				if (r.length && !this.project) {
					this.project = r[0].name;
					this.project_field.set_value(r[0].name);
					this.refresh();
				}
			});
		}
		this.render();
	}

	add_styles() {
		if (document.getElementById("pm-plan-style")) return;
		$(`<style id="pm-plan-style">
		.pm-bar-fields{display:flex;gap:var(--margin-lg);flex-wrap:wrap;padding-top:var(--padding-md)}
		.pm-bar-fields .pm-field{min-width:220px}
		.pm-plan{padding:var(--padding-md) 0;font-family:Inter,var(--font-stack)}
		.pm-plan .pm-tabs{display:inline-flex;gap:2px;padding:2px;background:var(--control-bg);border-radius:var(--border-radius-md);margin-bottom:var(--margin-lg)}
		.pm-plan .pm-tab{border:0;background:transparent;padding:4px 12px;border-radius:var(--border-radius);font-size:var(--text-md);color:var(--text-muted);cursor:pointer}
		.pm-plan .pm-tab.active{background:var(--card-bg);color:var(--text-color);box-shadow:var(--shadow-sm)}
		.pm-plan .pm-cols{display:grid;gap:var(--margin-lg);align-items:start}
		.pm-plan .pm-cols.two{grid-template-columns:1fr 1fr}
		.pm-plan .pm-cols.five{grid-template-columns:repeat(5,minmax(0,1fr))}
		.pm-plan .pm-col{background:var(--subtle-fg);border:1px solid var(--border-color);border-radius:var(--border-radius-lg);padding:var(--padding-md);min-height:240px}
		.pm-plan .pm-col.over{outline:2px dashed var(--primary);outline-offset:-4px}
		.pm-plan .pm-col-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--margin-md);font-weight:600;color:var(--text-color)}
		.pm-plan .pm-count{font-weight:400;color:var(--text-muted);font-size:var(--text-sm)}
		.pm-plan .pm-card{background:var(--card-bg);border:1px solid var(--border-color);border-radius:var(--border-radius-md);padding:8px 10px;margin-bottom:8px;cursor:grab;display:flex;justify-content:space-between;gap:8px;align-items:center;box-shadow:var(--shadow-xs)}
		.pm-plan .pm-card.dragging{opacity:.4}
		.pm-plan .pm-card .subject{font-size:var(--text-md);color:var(--text-color)}
		.pm-plan .pm-card .meta{font-size:var(--text-sm);color:var(--text-muted)}
		.pm-plan .pm-pts{flex:none;min-width:24px;text-align:center;padding:0 6px;border-radius:999px;background:var(--control-bg);font-size:var(--text-sm);color:var(--text-muted)}
		.pm-plan .pm-bar{height:6px;border-radius:3px;background:var(--control-bg);overflow:hidden;margin:6px 0 var(--margin-md)}
		.pm-plan .pm-bar>div{height:100%;background:var(--primary)}
		.pm-plan .pm-bar.over>div{background:var(--red-500)}
		.pm-plan .pm-empty{color:var(--text-muted);text-align:center;padding:var(--padding-xl) 0;font-size:var(--text-md)}
		.pm-plan .pm-sub{color:var(--text-muted);font-size:var(--text-md);margin-bottom:var(--margin-sm)}
		</style>`).appendTo(document.head);
	}

	call(method, args) {
		return frappe.call({ method: `frappe_pm.planning.${method}`, args });
	}

	refresh() {
		const project = this.project;
		if (!project) return this.render();
		if (this.view === "board" && this.sprint) {
			return this.call("get_board", { sprint: this.sprint }).then((r) => {
				this.board = r.message;
				this.render();
			});
		}
		return this.call("get_planning", { project, sprint: this.sprint }).then((r) => {
			this.data = r.message;
			this.sprint = this.data.sprint;
			this.sprint_field.set_value(this.sprint || "");
			this.render();
		});
	}

	set_view(view) {
		this.view = view;
		this.refresh();
	}

	render() {
		const $b = this.$body.empty();
		const tabs = $(`<div class="pm-tabs"></div>`).appendTo($b);
		[["planning", __("Planning")], ["board", __("Sprint Board")]].forEach(([v, label]) => {
			$(`<button class="pm-tab ${this.view === v ? "active" : ""}" data-view="${v}">${label}</button>`)
				.appendTo(tabs)
				.on("click", () => this.set_view(v));
		});
		if (!this.project) {
			return $b.append(`<div class="pm-empty">${__("Select a project to plan its sprints")}</div>`);
		}
		if (this.view === "board") return this.render_board($b);
		this.render_planning($b);
	}

	card(t, extra = "") {
		const e = frappe.utils.escape_html;
		const link = `/app/pm-task/${encodeURIComponent(t.name)}`;
		return $(`<div class="pm-card" draggable="true" data-task="${e(t.name)}" data-status="${e(t.status)}">
			<div><div class="subject"><a href="${link}">${e(t.subject)}</a></div>
			<div class="meta">${e(__(t.priority || ""))}${extra}</div></div>
			<span class="pm-pts" title="${__("Story points")}">${t.story_points || 0}</span></div>`);
	}

	render_planning($b) {
		const d = this.data;
		if (!d) return;
		if (!d.sprints.length) {
			$b.append(`<div class="pm-empty">${__("This project has no planned or active sprint yet. Create one to start planning.")}</div>`);
		}
		const cols = $(`<div class="pm-cols two"></div>`).appendTo($b);
		const pts = (list) => list.reduce((a, t) => a + (t.story_points || 0), 0);
		const backlog = this.column(cols, __("Backlog"), d.backlog, `${d.backlog.length} · ${pts(d.backlog)} ${__("pts")}`, null);
		let head = `${d.sprint_tasks.length} · ${d.committed}${d.capacity ? " / " + d.capacity : ""} ${__("pts")}`;
		const sprint = this.column(cols, this.sprint_label(), d.sprint_tasks, head, d.sprint);
		if (d.capacity) {
			const pct = Math.min(100, Math.round((d.committed / d.capacity) * 100));
			sprint.find(".pm-col-head").after(
				`<div class="pm-bar ${d.over_capacity ? "over" : ""}" title="${d.over_capacity ? __("Over capacity") : ""}"><div style="width:${pct}%"></div></div>`
			);
		}
		if (!d.sprint) sprint.find(".pm-empty").text(__("No sprint selected"));
		this.enable_dnd(cols);
	}

	sprint_label() {
		const s = ((this.data || {}).sprints || []).find((x) => x.name === this.sprint);
		return s ? `${s.sprint_name} (${__(s.status)})` : __("Sprint");
	}

	column($parent, title, tasks, count, sprint) {
		const $c = $(`<div class="pm-col" data-sprint="${sprint || ""}"><div class="pm-col-head"><span>${frappe.utils.escape_html(title)}</span><span class="pm-count">${count}</span></div></div>`).appendTo($parent);
		if (!tasks.length) $c.append(`<div class="pm-empty">${__("Drag tasks here")}</div>`);
		tasks.forEach((t) => $c.append(this.card(t)));
		return $c;
	}

	enable_dnd(cols) {
		let dragged = null;
		cols.on("dragstart", ".pm-card", (e) => {
			dragged = e.currentTarget;
			e.originalEvent.dataTransfer.setData("text/plain", dragged.dataset.task);
			setTimeout(() => $(dragged).addClass("dragging"));
		});
		cols.on("dragend", ".pm-card", () => $(dragged).removeClass("dragging"));
		cols.on("dragover", ".pm-col", (e) => {
			e.preventDefault();
			$(e.currentTarget).addClass("over");
		});
		cols.on("dragleave drop", ".pm-col", (e) => $(e.currentTarget).removeClass("over"));
		cols.on("drop", ".pm-col", (e) => {
			e.preventDefault();
			if (!dragged) return;
			const $col = $(e.currentTarget);
			const sprint = $col.data("sprint") || null;
			if (sprint === null && this.is_backlog_col($col) === false) return;
			const $cards = $col.find(".pm-card").not(dragged);
			const y = e.originalEvent.clientY;
			let position = $cards.length;
			$cards.each((i, el) => {
				const r = el.getBoundingClientRect();
				if (y < r.top + r.height / 2) {
					position = i;
					return false;
				}
			});
			this.call("move_task", { task: dragged.dataset.task, sprint, position }).then(() => this.refresh());
		});
	}

	is_backlog_col($col) {
		return $col.index() === 0;
	}

	render_board($b) {
		if (!this.sprint) return $b.append(`<div class="pm-empty">${__("Select a sprint to see its board")}</div>`);
		if (!this.board || this.board.sprint !== this.sprint) return;
		const e = frappe.utils.escape_html;
		if (this.board.goal) $b.append(`<div class="pm-sub">${__("Goal")}: ${e(this.board.goal)}</div>`);
		const cols = $(`<div class="pm-cols five"></div>`).appendTo($b);
		this.board.columns.forEach((c) => {
			const $c = this.column(cols, __(c.status), c.tasks, `${c.tasks.length} · ${c.points} ${__("pts")}`, "");
			$c.attr("data-status", c.status);
		});
		let dragged = null;
		cols.on("dragstart", ".pm-card", (ev) => {
			dragged = ev.currentTarget;
			ev.originalEvent.dataTransfer.setData("text/plain", dragged.dataset.task);
			setTimeout(() => $(dragged).addClass("dragging"));
		});
		cols.on("dragend", ".pm-card", () => $(dragged).removeClass("dragging"));
		cols.on("dragover", ".pm-col", (ev) => {
			ev.preventDefault();
			$(ev.currentTarget).addClass("over");
		});
		cols.on("dragleave drop", ".pm-col", (ev) => $(ev.currentTarget).removeClass("over"));
		cols.on("drop", ".pm-col", (ev) => {
			ev.preventDefault();
			const status = $(ev.currentTarget).data("status");
			if (!dragged || status === dragged.dataset.status) return;
			frappe
				.call({
					method: "frappe_pm.frappe_pm.doctype.pm_task.pm_task.set_status",
					args: { task: dragged.dataset.task, status },
				})
				.then(() => this.refresh());
		});
	}
}
