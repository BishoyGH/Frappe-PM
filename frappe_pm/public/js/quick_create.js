// Global "Create" button and shared quick-create dialog for agile issues.
frappe.provide("frappe_pm");

frappe_pm.quick_create = function (opts = {}) {
	const d = new frappe.ui.Dialog({
		title: __("Create issue"),
		fields: [
			{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project", reqd: 1, default: opts.project },
			{ fieldname: "subject", label: __("Summary"), fieldtype: "Data", reqd: 1 },
			{ fieldname: "issue_type", label: __("Type"), fieldtype: "Select", options: "Task\nStory\nBug\nEpic", default: "Task" },
			{ fieldname: "assignee", label: __("Assignee"), fieldtype: "Link", options: "User" },
			{ fieldname: "sprint", label: __("Sprint"), fieldtype: "Link", options: "Agile Sprint", default: opts.sprint,
				get_query: () => ({ filters: { project: d.get_value("project") || "" } }) },
		],
		primary_action_label: __("Create"),
		primary_action: (v) =>
			frappe.call({ method: "frappe_pm.issue.create_issue", args: v }).then((r) => {
				d.hide();
				frappe.show_alert({ message: __("Created {0}", [r.message]), indicator: "green" });
				if (opts.on_create) opts.on_create(r.message);
			}),
	});
	d.show();
	setTimeout(() => d.get_field("subject").$input.focus(), 300);
};

$(document).on("startup", () => {
	if (!frappe.user.has_role("Projects User") && !frappe.user.has_role("Projects Manager")) return;
	const $btn = $(`<button class="btn btn-primary btn-sm" style="margin-right:8px">${__("Create")}</button>`);
	$btn.on("click", () => frappe_pm.quick_create({ project: frappe.route_options && frappe.route_options.project }));
	$(".navbar .navbar-home, header.navbar .container").first().append($btn);
});
