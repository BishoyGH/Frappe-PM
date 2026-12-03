"""Regenerate docs/permissions.md from the DocType JSON files."""

import glob
import json

ROLES = ["System Manager", "PM Admin", "Project Manager", "Team Member", "PM Viewer", "PM Client"]
HEADER = (
    "# Permission matrix\n\n"
    "R = read, W = write, C = create, D = delete. Generated from the DocType definitions "
    "(`python dev/gen_docs.py`).\n"
    "Row-level visibility is applied on top in `frappe_pm/permissions.py`: private projects and their "
    "tasks are visible only to members and to System Manager, PM Admin and Project Manager.\n"
    "Notification preferences are personal: everyone except System Manager and PM Admin sees only their own record. "
    "Clients use the portal (`/pm-projects`) and never see Desk.\n\n"
)
FOOTER = (
    "\n## Row-level scope\n\n"
    "PM Project and every project-linked DocType (tasks, sprints, milestones, epics, releases, issues, risks, "
    "change requests, decisions, baselines, stakeholders, status updates, meeting notes, retrospectives, "
    "announcements, budgets, resource allocations) are filtered by project membership for everyone except "
    "System Manager, PM Admin and Project Manager. With **Restrict Users to Their Own Projects** (PM Settings, "
    "on by default) even public projects are hidden from non-members; turn it off to let everyone see public "
    "projects. Private projects are always members-only.\n\n"
    "## Field-level permissions (permlevel 1)\n\n"
    "Only System Manager, PM Admin and Project Manager can read or edit these fields:\n\n"
    "| DocType | Fields |\n|---|---|\n"
)


def main():
    out = HEADER + "| DocType | " + " | ".join(ROLES) + " |\n|---|" + "---|" * len(ROLES) + "\n"
    for f in sorted(glob.glob("frappe_pm/frappe_pm/doctype/*/*.json")):
        j = json.load(open(f))
        if j.get("istable"):
            continue
        perms = {}
        for p in j.get("permissions", []):
            if p.get("permlevel"):
                continue
            perms[p["role"]] = "".join(
                c for c, k in (("R", "read"), ("W", "write"), ("C", "create"), ("D", "delete")) if p.get(k)
            )
        out += f"| {j['name']} | " + " | ".join(perms.get(r) or "-" for r in ROLES) + " |\n"
    out += FOOTER
    for f in sorted(glob.glob("frappe_pm/frappe_pm/doctype/*/*.json")):
        j = json.load(open(f))
        guarded = [x["label"] for x in j["fields"] if x.get("permlevel")]
        if guarded:
            out += f"| {j['name']} | {', '.join(guarded)} |\n"
    open("docs/permissions.md", "w").write(out)


if __name__ == "__main__":
    main()
