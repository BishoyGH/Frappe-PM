import { chromium } from 'playwright';
const [base, out] = [process.argv[2], process.argv[3]];
const project = process.argv[4];
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const p = await ctx.newPage();
await p.goto(`${base}/login`);
await p.fill('#login_email', 'Administrator');
await p.fill('#login_password', 'admin');
await p.click('.btn-login');
await p.waitForURL(/\/app/, { timeout: 60000 });
const snap = async (name, route, opts = {}) => {
  await p.evaluate(([r, o]) => { frappe.route_options = o; frappe.set_route(r); }, [route, { project, ...opts }]);
  await p.waitForTimeout(3500);
  await p.screenshot({ path: `${out}/${name}.png` });
  console.log('shot', name);
};
const shots = [
  ['backlog', 'agile-backlog'], ['sprint-planning', 'agile-backlog'], ['board', 'agile-board'],
  ['search', 'agile-search'], ['roadmap', 'agile-roadmap'],
];
for (const [n, r] of shots) await snap(n, r).catch((e) => console.error(n, e.message));
await p.goto(`${base}/app/task?project=${encodeURIComponent(project)}`);
await p.waitForTimeout(3000);
const first = await p.$('.list-row .level-left a, .list-row-col a');
if (first) { await first.click(); await p.waitForTimeout(3000); }
await p.screenshot({ path: `${out}/issue.png` });
await p.goto(`${base}/app/query-report/Agile Sprint Burndown`);
await p.waitForTimeout(4000);
await p.screenshot({ path: `${out}/reports.png` });
await b.close();
