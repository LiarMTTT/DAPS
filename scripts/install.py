"""Install DAPS from this checkout and add the art rules to the chosen client."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "daps" / "scripts"))
import art_rules


def commands(client):
    # Register this exact source directory so the installer and plugin use one revision.
    if client in ("codex", "claude"):
        verb = "add" if client == "codex" else "install"
        return [[client, "plugin", "marketplace", "add", "./"],
                [client, "plugin", verb, "daps@daps"]]
    if client == "agy":
        return [["agy", "plugin", "validate", "."], ["agy", "plugin", "install", "."]]
    raise ValueError("Unsupported plugin client")


def install(client, *, dry_run=False):
    steps = commands(client)
    state = art_rules.check(client)
    if state["state"] == "damaged":
        raise ValueError(state["error"])
    if dry_run:
        return {"steps": steps, "directory": str(ROOT), "rule": state, "dry_run": True}
    executable = shutil.which(client)
    if not executable:
        raise ValueError(f"{client} CLI not found. No changes made.")
    before = art_rules.capture(client)
    # Never use the shell or a command string supplied by the project.
    subprocess.run([executable, *steps[0][1:]], cwd=ROOT, check=True)
    if before != art_rules.capture(client):
        raise ValueError("Global rules changed during setup. Check them and retry.")
    rule = art_rules.install(client)
    after = art_rules.capture(client)
    try:
        if rule["state"] != "current":
            raise ValueError("DAPS rules were not written correctly")
        subprocess.run([executable, *steps[1][1:]], cwd=ROOT, check=True)
    except (ValueError, OSError, subprocess.CalledProcessError, KeyboardInterrupt):
        if before != after:
            art_rules.restore(before, after)
        raise
    if art_rules.check(client)["state"] != "current":
        raise ValueError("Plugin command completed. Check the global art rules before use.")
    return {"client": client, "rule": rule, "restart_session": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("client", choices=("codex", "claude", "agy"))
    parser.add_argument("--dry-run", action="store_true", help="Show commands and rule path without writing")
    args = parser.parse_args()
    try:
        result = install(args.client, dry_run=args.dry_run)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\nCheck any partial marketplace or plugin registration in the client.\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
