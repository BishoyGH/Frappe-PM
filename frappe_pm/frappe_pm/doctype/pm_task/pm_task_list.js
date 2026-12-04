frappe.pm_priority = {
	colors: { Low: "gray", Medium: "blue", High: "orange", Urgent: "red" },
	pill(priority) {
		if (!priority) return "";
		const color = frappe.pm_priority.colors[priority] || "gray";
		return `<span class="indicator-pill ${color} pm-priority-pill">${__(priority)}</span>`;
	},
};

// Gantt extras: critical path highlighting (#101), baseline overlay (#102), auto-schedule (#166).
frappe.pm_gantt = {
	critical: new Set(),
	baseline: {},
	on: { critical: true, baseline: true },

	styles() {
		if (document.getElementById("pm-gantt-style")) return;
		const css = `
			.gantt .bar-wrapper.pm-critical .bar { fill: var(--red-500, #e03636); }
			.gantt .bar-wrapper.pm-critical .bar-progress { fill: var(--red-700, #b52a2a); }
			.gantt .pm-baseline { fill: var(--gray-400, #a3a3a3); opacity: .55; pointer-events: none; }
			.pm-gantt-legend { display: flex; gap: 12px; align-items: center; font-size: var(--text-sm); color: var(--text-muted); margin: 6px 0; }
			.pm-gantt-legend i { display: inline-block; width: 12px; height: 8px; border-radius: 2px; margin-right: 4px; }`;
		$("<style id='pm-gantt-style'>").text(css).appendTo("head");
	},

	async refresh(list) {
		const g = list.gantt;
		if (!g || !g.tasks) return;
		this.styles();
		const projects = [...new Set((list.data || []).map((d) => d.project).filter(Boolean))];
		if (!projects.length) return;
		const r = await frappe.xcall("frappe_pm.planning.gantt_insights", { projects });
		this.critical = new Set(r.critical);
		this.baseline = r.baseline;
		this.decorate(list);
	},

	decorate(list) {
		const g = list.gantt;
		const $svg = $(list.$result).find("svg.gantt");
		$svg.find(".pm-baseline").remove();
		$svg.find(".bar-wrapper").each((_, el) => {
			const id = el.getAttribute("data-id");
			el.classList.toggle("pm-critical", this.on.critical && this.critical.has(id));
			const base = this.baseline[id];
			const task = g.tasks.find((t) => t.id === id);
			if (!this.on.baseline || !base || !task || !task._start) return;
			const bar = el.querySelector(".bar");
			const unit = g.options.column_width / (g.options.step || 24);
			const hours = (a, b) => (new Date(a) - new Date(b)) / 36e5;
			const x = parseFloat(bar.getAttribute("x")) + hours(base.start, task._start) * unit;
			const w = Math.max(hours(base.end, base.start) * unit + 24 * unit, 4);
			const y = parseFloat(bar.getAttribute("y")) + parseFloat(bar.getAttribute("height")) + 2;
			const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
			Object.entries({ x, y, width: w, height: 4, rx: 2, class: "pm-baseline" }).forEach(([k, v]) =>
				rect.setAttribute(k, v)
			);
			el.appendChild(rect);
		});
		if (!list.$result.find(".pm-gantt-legend").length) {
			list.$result.prepend(`<div class="pm-gantt-legend">
				<span><i style="background:var(--red-500)"></i>${__("Critical path")}</span>
				<span><i style="background:var(--gray-400)"></i>${__("Baseline")}</span></div>`);
		}
	},

	async auto_schedule(list) {
		const projects = [...new Set((list.data || []).map((d) => d.project).filter(Boolean))];
		let total = 0;
		for (const project of projects) {
			const moved = await frappe.xcall("frappe_pm.planning.auto_schedule", { project });
			total += moved.length;
		}
		frappe.show_alert({
			message: total ? __("Rescheduled {0} task(s) after their dependencies", [total]) : __("Schedule already respects all dependencies"),
			indicator: total ? "green" : "blue",
		});
		list.refresh();
	},
};

frappe.listview_settings["PM Task"] = {
	formatters: {
		priority: (value) => frappe.pm_priority.pill(value),
	},
	add_fields: ["status", "priority", "due_date", "is_overdue", "project"],
	onload(list) {
		if (list.view_name !== "Gantt") return;
		list.page.add_inner_button(__("Auto-schedule"), () => frappe.pm_gantt.auto_schedule(list), __("Gantt"));
		list.page.add_inner_button(
			__("Toggle baseline"),
			() => {
				frappe.pm_gantt.on.baseline = !frappe.pm_gantt.on.baseline;
				frappe.pm_gantt.decorate(list);
			},
			__("Gantt")
		);
	},
	get_indicator(doc) {
		const colors = {
			Backlog: "gray",
			Open: "orange",
			"In Progress": "blue",
			"In Review": "purple",
			Blocked: "red",
			Completed: "green",
			Cancelled: "gray",
		};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
	// Gantt view uses start_date / due_date; colour bars by priority.
	gantt: {
		field_map: {
			start: "start_date",
			end: "due_date",
			name: "name",
			id: "name",
			title: "subject",
			progress: "progress",
			dependencies: "depends_on",
		},
		get_bar_class(task) {
			clearTimeout(frappe.pm_gantt._t);
			frappe.pm_gantt._t = setTimeout(() => cur_list && frappe.pm_gantt.refresh(cur_list), 400);
			const crit = frappe.pm_gantt.critical.has(task.name) ? " pm-critical" : "";
			return "bar-" + (task.priority || "medium").toLowerCase() + crit;
		},
	},
};
