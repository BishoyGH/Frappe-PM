# Frappe PM: Progress Tracker

Source of truth for what is built. Feature numbers match [FEATURES.md](FEATURES.md). Update this file in every feature PR.

## Summary

| Scope | Done | Partial | Open | Total | Progress |
|---|---|---|---|---|---|
| **All** | 177 | 35 | 170 | 382 | 51% |
| MVP | 132 | 10 | 6 | 148 | 93% |
| P2 | 37 | 20 | 61 | 118 | 40% |
| P3 | 8 | 5 | 103 | 116 | 9% |

Progress counts a partial feature as half.

Legend: `[x]` done, `[~]` partial (some of the feature exists, note says what is missing), `[ ]` open. PR numbers refer to merged pull requests; `native` means provided by Frappe itself and verified present, with no app code needed. Audited against `main` at commit db6bc36 (PR #27).

## 1. Projects

_14 done, 4 partial, 7 open of 25_

- [x] **1** Project DocType with status, priority, dates, owner, department `MVP` (#6)
- [x] **2** Project templates with prebuilt task trees `MVP` (#6)
- [x] **3** Project types (internal, client, R&D, support) `MVP` (#6)
- [x] **4** Project health indicator (RAG status, auto-computed) `MVP` (#6)
- [ ] **5** Project hierarchy: programs and portfolios (parent/child) `P2`
- [x] **6** Project members child table with project roles `MVP` (#6)
- [x] **7** Project stakeholders register `P2` (#6)
- [x] **8** Project milestones DocType with due dates and completion `MVP` (#6)
- [ ] **9** Project phases/stages `P2`
- [ ] **10** Project cloning/duplication with date shifting `P2`
- [~] **11** Project archive and restore `MVP` (#6) - archive/restore methods exist; no UI buttons yet
- [x] **12** Project custom fields via Frappe Custom Field support `MVP` (#6 (native))
- [x] **13** Project tags and categories `MVP` (#6 (native))
- [ ] **14** Project favourites/pinning for each user `P2`
- [x] **15** Project status updates (periodic posts with RAG) `P2` (#6)
- [~] **16** Project charter/brief document section `P2` (#6) - description field only; no charter section
- [x] **17** Project risk register (probability, impact, mitigation) `P2` (#6)
- [x] **18** Project issue log `P2` (#6)
- [ ] **19** Project assumptions and dependencies log `P3`
- [~] **20** Project change requests with approval workflow `P2` (#6) - DocType, approval notification; no approval workflow yet
- [ ] **21** Project closure checklist and lessons learned `P3`
- [~] **22** Project baseline snapshots for variance tracking `P3` (#6) - snapshot stored; no variance comparison
- [ ] **23** Project cost center linkage `P3`
- [x] **24** Project customer linkage (CRM-style) `P2` (#6)
- [x] **25** Project overview dashboard page `MVP` (#24)

## 2. Tasks and work items

_25 done, 5 partial, 10 open of 40_

- [x] **26** Task DocType with status, priority, assignee, dates, estimate `MVP` (#6)
- [x] **27** Subtasks (nested tree view via is_group) `MVP` (#6)
- [x] **28** Task types (task, bug, story, epic, milestone, chore) `MVP` (#6)
- [ ] **29** Custom task statuses per project `P2`
- [~] **30** Task priority levels with colors `MVP` (#6) - priority field; no colour indicators on priority
- [x] **31** Multiple assignees per task (Frappe assignments) `MVP` (#6 (native))
- [x] **32** Task watchers/followers `MVP` (#21)
- [x] **33** Task descriptions with rich text editor `MVP` (#6)
- [x] **34** Task checklists (child table items) `MVP` (#6)
- [x] **35** Task attachments (native Frappe file attach) `MVP` (#6 (native))
- [x] **36** Task comments with @mentions `MVP` (#6 (native))
- [x] **37** Task activity timeline (version log) `MVP` (#6 (native))
- [x] **38** Task dependencies (finish-to-start, SS, FF, SF) `MVP` (#6)
- [~] **39** Task blocking/blocked-by indicators `P2` (#6) - Blocked status and auto-unblock; no blocking/blocked-by indicators
- [x] **40** Task labels/tags `MVP` (#6 (native))
- [x] **41** Task story points `MVP` (#6)
- [x] **42** Task time estimates (hours) vs actuals `MVP` (#6)
- [x] **43** Task due date, start date, and overdue flag `MVP` (#6)
- [x] **44** Recurring tasks (daily/weekly/monthly/custom) `P2` (#6)
- [~] **45** Task templates `P2` (#6) - project template tasks only; no standalone task templates
- [x] **46** Task cloning `MVP` (#6 (native))
- [ ] **47** Task move between projects `P2`
- [x] **48** Bulk edit tasks (list view) `MVP` (#6 (native))
- [x] **49** Bulk assign/status change `MVP` (#6)
- [x] **50** Task import from CSV/Excel (Data Import) `MVP` (#6)
- [x] **51** Task export (CSV/Excel/PDF) `MVP` (#6 (native))
- [ ] **52** Task linking (relates to, duplicates, causes) `P2`
- [x] **53** Task progress percent (manual or computed from subtasks) `MVP` (#6)
- [ ] **54** Auto-close parent when all subtasks done `P2`
- [~] **55** Task reminders `P2` (#19) - due-soon alerts only; no custom reminders
- [x] **56** Task custom fields `MVP` (#6 (native))
- [ ] **57** Task print format `P3`
- [ ] **58** Task quick-add from anywhere (keyboard shortcut) `P2`
- [x] **59** My Tasks personal workspace page `MVP` (#14)
- [ ] **60** Task email-to-create (inbound email rule) `P3`
- [ ] **61** Task voting/watch counts `P3`
- [x] **62** Task acceptance criteria field `P2` (#6)
- [ ] **63** Task reopen with reason `P2`
- [ ] **64** Task archiving `P3`
- [~] **65** Task rank/ordering within backlog (drag reorder) `P2` (#6) - backlog_rank field; no drag reorder UI

## 3. Agile: backlog, sprints, boards

_13 done, 4 partial, 13 open of 30_

- [~] **66** Product backlog list with prioritization `MVP` (#6) - Backlog status and rank; no dedicated backlog view
- [x] **67** Epic DocType with child stories rollup `P2` (#6)
- [x] **68** Sprint DocType (goal, start, end, capacity) `MVP` (#6)
- [ ] **69** Sprint planning view (drag from backlog) `MVP`
- [ ] **70** Sprint capacity planning per member `P2`
- [x] **71** Sprint start/complete actions with carry-over `MVP` (#7)
- [x] **72** Sprint burndown chart `MVP` (#13)
- [ ] **73** Sprint burnup chart `P2`
- [x] **74** Velocity chart across sprints `P2` (#10)
- [x] **75** Sprint report (completed, incomplete, added) `P2` (#10)
- [x] **76** Sprint retrospective DocType (went well, improve, actions) `P3` (#6)
- [x] **77** Kanban board per project (Frappe Kanban Board) `MVP` (#12)
- [x] **78** Custom Kanban columns mapped to statuses `MVP` (#12)
- [x] **79** Drag-and-drop card moves with status update `MVP` (#12)
- [ ] **80** WIP limits per column `P2`
- [ ] **81** Swimlanes by assignee/epic/priority `P3`
- [x] **82** Board filters and quick search `MVP` (#12)
- [ ] **83** Card cover colors and badges `P3`
- [~] **84** Scrum board (sprint-scoped) `MVP` (#12) - Kanban filterable by sprint; no sprint-scoped board
- [ ] **85** Cumulative flow diagram `P3`
- [ ] **86** Cycle time and lead time reports `P3`
- [ ] **87** Definition of Done checklist `P3`
- [x] **88** Release/version DocType (fix version) `P2` (#6)
- [~] **89** Release notes generation `P3` (#6) - release_notes field; no generation
- [ ] **90** Story point estimation (planning poker session) `P3`
- [ ] **91** Backlog grooming flags `P3`
- [~] **92** User story template with As-a/I-want/So-that fields `P2` (#6) - acceptance criteria field; no As-a/I-want/So-that fields
- [x] **93** Bug tracking fields (severity, steps, environment) `MVP` (#6)
- [ ] **94** Bug triage queue `P2`
- [ ] **95** Sprint auto-creation on schedule `P3`

## 4. Views and visualization

_11 done, 3 partial, 6 open of 20_

- [x] **96** List view with saved filters `MVP` (#6)
- [x] **97** Report view with column picker `MVP` (#6)
- [x] **98** Calendar view of tasks and milestones `MVP` (#12)
- [x] **99** Gantt view (Frappe Gantt) with dependencies `MVP` (#12)
- [x] **100** Gantt drag to reschedule `P2` (#12)
- [ ] **101** Gantt critical path highlighting `P3`
- [ ] **102** Gantt baseline overlay `P3`
- [ ] **103** Timeline/roadmap view by epic and release `P2`
- [x] **104** Tree view of project/task hierarchy `MVP` (#6)
- [x] **105** Group-by sidebar counts (assignee, status, tag) `MVP` (#6 (native))
- [x] **106** Dashboard view with charts `MVP` (#24)
- [ ] **107** Image/card gallery view `P3`
- [~] **108** Workload view per member `P2` (#6) - workload report; no workload view
- [ ] **109** Map view for field tasks (geolocation) `P3`
- [~] **110** Table (spreadsheet-style) inline editing view `P2` (#6) - native report view editing only
- [~] **111** Saved view presets shareable across team `P2` (#6) - PM Saved View DocType; not wired to list views
- [x] **112** Dark mode (Frappe themes) `MVP` (#6 (native))
- [x] **113** Customizable workspace shortcuts `MVP` (#6)
- [x] **114** Number cards on workspace (open tasks, overdue) `MVP` (#6)
- [ ] **115** Mind-map view of task tree `P3`

## 5. Time tracking

_11 done, 1 partial, 8 open of 20_

- [x] **116** Timesheet DocType with daily/weekly entries `MVP` (#6)
- [x] **117** Time log child table linked to task and project `MVP` (#6)
- [x] **118** Start/stop timer on task form `MVP` (#7)
- [x] **119** Manual time entry with validation `MVP` (#6)
- [x] **120** Billable vs non-billable hours `MVP` (#6)
- [x] **121** Activity types with billing/cost rates `MVP` (#6)
- [x] **122** Timesheet submit and approval workflow `MVP` (#18)
- [ ] **123** Weekly timesheet grid UI `P2`
- [x] **124** Overlapping time entry prevention `P2` (#6)
- [ ] **125** Timesheet reminders for missing logs `P2`
- [x] **126** Time lock periods (no edits after close) `P3` (#6)
- [x] **127** Time-by-project and time-by-user reports `MVP` (#15)
- [x] **128** Estimated vs actual hours variance report `MVP` (#15)
- [ ] **129** Idle timer detection prompt `P3`
- [ ] **130** Time off / leave integration (HRMS optional) `P3`
- [~] **131** Timesheet export for invoicing `P2` (#15) - report export only; no invoicing export
- [ ] **132** Overtime flags and thresholds `P3`
- [ ] **133** Mobile-friendly timer widget `P2`
- [ ] **134** Time entry from calendar drag `P3`
- [ ] **135** Timesheet to sales invoice generation (ERPNext optional) `P3`

## 6. Resource management

_6 done, 2 partial, 7 open of 15_

- [x] **136** Resource profile (skills, role, cost rate, capacity) `P2` (#6)
- [x] **137** Skills master and proficiency levels `P2` (#6)
- [x] **138** Resource allocation DocType (project, user, %, dates) `P2` (#6)
- [ ] **139** Resource capacity calendar `P2`
- [ ] **140** Over-allocation warnings `P2`
- [ ] **141** Resource availability finder by skill `P3`
- [x] **142** Team DocType with members and lead `MVP` (#6)
- [x] **143** Utilization report (billable vs capacity) `P2` (#25)
- [~] **144** Holiday list integration for working-day math `MVP` (#6) - holiday_list setting exists; date math ignores it
- [x] **145** Working hours and weekends configuration `MVP` (#6)
- [ ] **146** Resource forecasting heatmap `P3`
- [ ] **147** Resource requests/booking workflow `P3`
- [ ] **148** Equipment/asset allocation to projects `P3`
- [~] **149** External contractor/vendor resources `P3` (#6) - is_external flag on resource profile only
- [ ] **150** Role-based rate cards `P2`

## 7. Budget, cost, and finance

_6 done, 1 partial, 8 open of 15_

- [x] **151** Project budget DocType (by category) `P2` (#6)
- [x] **152** Budget vs actual tracking `P2` (#25)
- [x] **153** Cost from timesheets (labor cost) `P2` (#6)
- [ ] **154** Expense claims linked to project `P2`
- [ ] **155** Purchase/vendor cost linking (ERPNext optional) `P3`
- [x] **156** Billing types (fixed price, T&M, milestone) `P2` (#6)
- [ ] **157** Milestone billing triggers `P3`
- [ ] **158** Invoice generation from billable time `P3`
- [ ] **159** Profitability report per project `P2`
- [x] **160** Budget alerts at thresholds `P2` (#26)
- [~] **161** Multi-currency support `P3` (#6) - currency field only
- [ ] **162** Forecast at completion (EAC) calculation `P3`
- [ ] **163** Earned value metrics (PV, EV, AC, CPI, SPI) `P3`
- [x] **164** Budget approval workflow `P3` (#26)
- [ ] **165** Cost center and accounting dimension mapping `P3`

## 8. Planning and scheduling

_1 done, 1 partial, 9 open of 11_

- [ ] **166** Auto-scheduling by dependencies `P2`
- [x] **167** Working-day aware date calculation `MVP` (#6)
- [ ] **168** Critical path computation `P3`
- [ ] **169** Slack/float calculation `P3`
- [~] **170** Lag and lead on dependencies `P3` (#6) - lag_days field stored; no scheduling use
- [ ] **171** Schedule conflict detection `P2`
- [ ] **172** Rescheduling cascade with preview `P3`
- [ ] **173** Deadline risk prediction (heuristic) `P3`
- [ ] **174** Baseline vs actual schedule comparison `P3`
- [ ] **175** Milestone dependency tracking `P2`
- [ ] **176** What-if scenario cloning `P3`

## 9. Collaboration and communication

_8 done, 1 partial, 7 open of 16_

- [x] **177** Comments with @mentions on any PM doctype `MVP` (#23)
- [x] **178** Frappe Assignment and ToDo integration `MVP` (#23)
- [ ] **179** Project discussion/chat thread `P2`
- [~] **180** Activity feed per project `MVP` (#6) - per-document timeline only; no project feed
- [x] **181** Document sharing with fine-grained permissions `MVP` (#6 (native))
- [ ] **182** Reactions/likes on comments `P3`
- [x] **183** Rich text with code blocks and images in comments `MVP` (#6 (native))
- [ ] **184** Threaded replies `P3`
- [x] **185** Announcements board per project `P3` (#6)
- [x] **186** Meeting notes DocType with action items to tasks `P2` (#6)
- [x] **187** Decision log `P3` (#6)
- [ ] **188** Team directory and profiles `P3`
- [ ] **189** Presence/who is viewing indicator (realtime) `P3`
- [x] **190** Realtime updates via Socket.IO on boards `MVP` (#6 (native))
- [ ] **191** Email threads linked to tasks (Communication) `P2`
- [ ] **192** Daily standup report auto-generated `P3`

## 10. Documents and knowledge

_2 done, 1 partial, 9 open of 12_

- [ ] **193** Project documents DocType with versioning `P2`
- [ ] **194** Folder structure (Frappe File tree) `P2`
- [ ] **195** Wiki/knowledge base per project (Frappe Wiki integration) `P3`
- [ ] **196** Document approval workflow `P2`
- [ ] **197** Document templates `P3`
- [x] **198** File preview for PDFs and images `MVP` (#6 (native))
- [~] **199** Full-text search across tasks and docs `P2` (#6) - awesomebar search on task fields only
- [ ] **200** Document expiry/review reminders `P3`
- [ ] **201** Requirements DocType with traceability to tasks `P3`
- [ ] **202** Test case DocType linked to stories `P3`
- [x] **203** Decision/ADR records `P3` (#6)
- [ ] **204** Link-to-file public share links `P3`

## 11. Roles, permissions, and security

_12 done, 0 partial, 8 open of 20_

- [x] **205** Predefined roles: PM Admin, Project Manager, Team Member, Viewer, Client `MVP` (#6)
- [x] **206** Project-level permissions (user permissions per project) `MVP` (#27)
- [x] **207** Permission query conditions (members see only their projects) `MVP` (#27)
- [x] **208** Field-level permissions via permlevel `MVP` (#27)
- [ ] **209** Role-based dashboards and workspaces `MVP`
- [x] **210** Private/confidential projects `P2` (#27)
- [x] **211** Client/guest read-only access `P2` (#8)
- [x] **212** Audit trail (version tracking on all doctypes) `MVP` (#6)
- [ ] **213** Activity log of logins and key actions `P2`
- [x] **214** Two-factor authentication (native Frappe) `MVP` (#6 (native))
- [x] **215** SSO via OAuth/SAML/LDAP (native Frappe) `P2` (#6 (native))
- [ ] **216** Rate limiting on API `P2`
- [x] **217** Input sanitization and XSS protection `MVP` (#6 (native))
- [ ] **218** Encrypted password-type fields for credentials `P2`
- [ ] **219** Data retention and anonymization policy `P3`
- [ ] **220** GDPR export/delete personal data `P3`
- [ ] **221** IP allowlist option `P3`
- [x] **222** Session timeout configuration `P2` (#6 (native))
- [ ] **223** Share-with-expiry permissions `P3`
- [x] **224** Permission matrix documentation `MVP` (#27)

## 12. Workflow and automation

_7 done, 3 partial, 6 open of 16_

- [x] **225** Frappe Workflow for task status transitions `MVP` (#16)
- [~] **226** Configurable approval workflows (timesheets, CRs, budgets) `MVP` (#16/#17/#26) - workflows for tasks, timesheets, budgets; not change requests
- [x] **227** Automation rules engine (trigger, condition, action) `P2` (#6)
- [~] **228** Auto-assign rules (round-robin, by skill) `P2` (#6) - rule action Assign To only; no round-robin or by-skill
- [ ] **229** Frappe Assignment Rule presets `MVP`
- [x] **230** Auto-status change on dependency completion `P2` (#6)
- [x] **231** Scheduled jobs (overdue checks, digest emails) `MVP` (#19)
- [x] **232** Server scripts / client scripts customization hooks `MVP` (#7)
- [ ] **233** Escalation rules for overdue tasks `P2`
- [ ] **234** SLA policies with timers (support projects) `P3`
- [x] **235** Webhook triggers on events (native Webhook DocType) `MVP` (#6 (native))
- [ ] **236** Recurring project/sprint creation `P3`
- [~] **237** Auto-create tasks from template on project start `P2` (#6) - manual create-from-template; not triggered on project start
- [ ] **238** Conditional required fields per status `P2`
- [x] **239** Event hooks (doc_events) for extensions `MVP` (#6)
- [ ] **240** Zapier/n8n compatible webhooks `P3`

## 13. Notifications

_6 done, 0 partial, 6 open of 12_

- [x] **241** In-app notifications (Frappe notification bell) `MVP` (#16)
- [x] **242** Email notifications for assignment, mention, status change `MVP` (#22)
- [x] **243** Notification Settings per user `MVP` (#21/#22)
- [ ] **244** Daily/weekly digest emails `P2`
- [x] **245** Overdue and due-soon alerts `MVP` (#19)
- [ ] **246** Push notifications (web push) `P3`
- [ ] **247** Slack/Teams/Telegram notification integration `P3`
- [ ] **248** SMS/WhatsApp notifications (Frappe SMS settings) `P3`
- [x] **249** Custom Notification templates (Jinja) `MVP` (#16-#18)
- [ ] **250** Quiet hours and mute per project `P3`
- [ ] **251** Mention-only mode `P2`
- [x] **252** Notification when watched task changes `MVP` (#21)

## 14. Reports and analytics

_11 done, 2 partial, 8 open of 21_

- [x] **253** Project summary script report `MVP` (#6)
- [x] **254** Task status distribution report `MVP` (#24)
- [x] **255** Overdue tasks report `MVP` (#6)
- [x] **256** Workload by user report `MVP` (#6)
- [ ] **257** Milestone status report `P2`
- [ ] **258** Project progress report (planned vs actual) `P2`
- [x] **259** Burndown/velocity dashboards `MVP` (#10/#13)
- [x] **260** Timesheet utilization report `P2` (#25)
- [x] **261** Budget variance report `P2` (#25)
- [ ] **262** Risk and issue summary report `P3`
- [~] **263** Portfolio dashboard across projects `P2` (#24) - project health dashboard; no portfolio rollup
- [x] **264** Custom dashboard charts (Frappe Dashboard Chart) `MVP` (#6)
- [x] **265** Query reports with user-editable filters `MVP` (#6)
- [ ] **266** Scheduled report emails (Auto Email Report) `P2`
- [x] **267** Report export to PDF/Excel `MVP` (#6 (native))
- [ ] **268** Period-over-period comparison `P3`
- [~] **269** Executive summary dashboard `P2` (#24) - project health dashboard; no executive summary
- [ ] **270** Throughput and completion trend `P2`
- [ ] **271** Estimation accuracy report `P3`
- [ ] **272** Team performance (non-punitive) insights `P3`
- [x] **273** Custom report builder (native) `MVP` (#6 (native))

## 15. Client portal

_3 done, 0 partial, 7 open of 10_

- [x] **274** Customer portal listing their projects `P2` (#8)
- [x] **275** Portal task/milestone view with read-only status `P2` (#8)
- [ ] **276** Client feedback and approval on deliverables `P3`
- [x] **277** Client ticket/request submission web form `P2` (#8)
- [ ] **278** Portal file sharing with clients `P3`
- [ ] **279** Portal comments visible to client `P3`
- [ ] **280** Branded portal with logo and colors `P3`
- [ ] **281** Public project status page (optional share link) `P3`
- [ ] **282** Portal notifications `P3`
- [ ] **283** Client timesheet/invoice visibility `P3`

## 16. Integrations

_4 done, 0 partial, 13 open of 17_

- [ ] **284** GitHub integration: link commits/PRs to tasks `P2`
- [ ] **285** GitLab/Bitbucket integration `P3`
- [ ] **286** Google Calendar sync (Frappe native) `P2`
- [ ] **287** Google Drive file linking `P3`
- [ ] **288** Slack integration `P3`
- [ ] **289** ERPNext integration (customers, invoices, expenses) `P2`
- [ ] **290** HRMS integration (employees, leave) `P3`
- [ ] **291** Frappe Helpdesk integration (ticket to task) `P3`
- [ ] **292** Frappe CRM integration (deal to project) `P3`
- [ ] **293** iCal export feed `P2`
- [x] **294** Email in/out via Frappe Email Account `MVP` (#6 (native))
- [ ] **295** CSV/Excel import and migration from Jira, Trello, Asana `P3`
- [x] **296** Webhook outbound events `MVP` (#6 (native))
- [x] **297** REST API tokens (native API key/secret) `MVP` (#6 (native))
- [ ] **298** OpenAPI/Swagger documentation `P3`
- [ ] **299** Outlook calendar sync `P3`
- [x] **300** Zoom/Meet link on meeting docs `P3` (#6)

## 17. REST API and developer features

_4 done, 0 partial, 6 open of 10_

- [x] **301** Whitelisted API methods for projects/tasks/sprints `MVP` (#6)
- [x] **302** Standard Frappe REST resources for all DocTypes `MVP` (#6)
- [x] **303** Bulk-operation API endpoints `P2` (#6)
- [ ] **304** API versioning namespace (pm.api.v1) `P2`
- [ ] **305** Realtime event publishing API `P2`
- [ ] **306** API usage logging `P3`
- [ ] **307** SDK/examples (Python, JS, curl) `P3`
- [ ] **308** GraphQL-style filtered query endpoint `P3`
- [ ] **309** Custom app hooks/extension points documented `P2`
- [x] **310** Fixtures for roles, workflows, and templates `MVP` (#6)

## 18. Admin and settings

_8 done, 1 partial, 7 open of 16_

- [x] **311** PM Settings single DocType (defaults, working days) `MVP` (#6)
- [x] **312** Custom status/priority/type masters `MVP` (#6)
- [x] **313** Numbering series per project `MVP` (#6)
- [ ] **314** Default project templates setup wizard `MVP`
- [x] **315** Role/permission setup on install `MVP` (#6)
- [ ] **316** Branding settings (logo, accent color) `P3`
- [~] **317** Feature toggles (enable sprints, budgets, portal) `P2` (#6) - settings toggles exist; not enforced
- [x] **318** Data import/export tools `MVP` (#6 (native))
- [x] **319** Demo data generator `P2` (#11)
- [ ] **320** Backup/restore guidance (bench) `MVP`
- [ ] **321** Health check page (scheduler, queue status) `P3`
- [ ] **322** Multi-company support `P2`
- [ ] **323** Multi-site/multi-tenant ready design `P2`
- [x] **324** Currency and timezone settings `MVP` (#6 (native))
- [x] **325** Language/translation management `MVP` (#9)
- [ ] **326** Telemetry opt-out controls `P3`

## 19. Internationalization and accessibility

_3 done, 2 partial, 3 open of 8_

- [x] **327** All strings wrapped with translation function (__) `MVP` (#7)
- [x] **328** Translation CSVs for Arabic, Spanish, French, German `P2` (#9)
- [~] **329** RTL layout support `P2` (#9) - Arabic translation; RTL not verified
- [x] **330** Date, number, and currency locale formatting `MVP` (#6 (native))
- [ ] **331** WCAG-aware color contrast and keyboard navigation `P2`
- [~] **332** Timezone-aware due dates `MVP` (#6) - native timezone handling; not specifically verified
- [ ] **333** Screen-reader labels on custom UI `P3`
- [ ] **334** Localized email templates `P3`

## 20. UX and productivity

_6 done, 1 partial, 9 open of 16_

- [x] **335** Global search and awesomebar integration `MVP` (#6 (native))
- [ ] **336** Keyboard shortcuts (create task, search, navigate) `P2`
- [ ] **337** Command palette `P3`
- [x] **338** Quick filters and saved filters `MVP` (#6 (native))
- [ ] **339** Onboarding tour for new users `P2`
- [ ] **340** Empty-state guidance `P2`
- [~] **341** Inline editing in list views `P2` (#6) - native report view only
- [x] **342** Drag and drop attachments `MVP` (#6 (native))
- [x] **343** Personal Today dashboard (due, overdue, upcoming) `MVP` (#14)
- [x] **344** Mobile-responsive desk and portal `MVP` (#6 (native))
- [ ] **345** PWA installable `P3`
- [ ] **346** Undo for recent bulk edits `P3`
- [x] **347** Autosave drafts `MVP` (#6 (native))
- [ ] **348** Task templates quick insert `P2`
- [ ] **349** Pomodoro/focus mode `P3`
- [ ] **350** Customizable card fields on boards `P2`

## 21. AI-assisted features (optional)

_0 done, 0 partial, 6 open of 6_

- [ ] **351** AI task description and acceptance-criteria drafting `P3`
- [ ] **352** Summarize long comment threads `P3`
- [ ] **353** Auto-generate project status updates `P3`
- [ ] **354** Duplicate task detection `P3`
- [ ] **355** Smart estimate suggestions from history `P3`
- [ ] **356** Natural-language task creation `P3`

## 22. Performance and reliability

_7 done, 1 partial, 2 open of 10_

- [x] **357** Indexed fields for common filters `MVP` (#6, this PR)
- [x] **358** Background jobs for heavy rollups (queue) `MVP` (this PR)
- [ ] **359** Redis caching of dashboard counts `P2`
- [x] **360** Pagination and lazy loading in boards `MVP` (#6 (native))
- [x] **361** Query optimization with report-level limits `MVP` (this PR)
- [x] **362** Idempotent patches/migrations `MVP` (#17)
- [x] **363** Error logging with Frappe Error Log `MVP` (this PR)
- [x] **364** Graceful handling of concurrent edits (timestamp check) `MVP` (#6 (native))
- [ ] **365** Load-tested at 100k tasks target `P3`
- [~] **366** Rollup recomputation scheduled safeguard `P2` (#19) - daily health refresh; no rollup safeguard job

## 23. Testing, quality, and deployment

_9 done, 2 partial, 5 open of 16_

- [x] **367** Unit tests for core DocTypes (FrappeTestCase) `MVP` (#6)
- [x] **368** Integration tests for workflows and permissions `MVP` (#6)
- [x] **369** API tests `MVP` (#6)
- [ ] **370** UI tests (Cypress/Playwright) `P2`
- [x] **371** CI via GitHub Actions (tests, lint, build) `MVP` (#6/#9)
- [~] **372** Pre-commit: ruff, eslint, prettier `MVP` (#6/CI) - ruff/prettier in CI; no pre-commit config
- [ ] **373** Semgrep/security linting `P2`
- [x] **374** Dependabot configuration `P3` (.github (#6))
- [ ] **375** Dockerfile/compose for dev and prod `P2`
- [x] **376** bench install-app instructions `MVP` (#6)
- [ ] **377** Frappe Cloud marketplace readiness `P3`
- [ ] **378** Semantic versioning and CHANGELOG `MVP`
- [x] **379** Contributing and developer docs `MVP` (#9)
- [~] **380** User manual and admin guide `MVP` (#9) - API and permission docs only; no user/admin manual
- [x] **381** Migration patches between versions `MVP` (#6)
- [x] **382** License and README `MVP` (#6)
