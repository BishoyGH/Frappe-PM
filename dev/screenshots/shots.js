// Takes screenshots of the running app. Usage: node shots.js <base-url> <out-dir>
const { chromium } = require("playwright");
const fs = require("fs");

const [base, out] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });

async function login(page, usr, pwd) {
  await page.goto(`${base}/login`);
  await page.fill("#login_email", usr);
  await page.fill("#login_password", pwd);
  await page.click(".btn-login");
  await page.waitForLoadState("networkidle");
}

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, locale: "en-US" });
  const page = await ctx.newPage();
  page.on("console", (m) => m.type() === "error" && console.log("console error:", m.text().slice(0, 300)));
  page.on("pageerror", (e) => console.log("page error:", String(e.stack || e).slice(0, 700)));
  page.on("response", (r) => r.status() >= 400 && console.log("http", r.status(), r.url().slice(0, 160)));
  const shot = async (name, path) => {
    await page.goto(`${base}${path}`);
    await page.waitForLoadState("networkidle");
    await page.waitForSelector(".page-container", { timeout: 20000 }).catch(() => console.log("no .page-container at", path));
    await page.waitForTimeout(2500);
    console.log(name, "url:", page.url());
    await page.screenshot({ path: `${out}/${name}.png` });
  };

  await login(page, "Administrator", "admin");
  await shot("01-workspace", "/app/frappe-pm");
  await shot("02-task-list", "/app/pm-task/view/report");
  await shot("03-kanban", "/app/pm-task/view/kanban/PM Task Board");
  await shot("04-gantt", "/app/pm-task/view/gantt");
  const sprint = await page.evaluate(async () => {
    const r = await fetch("/api/resource/PM Sprint?limit=1");
    return (await r.json()).data[0].name;
  });
  await shot("05-sprint-form", `/app/pm-sprint/${sprint}`);
  const task = await page.evaluate(async () => {
    const r = await fetch("/api/resource/PM Task?limit=1&order_by=creation asc");
    return (await r.json()).data[0].name;
  });
  await shot("06-task-form", `/app/pm-task/${task}`);
  // workflow actions on an in-progress task (feature 225)
  const wfTask = await page.evaluate(async () => {
    const r = await fetch('/api/resource/PM Task?limit=1&filters=[["status","=","In Progress"]]');
    const d = (await r.json()).data;
    return d.length ? d[0].name : null;
  });
  if (wfTask) {
    await shot("14-task-workflow", `/app/pm-task/${wfTask}`);
    await page.click(".actions-btn-group button").catch((e) => console.log("workflow menu click failed", String(e).slice(0, 200)));
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${out}/14-task-workflow.png` });
  }
  // timesheet approval flow (features 122/226)
  const tsName = await page.evaluate(async () => {
    const r = await fetch('/api/resource/PM Timesheet?limit=1&filters=[["workflow_state","=","Pending Approval"]]');
    const d = (await r.json()).data;
    return d.length ? d[0].name : null;
  });
  if (tsName) {
    await shot("15-timesheet-approval", `/app/pm-timesheet/${tsName}`);
    await page.click(".actions-btn-group button").catch((e) => console.log("timesheet menu click failed", String(e).slice(0, 200)));
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${out}/15-timesheet-approval.png` });
  }
  // notification bell (features 241/252): open the in-app dropdown with overdue/due-soon alerts
  await shot("16-notifications", "/app/frappe-pm");
  await page.evaluate(() => { window.scrollTo(0, 0); document.querySelectorAll("*").forEach((e) => e.scrollTop && (e.scrollTop = 0)); });
  await page.evaluate(() => {
    // the desk toolbar is not always built when the workspace is opened directly
    if (!document.querySelector(".notifications-icon")) frappe.frappe_toolbar = new frappe.ui.toolbar.Toolbar();
  }).catch((e) => console.log("toolbar build failed", String(e).slice(0, 200)));
  await page.waitForTimeout(1500);
  const bell = page.locator(".dropdown-notifications .notifications-icon, .notifications-icon, .dropdown-notifications > a, .dropdown-notifications > button").first();
  await bell.click({ timeout: 8000, force: true }).catch(async (e) => {
    console.log("bell click failed", String(e).slice(0, 200));
    await page.evaluate(() => { const b = document.querySelector(".dropdown-notifications .dropdown-toggle, .notifications-icon"); b && b.click(); });
  });
  await page.waitForSelector(".notifications-list .notification-item-tabs, .notification-list-body .notification-item, .dropdown-notifications .dropdown-menu.show", { timeout: 10000 }).catch(() => console.log("no notification items"));
  await page.waitForTimeout(800);
  await page.screenshot({ path: `${out}/16-notifications.png` });
  await page.screenshot({ path: `${out}/20-assignment-mention-alerts.png` });
  // task watchers + notification preferences (features 32, 252)
  const watchedTask = await page.evaluate(async () => {
    const r = await fetch('/api/resource/Document Follow?fields=["ref_docname"]&filters=[["ref_doctype","=","PM Task"]]&limit=1');
    const d = (await r.json()).data;
    return d.length ? d[0].ref_docname : null;
  });
  if (watchedTask) {
    await shot("17-task-watching", `/app/pm-task/${watchedTask}`);
    await page.waitForSelector("button:has-text('Watching')", { timeout: 10000 }).catch(() => console.log("no Watching button"));
    await page.screenshot({ path: `${out}/17-task-watching.png` });
  }
  await page.evaluate(() => frappe.call("frappe_pm.notifications.my_preferences"));
  await page.evaluate(() => frappe.call({ method: "frappe.client.insert", args: { doc: {
    doctype: "Notification Log", type: "Alert", for_user: "Administrator",
    subject: "Due soon: Prepare release notes is due tomorrow", email_content: "Prepare release notes" } } }));
  await page.waitForTimeout(3000);
  await shot("19-email-queue", "/app/email-queue");
  await shot("18-notification-preferences", "/app/pm-notification-preference/Administrator");
  await shot("21-task-status-distribution", "/app/query-report/PM Task Status Distribution");
  await shot("22-project-health-dashboard", "/app/dashboard-view/PM Project Health");
  await page.waitForSelector(".number-widget-box, .number-card-widget", { timeout: 15000 }).catch(() => console.log("no number cards"));
  await page.waitForTimeout(1500);
  const cardTop = await page.evaluate(() => {
    // the page head is sticky: reset every scrolled container so the first card row sits below it
    document.querySelectorAll("*").forEach((el) => { if (el.scrollTop) el.scrollTop = 0; });
    window.scrollTo(0, 0);
    const c = document.querySelector(".number-widget-box, .number-card-widget");
    const st = document.createElement("style");
    // a sticky head overlays the first content row in full-page captures, so let it scroll with the page
    st.textContent = ".page-head{position:static!important}";
    document.head.appendChild(st);
    const h = document.querySelector(".page-head");
    return { card: c && c.getBoundingClientRect().top, head: h && h.getBoundingClientRect().bottom };
  });
  console.log("dashboard card/head", JSON.stringify(cardTop));
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${out}/22-project-health-dashboard.png` });
  const budget = await page.evaluate(async () => {
    const r = await fetch('/api/resource/PM Project Budget?limit=1');
    const d = (await r.json()).data;
    return d.length ? d[0].name : null;
  });
  if (budget) {
    await shot("25-budget-approval", `/app/pm-project-budget/${budget}`);
    await page.addStyleTag({ content: ".page-head{position:static!important}" });
    await page.evaluate(() => { document.querySelectorAll("*").forEach((el) => { if (el.scrollTop) el.scrollTop = 0; }); window.scrollTo(0, 0); });
    await page.waitForTimeout(500);
    await page.screenshot({ path: `${out}/25-budget-approval.png` });
  }
  await shot("23-budget-variance", "/app/query-report/PM Budget Variance");
  await shot("24-timesheet-utilization", "/app/query-report/PM Timesheet Utilization");
  await shot("07-sprint-velocity", "/app/query-report/PM Sprint Velocity");
  // visible MVP items: priority colours (30), archive/restore (11), activity feed (180), role workspaces (209)
  try {
    await shot("31-priority-colours", "/app/pm-task/view/list");
    const pn = async (name) => page.evaluate(async (n) => {
      const r = await fetch(`/api/resource/PM Project?filters=[["project_name","=","${n}"]]&fields=["name"]`);
      return (await r.json()).data[0].name;
    }, name);
    await shot("32-project-activity", `/app/pm-project/${await pn("Website Redesign")}`);
    await page.locator(".pm-activity-feed").scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${out}/32-project-activity.png` });
    await shot("33-project-archive-button", `/app/pm-project/${await pn("Website Redesign")}`);
    await page.screenshot({ path: `${out}/33-project-archive-button.png` });
    await shot("34-project-archived-restore", `/app/pm-project/${await pn("Legacy Intranet")}`);
    await shot("35-project-list-archived", "/app/pm-project/view/list");
    await shot("36-my-work-workspace", "/app/pm-my-work");
    await shot("37-portfolio-workspace", "/app/pm-portfolio");
  } catch (e) {
    console.log("visible MVP screenshots failed:", String(e).slice(0, 400));
  }
  await shot("11-my-day", "/app/query-report/PM My Day");
  await shot("12-time-summary", "/app/query-report/PM Time Summary");
  await shot("13-hours-variance", "/app/query-report/PM Hours Variance");
  try {
    await page.goto(`${base}/app/query-report/PM Sprint Burndown`);
    await page.waitForFunction(
      () => window.frappe && frappe.query_report && frappe.query_report.filters && frappe.query_report.filters.length,
      null,
      { timeout: 30000 }
    );
    await page.evaluate(async (name) => {
      await frappe.query_report.set_filter_value("sprint", name);
      await frappe.query_report.refresh();
    }, sprint);
    await page.waitForTimeout(3000);
    await page.screenshot({ path: `${out}/10-sprint-burndown.png` });
  } catch (e) {
    console.log("burndown screenshot failed:", String(e).slice(0, 300));
  }

  const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2, locale: "en-US" });
  const portal = await ctx2.newPage();
  await portal.goto(`${base}/login`);
  await portal.fill("#login_email", "client@example.com");
  await portal.fill("#login_password", "client-demo-pass");
  await portal.click(".btn-login");
  await portal.waitForLoadState("networkidle");
  await portal.goto(`${base}/pm-projects`);
  await portal.waitForLoadState("networkidle");
  await portal.screenshot({ path: `${out}/08-portal-projects.png` });
  const link = portal.locator(".fui .tr a").first();
  if (await link.count()) {
    await link.click();
    await portal.waitForLoadState("networkidle");
    await portal.screenshot({ path: `${out}/09-portal-project.png`, fullPage: true });
    await portal.screenshot({ path: `${out}/58-portal-time-invoices.png`, fullPage: true });
    await portal.screenshot({ path: `${out}/59-portal-approval-comments.png`, fullPage: true });
    await portal.screenshot({ path: `${out}/60-portal-files-notifications.png`, fullPage: true });
  } else {
    console.log("portal: no project link found; url=" + portal.url());
  }
  // a Team Member only sees their own projects, and no budget (features 206-208)
  const ctx3 = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, locale: "en-US" });
  const mp = await ctx3.newPage();
  await login(mp, "member@example.com", "member-demo-pass");
  for (const [name, path] of [
    ["26-member-project-list", "/app/pm-project"],
    ["27-member-task-list", "/app/pm-task"],
  ]) {
    await mp.goto(`${base}${path}`);
    await mp.waitForLoadState("networkidle");
    await mp.waitForSelector(".page-container", { timeout: 20000 }).catch(() => console.log("no page at", path));
    await mp.waitForTimeout(2500);
    await mp.screenshot({ path: `${out}/${name}.png` });
  }
  await mp.goto(`${base}/app/pm-project`);
  await mp.waitForLoadState("networkidle");
  const mobile = await mp.evaluate(async () => {
    const r = await fetch('/api/resource/PM Project?filters=[["project_name","=","Mobile App"]]');
    return (await r.json()).data[0].name;
  });
  await mp.goto(`${base}/app/pm-project/${mobile}`);
  await mp.waitForLoadState("networkidle");
  await mp.waitForTimeout(2500);
  await mp.screenshot({ path: `${out}/28-member-project-no-budget.png` });
  // backlog and sprint planning (features 65/66/69/84): drag a backlog task into the sprint, then the scrum board
  try {
    const demo = await page.evaluate(async () => {
      const r = await fetch('/api/resource/PM Project?filters=[["project_name","=","Website Redesign"]]');
      const project = (await r.json()).data[0].name;
      return { project };
    });
    await page.goto(`${base}/app/frappe-pm`);
    await page.waitForLoadState("networkidle");
    await page.evaluate((d) => { frappe.route_options = { project: d.project }; frappe.set_route("pm-sprint-planning"); }, demo);
    await page.waitForSelector(".pm-plan .pm-col", { timeout: 20000 });
    await page.waitForTimeout(1500);
    await page.locator('.pm-plan .pm-col').first().locator('.pm-card', { hasText: "Accessibility audit" })
      .dragTo(page.locator('.pm-plan .pm-col').nth(1));
    await page.waitForTimeout(2500);
    await page.screenshot({ path: `${out}/29-sprint-planning.png` });
    await page.click('.pm-plan .pm-tab[data-view="board"]');
    await page.waitForTimeout(2500);
    await page.screenshot({ path: `${out}/30-sprint-board.png` });
  } catch (e) {
    console.log("sprint planning screenshot failed:", String(e).slice(0, 400));
    await page.screenshot({ path: `${out}/29-sprint-planning-debug.png` });
    console.log("planning page html:", (await page.locator(".pm-plan").innerHTML().catch(() => "no .pm-plan")).slice(0, 400));
  }
  // change request approval, default templates, holiday list (features 226, 314, 144)
  try {
    const cr = await page.evaluate(async () => {
      const r = await fetch("/api/resource/PM Change Request?limit=1");
      return (await r.json()).data[0].name;
    });
    await shot("38-change-request-approval", `/app/pm-change-request/${cr}`);
    await shot("39-default-templates", "/app/pm-project-template");
    await shot("40-pm-settings-holiday-list", "/app/pm-settings");
  } catch (e) {
    console.log("change request screenshots failed:", String(e).slice(0, 400));
  }
  // task depth: blocked-by banner, linked tasks, move to project (features 39, 47, 52, 63)
  try {
    const t = await page.evaluate(async () => {
      const r = await fetch('/api/resource/PM Task?filters=[["subject","=","Design landing page hero"]]');
      return (await r.json()).data[0].name;
    });
    await shot("41-task-blocking-links", `/app/pm-task/${t}`);
    await page.waitForSelector(".form-message", { timeout: 10000 }).catch(() => console.log("no blocking banner"));
    await page.getByText("Linked Tasks").first().click().catch(() => {});
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${out}/41-task-blocking-links.png`, fullPage: true });
    await page.locator(".page-head .custom-actions button:has-text('Menu'), .page-head .inner-group-button button:has-text('Menu')").first().click().catch((e) => console.log("menu click failed", String(e).slice(0, 150)));
    await page.getByText("Move to Project").first().click().catch((e) => console.log("move click failed", String(e).slice(0, 150)));
    await page.waitForTimeout(1200);
    await page.screenshot({ path: `${out}/42-task-move-project.png` });
  } catch (e) {
    console.log("task depth screenshots failed:", String(e).slice(0, 400));
  }
  // project favourites, phases and cloning dialog (features 9, 10, 14)
  try {
    const wr = await page.evaluate(async () => {
      const r = await fetch('/api/resource/PM Project?filters=[["project_name","=","Website Redesign"]]&fields=["name"]');
      return (await r.json()).data[0].name;
    });
    await shot("43-project-favourite-phases", `/app/pm-project/${wr}`);
    await page.getByText("Program and Phases").first().click().catch(() => {});
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${out}/43-project-favourite-phases.png`, fullPage: true });
    await page.locator(".page-head .custom-actions button:has-text('Actions'), .page-head .inner-group-button button:has-text('Actions')").first().click();
    await page.getByText("Clone Project").first().click();
    await page.waitForSelector(".modal.show .modal-title", { timeout: 10000 });
    await page.waitForTimeout(1000);
    await page.screenshot({ path: `${out}/44-project-clone-dialog.png` });
  } catch (e) {
    console.log("clone screenshots failed:", String(e).slice(0, 400));
    await page.screenshot({ path: `${out}/44-project-clone-debug.png` });
  }
  // program rollup (feature 263)
  try {
    await shot("45-program-rollup-report", "/app/query-report/PM Program Rollup");
    const prog = await page.evaluate(async () => {
      const r = await fetch('/api/resource/PM Project?filters=[["project_name","=","Digital Transformation Program"]]&fields=["name"]');
      return (await r.json()).data[0].name;
    });
    await shot("46-program-rollup-form", `/app/pm-project/${prog}`);
  } catch (e) {
    console.log("program rollup screenshots failed:", String(e).slice(0, 400));
  }
  // milestone, progress and risk reports (features 257, 258, 262, 266)
  try {
    await shot("47-milestone-status-report", "/app/query-report/PM Milestone Status");
    await shot("48-project-progress-report", "/app/query-report/PM Project Progress");
    await shot("49-risk-issue-summary-report", "/app/query-report/PM Risk Issue Summary");
    await page.evaluate(async () => {
      await frappe.call({ method: "frappe_pm.api.schedule_report_email", args: { report: "PM Milestone Status", recipients: "team@example.com", frequency: "Weekly" } });
    });
    const aer = await page.evaluate(async () => {
      const r = await fetch('/api/resource/Auto Email Report?fields=["name"]&limit_page_length=1');
      return (await r.json()).data[0].name;
    });
    await shot("50-scheduled-report-email", `/app/auto-email-report/${aer}`);
  } catch (e) {
    console.log("report screenshots failed:", String(e).slice(0, 400));
  }
  // profitability, milestone billing and dependencies (features 157, 159, 175)
  try {
    await shot("51-project-profitability-report", "/app/query-report/PM Project Profitability");
    await shot("52-milestone-billing-list", "/app/pm-milestone?project=" + encodeURIComponent(await page.evaluate(async () => {
      const r = await fetch('/api/resource/PM Milestone?fields=["project"]&limit_page_length=1&order_by=creation asc');
      return (await r.json()).data[0].project;
    })));
  } catch (e) {
    console.log("profitability screenshots failed:", String(e).slice(0, 400));
  }
  // expense claims and earned value (features 154, 162, 163)
  try {
    await shot("53-expense-claims", "/app/pm-expense-claim");
    await shot("54-earned-value-report", "/app/query-report/PM Earned Value");
  } catch (e) {
    console.log("earned value screenshots failed:", String(e).slice(0, 400));
  }
  // invoices from billable time (feature 158)
  try {
    const inv = await page.evaluate(async () => {
      const r = await fetch("/api/resource/PM Invoice?limit_page_length=1");
      return (await r.json()).data[0]?.name;
    });
    await shot("55-invoice-list", "/app/pm-invoice");
    if (inv) await shot("56-invoice-from-billable-time", "/app/pm-invoice/" + encodeURIComponent(inv));
  } catch (e) {
    console.log("invoice screenshots failed:", String(e).slice(0, 400));
  }
  // optional ERPNext integration settings (feature 289)
  try {
    await shot("57-erpnext-integration-settings", "/app/pm-settings");
  } catch (e) {
    console.log("erpnext screenshots failed:", String(e).slice(0, 400));
  }
  // throughput, estimation accuracy and team insights (features 270-272)
  try {
    await shot("57-throughput-trend", "/app/query-report/PM Throughput Trend");
    await shot("58-estimation-accuracy", "/app/query-report/PM Estimation Accuracy");
    await shot("59-team-insights", "/app/query-report/PM Team Insights");
  } catch (e) {
    console.log("trend report screenshots failed:", String(e).slice(0, 400));
  }
  // period comparison and executive summary (features 268-269)
  try {
    await shot("60-period-comparison", "/app/query-report/PM Period Comparison");
    await shot("61-executive-summary", "/app/query-report/PM Executive Summary");
  } catch (e) {
    console.log("summary report screenshots failed:", String(e).slice(0, 400));
  }
  // resource planning (features 139, 140, 141, 146, 150)
  try {
    await shot("62-capacity-calendar", "/app/query-report/PM Resource Capacity Calendar");
    await shot("63-over-allocation", "/app/query-report/PM Over Allocation");
    await shot("64-resource-availability", "/app/query-report/PM Resource Availability");
    await shot("65-rate-card", "/app/pm-rate-card");
  } catch (e) {
    console.log("resource screenshots failed:", String(e).slice(0, 400));
  }
  // sprint agile (features 70, 73, 80, 94)
  try {
    await shot("66-sprint-capacity", `/app/query-report/PM Sprint Capacity?sprint=${sprint}`);
    await shot("67-sprint-burnup", `/app/query-report/PM Sprint Burnup?sprint=${sprint}`);
    await shot("68-bug-triage-queue", "/app/query-report/PM Bug Triage Queue");
    const proj = await page.evaluate(async () => {
      const r = await fetch('/api/resource/PM Project?filters=[["project_name","=","Website Redesign"]]&fields=["name"]');
      return (await r.json()).data[0].name;
    });
    await shot("69-project-wip-limits", `/app/pm-project/${proj}`);
    await page.locator('[data-fieldname="wip_limits"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(500);
    await page.screenshot({ path: `${out}/69-project-wip-limits.png` });
  } catch (e) {
    console.log("agile screenshots failed:", String(e).slice(0, 400));
  }
  // roadmap, swimlanes and flow metrics (features 81, 85, 86, 103)
  try {
    await shot("70-roadmap-by-epic", "/app/query-report/PM Roadmap?group_by=Epic");
    await shot("71-roadmap-by-release", "/app/query-report/PM Roadmap?group_by=Release");
    await shot("72-board-swimlanes", "/app/query-report/PM Board Swimlanes?group_by=Assignee");
    await shot("73-cumulative-flow", "/app/query-report/PM Cumulative Flow?days=30");
    await shot("74-cycle-time", "/app/query-report/PM Cycle Time");
  } catch (e) {
    console.log("flow screenshots failed:", String(e).slice(0, 400));
  }
  // gantt critical path, baseline overlay, auto-schedule (features 101, 102, 166, 168)
  try {
    await shot("75-gantt-critical-baseline", "/app/pm-task/view/gantt");
  } catch (e) {
    console.log("gantt screenshots failed:", String(e).slice(0, 400));
  }
  await browser.close();
})();
