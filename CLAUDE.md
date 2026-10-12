# CLAUDE.md — rml-gear-looky

## Canonical repository
**`wolfpackdata/rml-gear-looky`** — always target this `owner/repo` for issues, PRs,
and labels. Resolve it from git (`gh repo view --json nameWithOwner`), never from the
selected subfolder name.

## GitHub workflow
This repo follows the Wolfpack GitHub SOP (the `github-gitflow` and `create-github-issue`
skills + the [`wolfpackdata/wp-github-sop`](https://github.com/wolfpackdata/wp-github-sop)
repo). Nothing here overrides it — see those for branching, commits, PRs, labels,
versioning, and releases. Risk-tiered changes — auth, data migration, security, release
tooling, CI/rulesets, or the SOP and skills other agents obey — and every release PR take
the **AI-review stage** (Codex as the AI Reviewer) before merge; see
`docs/sop/10-ai-review.md` in that repo. Under `-p review` Codex is the AI Reviewer
(`main-wolfpack`); in every other profile it acts under the human's identity as an AI
Implementer. Sessions that can't load the skills (e.g. the
mobile app) read the SOP from that repo's `docs/sop/`.

## Notion workspace
Work that touches the Notion team space follows the Wolfpack Notion SOP (the
`notion-create-project` / `-task` / `-product` / `-client` and `notion-link-task-github`
skills + the `wolfpackdata/wp-notion-team` repo's `docs/notion-sop/`). Nothing here
overrides it — the live Notion team space is authoritative for icons, templates, and schema.
Full SOP page (readable from any session, mobile included):
[Wolfpack Notion SOP](https://app.notion.com/p/39dc70e5c7b481078ab8e2f2de4603b8). If that
link doesn't resolve, warn the Requester it's dead, then search the Notion teamspace for
the *Wolfpack Notion SOP* page (Wolfpack Document Hub) to recover the current URL.

## Secrets — 1Password
When a script, build, or command needs 1Password, start **one long-lived PowerShell worker per
session** that runs `op signin` once and executes every secret-bearing step from a **job
queue** in that same process — never a per-command `op signin`. Jobs wrap their command in
`op run --env-file <file> -- <cmd>`; never `op read`, never echo a secret. Rule:
`docs/sop/09-roles-and-permissions.md` § Secrets in `wolfpackdata/wp-github-sop`.

## What this repo is
A digital reference book of all the hardware, software plugins, and DAW-native tools used while recording, mixing, mastering, and producing. Private repo; it will contain code (build/test commands to be added here once the stack exists).
