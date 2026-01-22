# Claude Code to Obsidian

Automatically export Claude Code sessions to your Obsidian vault as summarized markdown notes.

## Why?

When using [Claude Code](https://docs.anthropic.com/en/docs/claude-code) for programming tasks, sessions can contain valuable information: problem-solving approaches, code decisions, debugging steps, and implementation details. However, this knowledge disappears once you close the terminal.

This tool captures that knowledge by:
- Automatically exporting sessions when Claude Code exits
- Generating concise summaries (via local LLM or heuristics)
- Saving to your Obsidian vault with searchable metadata

Your programming sessions become a searchable knowledge base—useful for recalling past decisions, onboarding collaborators, or maintaining a development log.

## Prerequisites

- **Claude Code** installed and configured ([installation guide](https://docs.anthropic.com/en/docs/claude-code))
- **Python 3.8+**
- **Obsidian** vault (any location)
- **Ollama** (optional, for better summaries)

## Quick Install

```bash
git clone https://github.com/hagyro/claude-to-obsidian.git
cd claude-to-obsidian
python3 install.py
```

The installer will:
1. Ask for your Obsidian vault path
2. Install the export script to `~/.claude/scripts/`
3. Create a config file at `~/.claude/obsidian_export.json`
4. Add a hook to Claude Code settings for automatic export
5. Create the output folder in your vault

## How It Works

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Claude Code    │────▶│  Export Script   │────▶│  Obsidian Vault │
│  (session ends) │     │  (parses + LLM)  │     │  (markdown note)│
└─────────────────┘     └──────────────────┘     └─────────────────┘
```

1. **Session Storage**: Claude Code stores conversations in `~/.claude/projects/<project>/` as JSONL files
2. **Hook Trigger**: When you exit Claude Code (or it stops), the `Stop` hook runs
3. **Parsing**: The script extracts messages, tool calls, files touched, and commands run
4. **Summarization**: Ollama generates a summary (or heuristics if unavailable)
5. **Export**: A markdown note is saved to your vault with YAML frontmatter

## Example Output

A session creates a file like `2024-01-22_1530_my-project.md`:

```markdown
---
date: 2024-01-22
time: 15:30
project: "my-project"
project_path: "/Users/you/projects/my-project"
session_id: "abc123-def456"
duration: "45 min"
files_modified: 5
commands_run: 12
tags:
  - claude-code
  - session-log
---

# Claude Session: my-project

**Date**: 2024-01-22 15:30
**Duration**: 45 min
**Project**: [[my-project]]

---

## Summary

The user wanted to implement a REST API endpoint for user authentication.

- Created `auth.py` with JWT token generation and validation
- Added login/logout routes to `routes/api.py`
- Wrote unit tests covering token expiry and invalid credentials

The endpoint is working and all tests pass.

---

## Files Touched

- `auth.py` (created)
- `routes/api.py` (edited)
- `tests/test_auth.py` (created)
- `requirements.txt` (edited)
- `config.py` (read)
```

## Optional: Better Summaries with Ollama

Without Ollama, the script extracts key information heuristically (first user message, files changed, etc.). With Ollama, you get coherent natural language summaries.

```bash
# macOS
brew install ollama
ollama pull llama3.2
ollama serve   # keep running in background
```

The exporter automatically detects Ollama and uses it when available.

## Configuration

Edit `~/.claude/obsidian_export.json`:

```json
{
  "obsidian_vault": "/path/to/your/vault",
  "sessions_subfolder": "_Logs/Claude_Sessions",
  "ollama_model": "llama3.2",
  "ollama_url": "http://localhost:11434/api/generate",
  "ollama_timeout": 60
}
```

| Field | Description |
|-------|-------------|
| `obsidian_vault` | Absolute path to your Obsidian vault |
| `sessions_subfolder` | Folder within vault for session logs |
| `ollama_model` | Model name (try `mistral`, `phi3`, or `llama3.2`) |
| `ollama_timeout` | Seconds to wait for LLM response |

## Manual Export

To export the current session without exiting Claude Code:

```bash
python3 ~/.claude/scripts/export_session_to_obsidian.py "$PWD"
```

## Troubleshooting

**"No session found for: /path/to/project"**
- Claude Code hasn't created a session file yet. Have a conversation first.

**Summaries are heuristic-based (not LLM)**
- Ollama isn't running. Start it with `ollama serve`.
- Check if the model is pulled: `ollama list`

**Hook not triggering**
- Verify `~/.claude/settings.json` contains the `Stop` hook
- Check Claude Code is using the global settings (not project-level override)

## Uninstall

```bash
rm ~/.claude/scripts/export_session_to_obsidian.py
rm ~/.claude/obsidian_export.json
```

Then edit `~/.claude/settings.json` and remove the `Stop` hook entry containing `export_session_to_obsidian`.

## License

MIT
