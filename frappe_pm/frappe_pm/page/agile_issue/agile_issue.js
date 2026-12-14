frappe.pages["agile-issue"].on_page_show = function (wrapper) {
	const task = frappe.get_route()[1];
	if (!wrapper.page) {
		wrapper.page = frappe.ui.make_app_page({ parent: wrapper, title: __("Issue"), single_column: true });
		wrapper.$body = $('<div class="agile-issue"></div>').appendTo(wrapper.page.main);
	}
	const page = wrapper.page;
	const $body = wrapper.$body;
	const esc = frappe.utils.escape_html;
	const api = "frappe_pm.issue.";
	const call = (m, args) => frappe.call({ method: api + m, args }).then((r) => r.message);
	const STATUSES = ["Open", "Working", "Pending Review", "Completed", "Cancelled"];
	if (!task) return;

	const set = (field, value) => call("update_issue", { task, field, value }).then(load);
	const meta = (label, inner) => `<div style="margin-bottom:12px"><div class="text-muted small">${label}</div>${inner}</div>`;
	const select = (field, opts, cur) => `<select class="form-control input-sm" data-field="${field}">${opts
		.map((o) => `<option ${o === cur ? "selected" : ""}>${o}</option>`).join("")}</select>`;

	function load() {
		call("get_issue", { task }).then((t) => {
			page.set_title(`${t.name} · ${t.subject}`);
			page.clear_primary_action();
			page.set_primary_action(__("Log work"), () =>
				frappe.prompt(
					[{ fieldname: "hours", label: __("Hours"), fieldtype: "Float", reqd: 1 }, { fieldname: "description", label: __("What did you do?"), fieldtype: "Small Text" }],
					(v) => call("log_work", { task, ...v }).then(load), __("Log work"), __("Log")));
			$body.html(`<div style="display:flex;gap:24px;align-items:flex-start">
			<div style="flex:1;min-width:0">
				<div class="frappe-card" style="padding:16px;margin-bottom:16px"><h6>${__("Description")}</h6>
					<div class="agile-desc ql-editor read-mode">${t.description || `<span class="text-muted">${__("No description yet")}</span>`}</div>
					<button class="btn btn-xs btn-default" data-edit-desc style="margin-top:8px">${__("Edit")}</button></div>
				<div class="frappe-card" style="padding:16px;margin-bottom:16px"><h6>${__("Sub-tasks")}</h6>
					${t.subtasks.map((s) => `<div style="padding:4px 0"><a href="/app/agile-issue/${esc(s.name)}">${esc(s.subject)}</a> <span class="indicator-pill gray">${esc(s.status)}</span></div>`).join("") || `<div class="text-muted">${__("No sub-tasks")}</div>`}
					<input class="form-control input-sm" data-subtask placeholder="${__("Add a sub-task and press Enter")}" style="margin-top:8px"></div>
				<div class="frappe-card" style="padding:16px"><h6>${__("Comments")}</h6>
					${t.comments.map((c) => `<div style="padding:8px 0;border-bottom:1px solid var(--border-color)"><div class="text-muted small">${esc(c.comment_email)} · ${frappe.datetime.comment_when(c.creation)}</div>${c.content}</div>`).join("") || `<div class="text-muted">${__("No comments yet")}</div>`}
					<textarea class="form-control" data-comment rows="2" placeholder="${__("Add a comment")}" style="margin-top:8px"></textarea>
					<button class="btn btn-primary btn-xs" data-send style="margin-top:8px">${__("Comment")}</button></div>
			</div>
			<div class="frappe-card" style="width:300px;padding:16px">
				${meta(__("Status"), select("status", STATUSES, t.status))}
				${meta(__("Type"), select("pm_issue_type", ["Task", "Story", "Bug", "Epic"], t.pm_issue_type || "Task"))}
				${meta(__("Assignee"), esc(t.assignees.join(", ")) || `<span class="text-muted">${__("Unassigned")}</span>`)}
				${meta(__("Project"), `<a href="/app/project/${esc(t.project || "")}">${esc(t.project || "")}</a>`)}
				${meta(__("Sprint"), esc(t.pm_sprint || "") || `<span class="text-muted">${__("Backlog")}</span>`)}
				${meta(__("Epic"), esc(t.pm_epic || "") || "-")}
				${meta(__("Story points"), `<input type="number" class="form-control input-sm" data-field="pm_story_points" value="${t.pm_story_points || ""}">`)}
				${meta(__("Logged"), `${flt(t.actual_time)} h`)}
				<a href="/app/task/${esc(t.name)}">${__("Open full form")}</a>
			</div></div>`);
			$body.find("select[data-field],input[data-field]").on("change", (e) => set($(e.target).data("field"), e.target.value));
			$body.find("[data-edit-desc]").on("click", () =>
				frappe.prompt({ fieldname: "d", label: __("Description"), fieldtype: "Text Editor", default: t.description },
					(v) => set("description", v.d), __("Edit description"), __("Save")));
			$body.find("[data-subtask]").on("keydown", (e) => {
				if (e.key === "Enter" && e.target.value.trim()) call("add_subtask", { task, subject: e.target.value }).then(load);
			});
			$body.find("[data-send]").on("click", () => {
				const v = $body.find("[data-comment]").val();
				if (v.trim()) call("add_comment", { task, content: v }).then(load);
			});
		});
	}
	load();
};
