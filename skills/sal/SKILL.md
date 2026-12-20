---
name: sal
description: Skill Auto Learn (SAL) — review new or updated conversations for the active project across Antigravity and Claude Code, extract non-regressive process and skill learnings, propose diffs for explicit user approval, and update project or plugin skills only after approval. Use when running SAL or a scheduled process-improvement review in any workspace.
---

# Skill Auto Learn (`sal`)

Safely evolve skills, playbooks, and project workflows from real conversations in **any active workspace**—scanning both Antigravity and Claude Code logs with **zero unapproved edits** and **zero regressions**.

## Strict Approval Gate (Non-Negotiable)

- **Phase 1 is strictly read-only (`PROPOSE ONLY`):**
  - Never edit skills, playbooks, plugin manifests, scripts, or `.sal_reviewed.json`, and never commit or push changes until the user **explicitly approves** your proposal (`approved`, or numbered item approval).
- **Phase 2 runs ONLY after explicit approval:**
  - Apply only the approved changes to the target skill/plugin/project files, validate scripts/manifests, sync any local plugin copy if applicable, record reviewed sessions via `--mark-reviewed`, and push/commit if requested.

---

## Workflow

### Step 1: Discover New/Updated Project Conversations
Run the bundled portable incremental scanner (auto-detects the active workspace from `pwd` or `--workspace`, maps it to its Antigravity project and Claude Code project directory, and streams large logs cleanly):

```sh
python3 "<skill-dir>/scripts/collect_sessions.py" \
  --out ".sal_latest_digest.md"
```
*(Optional overrides: pass `--workspace <path>`, `--project-id <id>`, `--claude-dir <dir>`, `--keyword <term>`, or `--ledger <path>` when scanning a different folder than the current working directory.)*

- **How sessions are discovered dynamically:**
  1. **Claude Code:** Encodes `<workspace>` into `<slug>` (`[^A-Za-z0-9-]` → `-`) and scans matching project folders across `$CLAUDE_CONFIG_DIR/projects/`, `~/.claude/projects/`, and `~/.claude-personal/projects/` (`*.jsonl` + `memory/`).
  2. **Antigravity:** Resolves the project ID from `--project-id`, `$ANTIGRAVITY_PROJECT_ID`, or `~/.gemini/config/projects/*.json` matching `file://<workspace>`, calls `ConversationService/ListConversations` when running inside Antigravity, and also checks `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` for sessions explicitly referencing `<workspace>` (or optional `--keyword` terms).
- **If `NO_NEW_SESSIONS`:** Report clearly that no new or updated conversations were found for this project since the last review, and stop without changing any files.

### Step 2: Audit Findings & Check for Regressions
Read the compact digest written in Step 1 (if one failure needs deeper context, search only that line range in the source log with Python/`jq`). Extract high-signal findings across 5 buckets:
1. **User corrections & preferences** (pacing, clarity, UX choices, defaults).
2. **Repeated tool/QA errors & retries** (build scripts, linters, checks, schema errors).
3. **Mid-session workarounds & reusable tools** (scripts or helpers invented manually).
4. **Live feedback / metrics** (analytics, review feedback, post-publish tweaks).
5. **Cross-agent compatibility & packaging friction** (Antigravity, Claude Code, Codex CLI, etc.).

For **every** candidate update, run a **Regression Audit** against the existing skill/plugin/rules:
- Classify each proposal as **Bug Fix**, **Additive Guardrail**, or **Expanded Option** (offering choices alongside existing defaults rather than overwriting working behavior).
- Reject or flag anything that would break existing invariants or tests.

### Step 3: Present Proposal & Wait for Explicit Approval
Write a concise proposal to the user (and save a copy in `.sal_latest_proposal.md` if helpful):
- Which project/workspace and sessions were reviewed (IDs, timestamps, line counts).
- Numbered list of proposed improvements, each showing:
  - **Source evidence** (exact error, retry, or user feedback observed)
  - **Target file(s)** (which skill, `SKILL.md`, playbook, script, or rule file would change)
  - **Regression safety check** (why existing workflows remain intact)
- **Stop here and ask:** *"Approve all, approve by number (e.g., `1, 3`), or tell me what to skip/adjust before I apply changes."*

### Step 4: Apply Approved Changes & Record Review (Only After Approval)
Once the user explicitly approves:
1. Apply only the approved edits to the target skill/plugin or project skill files (bump version if updating a versioned plugin).
2. Run syntax/schema/test validation (`sh -n`, `python3 -m py_compile`, JSON manifest checks, etc.), and sync to any active local plugin directory if editing a plugin repo.
3. Mark the reviewed sessions in the project's ledger so they aren't re-proposed on the next run:
   ```sh
   python3 "<skill-dir>/scripts/collect_sessions.py" \
     --mark-reviewed <session_id_1> <session_id_2> ...
   ```
   *(Pass `--workspace <path>` if not running from inside the target project directory.)*
4. Commit and push if the target repo is git-backed and part of the approved action.
