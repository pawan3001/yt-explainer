"""Portable, incremental streaming scanner for project conversations across Antigravity and Claude Code.

Auto-resolves the target project from --workspace (default: current working directory):
  - Claude Code: scans matching encoded project dirs across $CLAUDE_CONFIG_DIR, ~/.claude, and ~/.claude-personal
  - Antigravity: resolves project ID from --project-id, $ANTIGRAVITY_PROJECT_ID, or ~/.gemini/config/projects/*.json,
    calls ConversationService/ListConversations when available, and matches brain transcripts referencing the workspace.

Phase 1 (default) is strictly read-only on skills/plugins and writes only a compact digest.
Passing --mark-reviewed records reviewed sessions in <workspace>/.sal_reviewed.json after explicit user approval.
"""
import argparse
import json
import os
import re
import urllib.request
from pathlib import Path

DEFAULT_AGY_BRAIN = Path.home() / ".gemini/antigravity/brain"
DEFAULT_AGY_PROJECTS = Path.home() / ".gemini/config/projects"
ALERT_TERMS = (
    "DIFF ",
    "BAD ",
    "hold too short",
    "Traceback",
    "Invalid schema",
    "Error:",
    "ERROR:",
    "ModuleNotFoundError",
    "blackdetect",
    "freezedetect",
    "silencedetect",
    "NAVIGATION_NEEDS_PERMISSION",
)


def encode_claude_project(workspace: Path) -> str:
    return re.sub(r"[^A-Za-z0-9-]", "-", str(workspace))


def discover_claude_dirs(workspace: Path, explicit_dir: str) -> list[Path]:
    if explicit_dir:
        p = Path(explicit_dir).expanduser().resolve()
        return [p] if p.exists() else []
    slug = encode_claude_project(workspace)
    roots = []
    env_cfg = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    if env_cfg:
        roots.append(Path(env_cfg).expanduser())
    roots.extend([Path.home() / ".claude", Path.home() / ".claude-personal"])

    seen = set()
    dirs = []
    for root in roots:
        cand = (root / "projects" / slug).expanduser()
        if cand.exists() and str(cand.resolve()) not in seen:
            seen.add(str(cand.resolve()))
            dirs.append(cand)
    return dirs


def resolve_project_id(workspace: Path, explicit_id: str) -> str:
    if explicit_id:
        return explicit_id
    if DEFAULT_AGY_PROJECTS.exists():
        target_uri = workspace.as_uri().rstrip("/")
        target_path = str(workspace).rstrip("/")
        for p in sorted(DEFAULT_AGY_PROJECTS.glob("*.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            for res in d.get("projectResources", {}).get("resources", []):
                uri = str(res.get("folderUri", "")).rstrip("/")
                if uri == target_uri or uri == f"file://{target_path}":
                    return d.get("id", "")
    env_pid = os.environ.get("ANTIGRAVITY_PROJECT_ID", "").strip()
    if env_pid and env_pid != "outside-of-project":
        return env_pid
    return ""


def load_ledger(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"reviewed": {}}


def list_antigravity_project_ids(project_id: str) -> set[str]:
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    if not addr or not csrf or not project_id:
        return set()
    ids = set()
    page_token = ""
    for _ in range(5):
        payload = {"pageSize": 50, "projectId": project_id, "includeArchived": False}
        if page_token:
            payload["pageToken"] = page_token
        req = urllib.request.Request(
            f"http://{addr}/product.v1.ConversationService/ListConversations",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Connect-Protocol-Version": "1",
                "x-antigravity-csrf-token": csrf,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            break
        for c in data.get("conversations", []):
            cid = c.get("id")
            if cid:
                ids.add(cid)
        page_token = data.get("nextPageToken", "")
        if not page_token:
            break
    return ids


def scan_claude_file(path: Path) -> dict:
    user_msgs = []
    alerts = []
    lines = 0
    with path.open(encoding="utf-8", errors="replace") as f:
        for i, raw in enumerate(f, 1):
            lines = i
            try:
                d = json.loads(raw)
            except Exception:
                continue
            t = d.get("type")
            content = (d.get("message") or {}).get("content")
            if t == "user" and not d.get("isMeta"):
                if isinstance(content, str) and content.strip():
                    user_msgs.append((i, d.get("timestamp", "")[:19], content.strip()[:500]))
                elif isinstance(content, list):
                    texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
                    joined = "\n".join(x for x in texts if x.strip())
                    if joined:
                        user_msgs.append((i, d.get("timestamp", "")[:19], joined[:500]))
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "tool_result":
                            rc = str(c.get("content", ""))
                            if (c.get("is_error") or any(w in rc for w in ALERT_TERMS)) and "0 mismatches" not in rc and "mismatches: 0" not in rc:
                                alerts.append((i, rc[:320].replace("\n", " | ")))
    return {
        "key": f"claude:{path.stem}",
        "source": "claude-code",
        "session_id": path.stem,
        "path": str(path),
        "mtime": int(path.stat().st_mtime),
        "lines": lines,
        "user_msgs": user_msgs,
        "alerts": alerts[:25],
    }


def scan_agy_file(path: Path, project_conv_ids: set[str], current_conv_id: str, match_tokens: list[str]) -> dict | None:
    cid = path.parents[2].name
    if cid == current_conv_id:
        return None
    matched = cid in project_conv_ids
    user_msgs = []
    alerts = []
    lines = 0
    with path.open(encoding="utf-8", errors="replace") as f:
        for i, raw in enumerate(f, 1):
            lines = i
            if not matched and match_tokens:
                low = raw.lower()
                if any(tok in low for tok in match_tokens):
                    matched = True
            try:
                d = json.loads(raw)
            except Exception:
                continue
            t = d.get("type")
            c = d.get("content", "")
            if t == "USER_INPUT":
                txt = str(c).strip()
                user_msgs.append((i, d.get("created_at", "")[:19], txt[:500]))
            elif t in ("GENERIC", "SYSTEM_MESSAGE"):
                s = str(c)
                is_cmd_fail = s.startswith("Command exited with code ") and not s.startswith("Command exited with code 0")
                if (is_cmd_fail or any(w in s for w in ALERT_TERMS)) and "Showing lines" not in s and "0 mismatches" not in s and "mismatches: 0" not in s:
                    alerts.append((i, s[:320].replace("\n", " | ")))
    if not matched or not user_msgs:
        return None
    return {
        "key": f"agy:{cid}",
        "source": "antigravity",
        "session_id": cid,
        "path": str(path),
        "mtime": int(path.stat().st_mtime),
        "lines": lines,
        "user_msgs": user_msgs,
        "alerts": alerts[:25],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect compact digests of unreviewed conversations for any workspace.")
    parser.add_argument("--workspace", default="", help="Target project directory (defaults to current working directory)")
    parser.add_argument("--project-id", default="", help="Optional Antigravity project ID (auto-detected if omitted)")
    parser.add_argument("--claude-dir", default="", help="Optional explicit Claude Code project directory override")
    parser.add_argument("--agy-brain", default=str(DEFAULT_AGY_BRAIN))
    parser.add_argument("--keyword", action="append", default=[], help="Optional extra keyword to match unlinked Antigravity transcripts")
    parser.add_argument("--ledger", default="", help="Defaults to <workspace>/.sal_reviewed.json")
    parser.add_argument("--out", default="", help="Optional markdown digest output file")
    parser.add_argument("--mark-reviewed", nargs="*", default=None, help="Mark session keys or IDs as reviewed")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve() if args.workspace else Path.cwd().resolve()
    project_id = resolve_project_id(workspace, args.project_id)
    claude_dirs = discover_claude_dirs(workspace, args.claude_dir)

    ledger_path = Path(args.ledger).expanduser().resolve() if args.ledger else (workspace / ".sal_reviewed.json")
    ledger = load_ledger(ledger_path)
    reviewed = ledger.setdefault("reviewed", {})

    sessions = []
    for cdir in claude_dirs:
        for p in sorted(cdir.glob("*.jsonl")):
            sessions.append(scan_claude_file(p))

    agy_brain = Path(args.agy_brain).expanduser()
    project_conv_ids = list_antigravity_project_ids(project_id)
    current_cid = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "")

    # Match unlinked Antigravity sessions safely by exact workspace path, folder slug (when >= 5 chars), or explicit --keyword
    match_tokens = [str(workspace).lower()]
    if len(workspace.name) >= 5:
        match_tokens.append(f"/{workspace.name.lower()}/")
        match_tokens.append(workspace.name.lower())
    match_tokens.extend(k.lower() for k in args.keyword if k.strip())

    if agy_brain.exists():
        for p in sorted(agy_brain.glob("*/.system_generated/logs/transcript.jsonl")):
            item = scan_agy_file(p, project_conv_ids, current_cid, match_tokens)
            if item:
                sessions.append(item)

    if args.mark_reviewed is not None:
        targets = set(args.mark_reviewed)
        marked = 0
        for s in sessions:
            if s["key"] in targets or s["session_id"] in targets or "all" in targets:
                reviewed[s["key"]] = {"mtime": s["mtime"], "lines": s["lines"], "path": s["path"]}
                marked += 1
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
        print(f"MARKED_REVIEWED: {marked} session(s) -> {ledger_path}")
        return

    pending = []
    for s in sessions:
        prev = reviewed.get(s["key"])
        if not prev or s["lines"] > prev.get("lines", 0) or s["mtime"] > prev.get("mtime", 0):
            pending.append(s)

    if not pending:
        print(f"NO_NEW_SESSIONS (workspace={workspace.name}, project_id={project_id or 'none'})")
        return

    md = [
        f"# SAL Unreviewed Session Digest — `{workspace.name}`\n",
        f"- **Workspace:** `{workspace}`",
        f"- **Antigravity Project ID:** `{project_id or 'auto-not-found'}`",
        f"- **Claude Dirs Checked:** `{', '.join(str(d) for d in claude_dirs) or 'none'}`\n",
    ]
    for s in pending:
        prev_lines = reviewed.get(s["key"], {}).get("lines", 0)
        status = "UPDATED" if prev_lines else "NEW"
        md.append(f"## [{status}] `{s['key']}` ({s['source']}, {s['lines']} lines)")
        md.append(f"- **Path:** `{s['path']}`")
        md.append("### User Prompts")
        for ln, ts, txt in s["user_msgs"]:
            clean = txt.replace("\n", " ")
            md.append(f"- `L{ln}` ({ts}): {clean}")
        if s["alerts"]:
            md.append("### Errors / Alerts Sample")
            for ln, al in s["alerts"]:
                md.append(f"- `L{ln}`: `{al}`")
        md.append("")

    report = "\n".join(md)
    if args.out:
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")
        print(f"FOUND {len(pending)} session(s) -> wrote {out_path}")
    else:
        print(report)


if __name__ == "__main__":
    main()
