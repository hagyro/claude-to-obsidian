#!/usr/bin/env python3
"""
Export Claude Code session to Obsidian vault as a summarized markdown note.

Reads configuration from ~/.claude/obsidian_export.json
"""

import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path
from typing import Optional

# Configuration file location
CONFIG_FILE = Path.home() / ".claude" / "obsidian_export.json"

def load_config() -> dict:
    """Load configuration from file."""
    if not CONFIG_FILE.exists():
        print(f"Config not found: {CONFIG_FILE}", file=sys.stderr)
        print("Run: python3 install.py", file=sys.stderr)
        sys.exit(1)

    with open(CONFIG_FILE) as f:
        return json.load(f)

# Load config
CONFIG = load_config()
OBSIDIAN_VAULT = Path(CONFIG["obsidian_vault"])
SESSIONS_FOLDER = OBSIDIAN_VAULT / CONFIG.get("sessions_subfolder", "_Logs/Claude_Sessions")
OLLAMA_URL = CONFIG.get("ollama_url", "http://localhost:11434/api/generate")
OLLAMA_MODEL = CONFIG.get("ollama_model", "llama3.2")
OLLAMA_TIMEOUT = CONFIG.get("ollama_timeout", 60)

# Claude Code projects directory (standard location)
CLAUDE_PROJECTS_DIR = Path.home() / ".claude" / "projects"


def encode_project_path(project_path: str) -> str:
    """Convert project path to Claude's encoded folder name."""
    return project_path.replace("/", "-").replace("_", "-")


def get_latest_session(project_path: str) -> Optional[Path]:
    """Find the most recent session file for a project."""
    encoded = encode_project_path(project_path)
    project_dir = CLAUDE_PROJECTS_DIR / encoded

    if not project_dir.exists():
        return None

    sessions = list(project_dir.glob("*.jsonl"))
    if not sessions:
        return None

    return max(sessions, key=lambda p: p.stat().st_mtime)


def parse_session(session_path: Path) -> dict:
    """Parse a session JSONL file and extract key information."""
    messages = []
    files_read = set()
    files_written = set()
    files_edited = set()
    commands_run = []
    project_path = None
    session_id = session_path.stem
    start_time = None
    end_time = None

    with open(session_path, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            if "timestamp" in entry:
                ts = entry["timestamp"]
                if isinstance(ts, str):
                    try:
                        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    except ValueError:
                        dt = None
                elif isinstance(ts, (int, float)):
                    dt = datetime.fromtimestamp(ts / 1000)
                else:
                    dt = None

                if dt:
                    if start_time is None:
                        start_time = dt
                    end_time = dt

            if "cwd" in entry and project_path is None:
                project_path = entry["cwd"]

            entry_type = entry.get("type", "")

            if entry_type == "user":
                msg = entry.get("message", {})
                content = msg.get("content", "")
                if isinstance(content, list):
                    text_parts = []
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                    content = "\n".join(text_parts)
                if content and not content.startswith("<command-"):
                    messages.append({"role": "user", "content": content[:1000]})

            elif entry_type == "assistant":
                msg = entry.get("message", {})
                content = msg.get("content", [])

                if isinstance(content, list):
                    for block in content:
                        if not isinstance(block, dict):
                            continue

                        if block.get("type") == "text":
                            text = block.get("text", "")
                            if text and len(messages) < 100:
                                messages.append({"role": "assistant", "content": text[:500]})

                        elif block.get("type") == "tool_use":
                            tool_name = block.get("name", "")
                            tool_input = block.get("input", {})

                            if tool_name == "Read":
                                fp = tool_input.get("file_path", "")
                                if fp:
                                    files_read.add(fp)
                            elif tool_name == "Write":
                                fp = tool_input.get("file_path", "")
                                if fp:
                                    files_written.add(fp)
                            elif tool_name == "Edit":
                                fp = tool_input.get("file_path", "")
                                if fp:
                                    files_edited.add(fp)
                            elif tool_name == "Bash":
                                cmd = tool_input.get("command", "")
                                desc = tool_input.get("description", "")
                                if cmd and len(commands_run) < 30:
                                    commands_run.append({
                                        "command": cmd[:200],
                                        "description": desc
                                    })

    return {
        "session_id": session_id,
        "project_path": project_path,
        "start_time": start_time,
        "end_time": end_time,
        "messages": messages,
        "files_read": sorted(files_read),
        "files_written": sorted(files_written),
        "files_edited": sorted(files_edited),
        "commands_run": commands_run,
    }


def extract_project_name(project_path: str) -> str:
    """Extract a clean project name from the full path."""
    if not project_path:
        return "Unknown"
    return Path(project_path).name


def call_ollama(prompt: str) -> Optional[str]:
    """Call Ollama API for text generation."""
    try:
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.3, "num_predict": 500}
        }

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            OLLAMA_URL,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "").strip()

    except Exception as e:
        print(f"Ollama unavailable: {e}", file=sys.stderr)
        return None


def generate_conversation_text(session_data: dict) -> str:
    """Generate a condensed text representation of the conversation."""
    parts = []
    parts.append(f"Project: {extract_project_name(session_data['project_path'])}")
    parts.append(f"Files created: {', '.join(Path(f).name for f in session_data['files_written'][:5]) or 'none'}")
    parts.append(f"Files edited: {', '.join(Path(f).name for f in session_data['files_edited'][:5]) or 'none'}")

    if session_data["commands_run"]:
        cmd_descs = [c["description"] or c["command"][:50] for c in session_data["commands_run"][:5]]
        parts.append(f"Commands: {', '.join(cmd_descs)}")

    parts.append("\n--- Conversation ---\n")

    for msg in session_data["messages"][:30]:
        role = "User" if msg["role"] == "user" else "Claude"
        content = msg["content"][:300]
        parts.append(f"{role}: {content}")

    return "\n".join(parts)


def generate_llm_summary(session_data: dict) -> Optional[str]:
    """Generate a summary using Ollama."""
    conversation_text = generate_conversation_text(session_data)
    if len(conversation_text) > 6000:
        conversation_text = conversation_text[:6000] + "\n[truncated]"

    prompt = f"""Summarize this Claude Code programming session concisely. Focus on:
1. What the user wanted to accomplish (1 sentence)
2. What was done (2-3 bullet points of key actions)
3. The outcome (1 sentence)

Be direct and technical. No preamble.

Session:
{conversation_text}

Summary:"""

    return call_ollama(prompt)


def generate_heuristic_summary(session_data: dict) -> str:
    """Generate a structured summary using heuristics (fallback)."""
    initial_request = ""
    for msg in session_data["messages"]:
        if msg["role"] == "user":
            initial_request = msg["content"]
            break

    outcomes = []
    for msg in reversed(session_data["messages"]):
        if msg["role"] == "assistant" and len(msg["content"]) > 50:
            outcomes.append(msg["content"])
            if len(outcomes) >= 2:
                break

    summary_parts = []

    if initial_request:
        summary_parts.append(f"**Initial Request**: {initial_request[:300]}...")

    if session_data["files_written"]:
        summary_parts.append("\n**Files Created**:")
        for f in session_data["files_written"][:10]:
            summary_parts.append(f"- `{Path(f).name}`")

    if session_data["files_edited"]:
        summary_parts.append("\n**Files Modified**:")
        for f in session_data["files_edited"][:10]:
            summary_parts.append(f"- `{Path(f).name}`")

    if session_data["commands_run"]:
        summary_parts.append("\n**Commands Executed**:")
        for cmd in session_data["commands_run"][:10]:
            desc = cmd.get("description", "")
            if desc:
                summary_parts.append(f"- {desc}")
            else:
                summary_parts.append(f"- `{cmd['command'][:80]}`")

    if outcomes:
        summary_parts.append("\n**Key Outcomes**:")
        for outcome in reversed(outcomes):
            clean = outcome.replace("\n", " ").strip()[:200]
            summary_parts.append(f"- {clean}...")

    return "\n".join(summary_parts)


def generate_summary(session_data: dict) -> str:
    """Generate summary using Ollama, with heuristic fallback."""
    llm_summary = generate_llm_summary(session_data)
    if llm_summary:
        return llm_summary
    print("Using heuristic summary (Ollama unavailable)", file=sys.stderr)
    return generate_heuristic_summary(session_data)


def format_obsidian_note(session_data: dict, summary: str) -> str:
    """Format session data as an Obsidian markdown note."""
    project_name = extract_project_name(session_data["project_path"])
    start_time = session_data["start_time"]
    end_time = session_data["end_time"]

    duration = ""
    if start_time and end_time:
        delta = end_time - start_time
        minutes = int(delta.total_seconds() / 60)
        if minutes < 60:
            duration = f"{minutes} min"
        else:
            hours = minutes // 60
            mins = minutes % 60
            duration = f"{hours}h {mins}m"

    frontmatter = [
        "---",
        f"date: {start_time.strftime('%Y-%m-%d') if start_time else 'unknown'}",
        f"time: {start_time.strftime('%H:%M') if start_time else 'unknown'}",
        f"project: \"{project_name}\"",
        f"project_path: \"{session_data['project_path']}\"",
        f"session_id: \"{session_data['session_id']}\"",
        f"duration: \"{duration}\"",
        f"files_modified: {len(session_data['files_edited']) + len(session_data['files_written'])}",
        f"commands_run: {len(session_data['commands_run'])}",
        "tags:",
        "  - claude-code",
        "  - session-log",
        "---",
    ]

    body = [
        f"# Claude Session: {project_name}",
        "",
        f"**Date**: {start_time.strftime('%Y-%m-%d %H:%M') if start_time else 'Unknown'}",
        f"**Duration**: {duration if duration else 'Unknown'}",
        f"**Project**: [[{project_name}]]",
        "",
        "---",
        "",
        "## Summary",
        "",
        summary,
        "",
        "---",
        "",
        "## Files Touched",
        "",
    ]

    all_files = set(session_data["files_read"]) | set(session_data["files_written"]) | set(session_data["files_edited"])
    if all_files:
        for f in sorted(all_files)[:20]:
            status = []
            if f in session_data["files_read"]:
                status.append("read")
            if f in session_data["files_written"]:
                status.append("created")
            if f in session_data["files_edited"]:
                status.append("edited")
            body.append(f"- `{Path(f).name}` ({', '.join(status)})")
    else:
        body.append("*No files touched*")

    return "\n".join(frontmatter) + "\n\n" + "\n".join(body)


def export_session(project_path: Optional[str] = None) -> Optional[str]:
    """Export a session to Obsidian."""
    if project_path is None:
        project_path = os.getcwd()

    session_file = get_latest_session(project_path)
    if not session_file:
        print(f"No session found for: {project_path}", file=sys.stderr)
        return None

    session_data = parse_session(session_file)
    if not session_data["messages"]:
        print("Session appears empty, skipping export", file=sys.stderr)
        return None

    summary = generate_summary(session_data)
    note_content = format_obsidian_note(session_data, summary)

    start_time = session_data["start_time"] or datetime.now()
    project_name = extract_project_name(session_data["project_path"])
    filename = f"{start_time.strftime('%Y-%m-%d_%H%M')}_{project_name}.md"

    SESSIONS_FOLDER.mkdir(parents=True, exist_ok=True)
    output_path = SESSIONS_FOLDER / filename

    with open(output_path, "w") as f:
        f.write(note_content)

    print(f"Exported session to: {output_path}")
    return str(output_path)


def main():
    """Main entry point."""
    project_path = sys.argv[1] if len(sys.argv) > 1 else None
    result = export_session(project_path)
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
