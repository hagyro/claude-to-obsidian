#!/usr/bin/env python3
"""
Install Claude Code to Obsidian session exporter.

Usage: python3 install.py
"""

import json
import shutil
import sys
from pathlib import Path

CLAUDE_DIR = Path.home() / ".claude"
SCRIPTS_DIR = CLAUDE_DIR / "scripts"
CONFIG_FILE = CLAUDE_DIR / "obsidian_export.json"
SETTINGS_FILE = CLAUDE_DIR / "settings.json"


def main():
    print("=" * 50)
    print("Claude Code -> Obsidian Session Exporter")
    print("=" * 50)
    print()

    # Ask for vault path
    default_vault = Path.home() / "Documents" / "Obsidian"
    vault_input = input(f"Enter your Obsidian vault path [{default_vault}]: ").strip()
    vault_path = Path(vault_input) if vault_input else default_vault

    if not vault_path.exists():
        print(f"Warning: Path does not exist: {vault_path}")
        create = input("Create it? [y/N]: ").strip().lower()
        if create == "y":
            vault_path.mkdir(parents=True, exist_ok=True)
        else:
            print("Aborted.")
            sys.exit(1)

    # Create directories
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

    # Copy export script
    script_src = Path(__file__).parent / "export_session.py"
    script_dst = SCRIPTS_DIR / "export_session_to_obsidian.py"
    shutil.copy(script_src, script_dst)
    script_dst.chmod(0o755)
    print(f"Installed script: {script_dst}")

    # Create config
    config = {
        "obsidian_vault": str(vault_path),
        "sessions_subfolder": "_Logs/Claude_Sessions",
        "ollama_model": "llama3.2",
        "ollama_url": "http://localhost:11434/api/generate",
        "ollama_timeout": 60
    }

    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)
    print(f"Created config: {CONFIG_FILE}")

    # Update Claude Code settings
    settings = {}
    if SETTINGS_FILE.exists():
        with open(SETTINGS_FILE) as f:
            settings = json.load(f)

    # Add hook
    if "hooks" not in settings:
        settings["hooks"] = {}

    stop_hook = {
        "hooks": [{
            "type": "command",
            "command": f"python3 {script_dst} \"$PWD\"",
            "timeout": 60
        }]
    }

    if "Stop" not in settings["hooks"]:
        settings["hooks"]["Stop"] = [stop_hook]
    else:
        # Check if hook already exists
        existing = settings["hooks"]["Stop"]
        has_export = any(
            "export_session_to_obsidian" in str(h.get("hooks", []))
            for h in existing
        )
        if not has_export:
            settings["hooks"]["Stop"].append(stop_hook)

    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=2)
    print(f"Updated settings: {SETTINGS_FILE}")

    # Create output folder in Obsidian
    sessions_folder = vault_path / "_Logs" / "Claude_Sessions"
    sessions_folder.mkdir(parents=True, exist_ok=True)
    print(f"Created folder: {sessions_folder}")

    print()
    print("=" * 50)
    print("Installation complete!")
    print("=" * 50)
    print()
    print("Sessions will automatically export when Claude Code exits.")
    print()
    print("For LLM-powered summaries, install Ollama:")
    print("  brew install ollama")
    print("  ollama pull llama3.2")
    print("  ollama serve")
    print()
    print("Without Ollama, heuristic summaries will be used.")


if __name__ == "__main__":
    main()
