#!/usr/bin/env python3
"""Collate scrubbed handoff briefs for recent pending or usage-limit-hit Claude sessions."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

CLAUDE_PROJECTS = Path(r"\\?\C:\Users\patri\.claude\projects")
CLAUDE_DIR = Path(__file__).resolve().parent.parent
INDEX_JSONL = CLAUDE_DIR / "index.jsonl"
OUT_MD = CLAUDE_DIR / "HANDOFFS.md"

LIMIT_RE = re.compile(
    r"(usage limit|rate limit|100%|hit your limit|out of extra usage|quota exceeded|resets at|resets in|credit balance)",
    re.IGNORECASE,
)
PATH_SCRUB_RE = re.compile(r"[A-Za-z]:(?:\\\\|/)+Users(?:\\\\|/)+[^\\/\s\"']+", re.IGNORECASE)
UNIX_PATH_SCRUB_RE = re.compile(r"/(?:home|Users)/[^/\s\"']+")
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"hf_[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})"
)


def scrub(text: str | None) -> str:
    if not text:
        return ""
    s = PATH_SCRUB_RE.sub("~", text)
    s = UNIX_PATH_SCRUB_RE.sub("~", s)
    s = SECRET_RE.sub("[REDACTED]", s)
    return " ".join(s.split())


def extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            elif isinstance(item, str):
                parts.append(item)
        return " ".join(parts)
    return ""


def find_session_files() -> dict[str, Path]:
    found: dict[str, Path] = {}
    for pdir in CLAUDE_PROJECTS.iterdir():
        if not pdir.is_dir():
            continue
        for f in pdir.iterdir():
            if f.is_file() and f.suffix == ".jsonl":
                found[f.stem] = f
    return found


def extract_handoff(path: Path) -> dict[str, Any] | None:
    user_msgs: list[str] = []
    asst_msgs: list[str] = []
    last_role = ""
    limit_note = ""

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            typ = obj.get("type")
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else {}
            role = msg.get("role") or (typ if typ in ("user", "assistant") else "")
            if role == "user":
                txt = scrub(extract_text(msg.get("content", obj.get("content", ""))))
                if txt:
                    user_msgs.append(txt)
                    last_role = "user"
            elif role == "assistant":
                txt = scrub(extract_text(msg.get("content", obj.get("content", ""))))
                if txt:
                    asst_msgs.append(txt)
                last_role = "assistant"

            # Check tail/error lines for limit messages
            if typ in ("system", "error", "assistant") or obj.get("isApiErrorMessage"):
                raw_s = scrub(json.dumps(obj, ensure_ascii=False))
                if LIMIT_RE.search(raw_s):
                    limit_note = scrub(extract_text(msg.get("content", ""))) or raw_s[:260]

    if not limit_note and last_role != "user":
        return None

    return {
        "reason": "limit_hit" if limit_note else "ended_on_user",
        "limit_note": limit_note[:260],
        "first_user": user_msgs[0][:350] if user_msgs else "",
        "recent_users": [u[:400] for u in user_msgs[-3:]],
        "last_assistant": asst_msgs[-1][:600] if asst_msgs else "",
    }


def main() -> None:
    records = [
        json.loads(l)
        for l in INDEX_JSONL.read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    files = find_session_files()

    handoffs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for rec in records:
        if (rec.get("last_activity_utc") or "") < "2026-11-20":
            continue
        p = files.get(rec["session_id"])
        if not p:
            continue
        h = extract_handoff(p)
        if h:
            handoffs.append((rec, h))

    lines = [
        "# Claude Pending & Limit-Hit Handoffs (for Neon / Sol)",
        "",
        f"Generated from `Claude/index.jsonl` for sessions `>= 2026-11-20` that hit a usage/rate limit or ended on an unanswered user turn (**{len(handoffs)}** sessions).",
        "",
        "## Summary",
        "",
        "| Date (UTC) | Status | Project | Session ID | Title |",
        "|---|---|---|---|---|",
    ]
    for rec, h in handoffs:
        dt = rec["last_activity_utc"][:16].replace("T", " ")
        proj = rec.get("git_repo") or rec.get("project") or ""
        title = rec["title"].replace("|", "\\|")[:80]
        lines.append(f"| `{dt}` | `{h['reason']}` | {proj} | `{rec['session_id']}` | {title} |")

    lines.append("")
    for rec, h in handoffs:
        proj = rec.get("git_repo") or rec.get("project") or ""
        lines += [
            f"---",
            f"## {rec['title']}",
            f"- **Session ID**: `{rec['session_id']}`",
            f"- **Project / CWD**: `{proj}` (`{rec.get('cwd', '')}`)",
            f"- **Last Activity (UTC)**: `{rec['last_activity_utc']}` | **Model**: `{rec.get('model', '')}` | **Turns (U/A)**: `{rec['user_turns']}/{rec['assistant_turns']}`",
            f"- **Status**: `{h['reason']}`" + (f" — `{h['limit_note']}`" if h["limit_note"] else ""),
            "",
            f"**Initial Goal**: {h['first_user']}",
            "",
            "**Recent User Prompts**:",
        ]
        for idx, u in enumerate(h["recent_users"], 1):
            lines.append(f"{idx}. {u}")
        if h["last_assistant"]:
            lines += ["", f"**Last Assistant Output**: {h['last_assistant']}"]
        lines.append("")

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {len(handoffs)} handoffs -> {OUT_MD}")


if __name__ == "__main__":
    main()
