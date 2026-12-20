---
name: yt-retro
description: Review new or updated WorldSchematic conversations across Antigravity and Claude Code, extract non-regressive process and skill learnings, propose diffs for explicit user approval, and update yt-explainer only after approval. Use when running a channel retrospective or scheduled process-improvement review.
---

# WorldSchematic Process & Skill Retrospective (`yt-retro`)

Safely evolve **`yt-explainer`** and your **`worldschematic`** channel pipeline from real production conversations—with **zero unapproved edits** and **zero regressions**.

## Strict Approval Gate (Non-Negotiable)

- **Phase 1 is strictly read-only (`PROPOSE ONLY`):**
  - Never edit `SKILL.md`, `CHANNEL_PLAYBOOK.md`, `plugin.json`, `.claude-plugin/`, scripts, or `.retro_reviewed.json`, and never commit or push to GitHub until the user **explicitly approves** your proposal (`approved`, or numbered item approval).
- **Phase 2 runs ONLY after explicit approval:**
  - Apply only the approved changes to `yt-explainer-plugin`, run syntax/schema checks, sync cleanly to your installed plugin root, record reviewed sessions via `--mark-reviewed`, and push to GitHub.

---

## Workflow

### Step 1: Discover New/Updated `worldschematic` Conversations
Run the bundled incremental scanner (streams large logs cleanly without loading raw `.jsonl` files into context):

```sh
python3 "<skill-dir>/scripts/collect_sessions.py" \
  --workspace "/Users/pawan.salunke/.gemini/antigravity/scratch/worldschematic" \
  --project-id "01ff78a2-a7f0-4af3-acbd-27a337058fdf" \
  --out "/Users/pawan.salunke/.gemini/antigravity/scratch/worldschematic/.retro_latest_digest.md"
```

- **Sources scanned:**
  1. **Claude Code:** `~/.claude-personal/projects/-Users-pawan-salunke--gemini-antigravity-scratch-worldschematic/*.jsonl` (+ `memory/*.md`).
  2. **Antigravity:** `ConversationService/ListConversations` filtered to `--project-id` (when running inside Antigravity with `ANTIGRAVITY_LS_ADDRESS` & `ANTIGRAVITY_CSRF_TOKEN`), plus `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` mentioning `worldschematic` / `yt-explainer` / `lemo-opuscar`.
- **If `NO_NEW_SESSIONS`:** Report clearly that no new or updated `worldschematic` conversations were found since the last review, and stop without changing any files.

### Step 2: Audit Findings & Check for Regressions
Read the compact digest generated in Step 1 (if more detail is needed on one failure, search only that specific line range in the source log with Python/`jq`). Extract high-signal findings across 5 buckets:
1. **User corrections & preferences** (e.g., pacing, analogy clarity, cover title options, Short selection).
2. **Repeated tool/QA errors** (`asr_check.py` mismatches, `readcheck.mjs` bounds, `blackdetect`, `freezedetect`, `silencedetect`, manifest schemas).
3. **Mid-session workarounds & reusable tools** (EDL cuts, chapter splitters, API fixes).
4. **Publishing & live YouTube analytics feedback** (OAuth/API limits, CTR/retention notes).
5. **Packaging & cross-agent friction** (Claude Code, Antigravity, Codex CLI compatibility).

For **every** candidate update, run a **Regression Audit** against current `yt-explainer`:
- Classify it as **Bug Fix**, **Additive Guardrail**, or **Expanded Option** (for example: offering `2–3` headline choices alongside `WHY`-hooks instead of deleting `WHY`-hooks).
- Reject or flag anything that would break existing single-episode, multi-chapter, `af_heart`, or `Lemo-Opuscar` invariants.

### Step 3: Present Proposal & Wait for Explicit Approval
Write a concise proposal to the user (and save a copy in `.retro_latest_proposal.md` if helpful):
- Which sessions were reviewed (IDs, timestamps, turn counts).
- Numbered list of proposed improvements, each showing:
  - **Source evidence** (exact failure or user feedback observed)
  - **Target file(s)** (`SKILL.md`, `CHANNEL_PLAYBOOK.md`, `.claude-plugin/marketplace.json`, scripts, etc.)
  - **Regression safety check** (why existing workflows remain intact)
- **Stop here and ask:** *"Approve all, approve by number (e.g., `1, 3`), or tell me what to skip/adjust before I edit `yt-explainer`."*

### Step 4: Apply Approved Changes & Ship (Only After Approval)
Once the user explicitly approves:
1. Apply only approved edits in `/Users/pawan.salunke/.gemini/antigravity/scratch/yt-explainer-plugin` and bump patch/minor version (`plugin.json`, `.claude-plugin/plugin.json`).
2. Validate: `sh -n`, `python3 -m py_compile`, and JSON schema checks (`marketplace.json` `owner.name` check).
3. Sync to `/Users/pawan.salunke/.gemini/config/plugins/yt-explainer` (`rsync -a --delete --exclude '.git'` + `diff -qr -x .git`).
4. Mark the reviewed sessions in the ledger so they aren't re-proposed tomorrow:
   ```sh
   python3 "<skill-dir>/scripts/collect_sessions.py" \
     --workspace "/Users/pawan.salunke/.gemini/antigravity/scratch/worldschematic" \
     --mark-reviewed <session_id_1> <session_id_2> ...
   ```
5. Commit and push to `origin main` (`https://github.com/pawan3001/yt-explainer.git`).
