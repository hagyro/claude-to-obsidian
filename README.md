# Claude Code to Obsidian

Automatically export Claude Code sessions to your Obsidian vault as summarized markdown notes.

## Features

- Automatic export when Claude Code sessions end
- LLM-powered summaries via Ollama (with heuristic fallback)
- YAML frontmatter for Obsidian metadata queries
- Tracks files read/created/edited and commands run

## Quick Install

```bash
git clone https://github.com/hagyro/claude-to-obsidian.git
cd claude-to-obsidian
python3 install.py
```

The installer will ask for your Obsidian vault path and configure everything.

## Optional: Better Summaries with Ollama

For AI-powered summaries instead of heuristic extraction:

```bash
# macOS
brew install ollama
ollama pull llama3.2
ollama serve
```

The exporter will automatically use Ollama when available, falling back to heuristic summaries otherwise.

## What Gets Exported

Each session creates a markdown file like `2024-01-22_1530_my-project.md`:

```yaml
---
date: 2024-01-22
time: 15:30
project: "my-project"
duration: "45 min"
files_modified: 5
commands_run: 12
tags:
  - claude-code
  - session-log
---
```

With a summary section and list of files touched.

## Configuration

Edit `~/.claude/obsidian_export.json`:

```json
{
  "obsidian_vault": "/path/to/your/vault",
  "sessions_subfolder": "_Logs/Claude_Sessions",
  "ollama_model": "llama3.2"
}
```

## Manual Export

To export the current session manually:

```bash
python3 ~/.claude/scripts/export_session_to_obsidian.py
```

## Uninstall

```bash
rm ~/.claude/scripts/export_session_to_obsidian.py
rm ~/.claude/obsidian_export.json
```

Then remove the `Stop` hook from `~/.claude/settings.json`.

## License

MIT
