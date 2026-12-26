"""Manage DAPS's plain-text user-global art rule in supported agent clients.

No rule is written merely because this module is imported or a Skill is loaded.
Run ``python art_rules.py install --client CLIENT`` explicitly, or call install().
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


CLIENTS = ("codex", "claude", "gemini", "antigravity", "agy", "dsh")
BEGIN_RE = re.compile(r"<!-- DAPS ART RULES BEGIN sep=([01]) -->")
BEGIN_PREFIX = "<!-- DAPS ART RULES BEGIN"
END = "<!-- DAPS ART RULES END -->"

RULES = """# DAPS art production rules / DAPS 美术制作规则

- 禁止偷懒或跳过必要的逐部位观察与原图对照。缺少证据时停下并说明。Do not skip part-by-part observation or source comparison. Stop and report missing evidence.
- 禁止用脚本构造网格、自写几何脚本，或让 Blender 控制台、MCP、其他工具代跑这类脚本。构建美术资产只能使用 DAPS 自带且已核对的方法，以及用户自己已经安装的可靠 Skill、插件和扩展。DAPS 内置的已有网格单部位拟合方法可以按其核对流程使用。Never construct meshes with scripts, write geometry-generation scripts, or run them through a Blender console, MCP, or another tool. Build art assets only with verified DAPS methods and reliable Skills, plugins, or extensions already installed by the user. DAPS's verified single-part fitting methods for an existing mesh remain available.
- 头部拟合与身体拟合一次只做一侧，另一侧只读并保持原样。每步核对，失败撤回本步并从已验证的回退点恢复。Fit either the head or the body in one transaction. Keep the other side read-only. Compare each step and roll back failed changes to a verified checkpoint.
- 进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。 Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.
- 未经用户明确允许本次任务使用顶点动画，严禁提出、试做、制作、烘焙或交付顶点动画。允许正常骨骼蒙皮。Never propose, test, create, bake or deliver vertex animation without explicit permission for the current task. Normal skeletal skinning is allowed.
- 只读测量、检查和报告脚本可以使用，但不得借此生成或修改美术资产。Read-only measurement and checking scripts are allowed. Do not use them to generate or alter art assets."""


def _environment(env):
    return os.environ if env is None else env


def _absolute(raw, label):
    if not raw or not Path(raw).is_absolute():
        raise ValueError(f"{label} must be an absolute directory path")
    return Path(os.path.abspath(raw))


def _home(env):
    raw = env.get("USERPROFILE") if os.name == "nt" else env.get("HOME")
    raw = raw or env.get("HOME") or env.get("USERPROFILE") or str(Path.home())
    return _absolute(raw, "user home")


def _configured_root(env, name, fallback):
    raw = env.get(name)
    return _absolute(raw, name) if raw and raw.strip() else fallback


def _linked(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    # Windows cloud placeholders also carry a reparse flag. Only links and
    # junctions redirect a write; do not reject ordinary OneDrive placeholders.
    return getattr(info, "st_reparse_tag", None) in (0xA000000C, 0xA0000003)


def _guard_path(path):
    for part in (*reversed(path.parents), path):
        if _linked(part):
            raise ValueError(f"Refusing linked rule path: {part}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Rule path is not a regular file: {path}")


def _gemini_filename(root):
    settings = root / "settings.json"
    _guard_path(settings)
    if not settings.exists():
        return "GEMINI.md"
    try:
        data = json.loads(settings.read_text(encoding="utf-8-sig"))
        names = data.get("context", {}).get("fileName", "GEMINI.md")
    except (UnicodeError, json.JSONDecodeError, AttributeError, TypeError) as exc:
        raise ValueError(f"Cannot safely determine Gemini context filename: {settings}") from exc
    if isinstance(names, str):
        names = [names]
    if not isinstance(names, list) or not names:
        raise ValueError("Gemini context.fileName must contain a filename")
    if not all(isinstance(x, str) and x and x not in (".", "..")
               and Path(x).name == x and "/" not in x and "\\" not in x for x in names):
        raise ValueError("Gemini context.fileName contains an unsafe filename")
    selected = "GEMINI.md" if "GEMINI.md" in names else names[0]
    if ":" in selected or Path(selected).suffix.casefold() not in (".md", ".mdx", ".txt", ".markdown"):
        raise ValueError("Gemini context.fileName must point to a text instructions file")
    return selected


def rule_path(client, env=None):
    """Resolve the documented user-global file, respecting client home overrides."""
    if client not in CLIENTS:
        raise ValueError(f"Unsupported client: {client}")
    env = _environment(env)
    home = _home(env)
    if client == "codex":
        root = _configured_root(env, "CODEX_HOME", home / ".codex")
        override = root / "AGENTS.override.md"
        _guard_path(override)
        # Codex loads only the first non-empty global file.
        if override.is_file() and override.stat().st_size:
            return override
        return root / "AGENTS.md"
    if client == "claude":
        return _configured_root(env, "CLAUDE_CONFIG_DIR", home / ".claude") / "CLAUDE.md"
    if client == "gemini":
        root = _configured_root(env, "GEMINI_CLI_HOME", home) / ".gemini"
        return root / _gemini_filename(root)
    if client in ("antigravity", "agy"):
        return home / ".gemini" / "AGENTS.md"
    return _configured_root(env, "DSH_HOME", home / ".dsh") / "AGENTS.md"


def _read(path):
    _guard_path(path)
    if not path.exists():
        return b"", "", b"", "\n", False
    raw = path.read_bytes()
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    try:
        body = raw[len(bom):].decode("utf-8")
    except UnicodeError as exc:
        raise ValueError(f"Rule file is not UTF-8: {path}") from exc
    if "\x00" in body:
        raise ValueError(f"Rule file contains NUL bytes: {path}")
    newline = "\r\n" if "\r\n" in body else "\n"
    return raw, body, bom, newline, True


def _span(body, newline):
    starts = list(BEGIN_RE.finditer(body))
    if body.count(BEGIN_PREFIX) != len(starts) or body.count(END) != len(starts) or len(starts) > 1:
        raise ValueError("DAPS rule markers are incomplete or duplicated; refusing to edit")
    if not starts:
        return None
    match = starts[0]
    end_at = body.find(END, match.end())
    if end_at < 0 or (match.start() and body[match.start()-1] != "\n"):
        raise ValueError("DAPS rule markers are damaged; refusing to edit")
    after = end_at + len(END)
    if body.startswith("\r\n", after):
        after += 2
    elif body.startswith("\n", after):
        after += 1
    elif after != len(body):
        raise ValueError("DAPS rule end marker is damaged; refusing to edit")
    sep = int(match.group(1))
    if sep and not body[:match.start()].endswith(newline):
        raise ValueError("DAPS rule separator is damaged; refusing to edit")
    return match.start(), after, sep


def _block(newline, sep):
    return (f"<!-- DAPS ART RULES BEGIN sep={sep} -->" + newline
            + RULES.replace("\n", newline) + newline + END + newline)


def check(client, env=None):
    """Read-only status for bus/native integrations: absent/current/outdated/damaged."""
    path = rule_path(client, env)
    try:
        _, body, _, newline, exists = _read(path)
        span = _span(body, newline)
    except ValueError as exc:
        return {"client": client, "path": str(path), "state": "damaged",
                "installed": False, "error": str(exc)}
    state = "absent" if span is None else (
        "current" if body[span[0]:span[1]] == _block(newline, span[2]) else "outdated")
    return {"client": client, "path": str(path), "state": state,
            "installed": span is not None, "file_exists": exists}


def _atomic_replace(path, data, existed, expected):
    _guard_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _guard_path(path)
    fd, temporary = tempfile.mkstemp(prefix=".daps-art-rules-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            if existed:
                os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        current, _, _, _, present = _read(path)
        if present != existed or current != expected:
            raise ValueError("Global instructions changed during writing. Please retry.")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _change(client, operation, env=None):
    path = rule_path(client, env)
    raw, body, bom, newline, existed = _read(path)
    span = _span(body, newline)
    if operation == "install":
        if span is None:
            sep = int(bool(body) and not body.endswith(("\n", "\r")))
            changed = body + (newline if sep else "") + _block(newline, sep)
            action = "created" if not existed else "added"
        else:
            changed = body[:span[0]] + _block(newline, span[2]) + body[span[1]:]
            action = "updated"
    elif operation == "remove":
        if span is None:
            return {**check(client, env), "action": "unchanged"}
        start, stop, sep = span
        before = body[:start]
        after = body[stop:]
        # The inserted separator restored the original no-final-newline case
        # only while our block remained last. Keep it if a user later appended
        # text, so their new line cannot become joined to the original one.
        changed = before[:-len(newline)] if sep and not after else before
        changed += after
        action = "removed"
    else:
        raise ValueError(f"Unsupported operation: {operation}")
    data = bom + changed.encode("utf-8")
    if data != raw:
        _atomic_replace(path, data, existed, raw)
    else:
        action = "unchanged"
    return {**check(client, env), "action": action}


def install(client, env=None):
    """Explicitly add or update only the marked DAPS block."""
    return _change(client, "install", env)


def remove(client, env=None):
    """Explicitly remove only the marked DAPS block."""
    return _change(client, "remove", env)


def capture(client, env=None):
    """Capture an exact, validated file snapshot before a multi-step install.

    Keep this result in memory. Never write it to logs or a release artifact.
    """
    path = rule_path(client, env)
    raw, body, _, newline, existed = _read(path)
    _span(body, newline)
    return {"path": path, "data": raw, "existed": existed}


def restore(before, after):
    """Undo a rule install only if its resulting bytes remain untouched.

    ``before`` and ``after`` are capture() results around the installation.
    A concurrent user edit causes refusal instead of overwriting their work.
    """
    if before["path"] != after["path"]:
        raise ValueError("Rule path changed during installation; refusing rollback")
    path = before["path"]
    raw, _, _, _, existed = _read(path)
    if raw != after["data"] or existed != after["existed"]:
        raise ValueError("Rule changed after installation; refusing rollback")
    if before["existed"]:
        if raw != before["data"]:
            _atomic_replace(path, before["data"], True, raw)
    elif existed:
        _guard_path(path)
        path.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=("check", "install", "remove"))
    parser.add_argument("--client", required=True, choices=CLIENTS)
    args = parser.parse_args(argv)
    try:
        result = {"check": check, "install": install, "remove": remove}[args.operation](args.client)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["state"] != "damaged" else 1


if __name__ == "__main__":
    sys.exit(main())
