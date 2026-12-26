"""Offline checks for user-global DAPS rule management; never uses the real home."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT = Path(os.environ.get("DAPS_TEST_ROOT", ROOT.parent / "工作产物" / "DAPS" / "本地回归" / "测试")) / "安装规则"
TEST_ROOT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "skills" / "daps" / "scripts"))
import art_rules


template = (ROOT / "rules" / "daps-art.md").read_text(encoding="utf-8")
assert template.split("---\n", 2)[2].strip() == art_rules.RULES.strip()
assert "必须动骨全开" in art_rules.RULES and "禁止只用部分" in art_rules.RULES
assert "Enable all existing dynamic bones" in art_rules.RULES and "simplify" in art_rules.RULES
assert "本次任务使用顶点动画" in art_rules.RULES and "explicit permission for the current task" in art_rules.RULES


with TemporaryDirectory(dir=TEST_ROOT) as temporary:
    base = Path(temporary)
    home = base / "synthetic-home"
    home.mkdir()
    env = dict(os.environ)
    env.update({key: str(base) for key in ("TEMP", "TMP", "TMPDIR", "DAPS_TEST_ROOT")})
    env.update({"HOME": str(home), "USERPROFILE": str(home),
                "CODEX_HOME": str(home / "codex-custom"),
                "CLAUDE_CONFIG_DIR": str(home / "claude-custom"),
                "GEMINI_CLI_HOME": str(home),
                "DSH_HOME": str(home / "dsh-custom"),
                "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})

    expected = {
        "codex": home / "codex-custom" / "AGENTS.md",
        "claude": home / "claude-custom" / "CLAUDE.md",
        "gemini": home / ".gemini" / "GEMINI.md",
        "antigravity": home / ".gemini" / "AGENTS.md",
        "dsh": home / "dsh-custom" / "AGENTS.md",
    }
    for client, path in expected.items():
        assert art_rules.rule_path(client, env) == path
        assert art_rules.check(client, env)["state"] == "absent"
        first = art_rules.install(client, env)
        assert first["state"] == "current" and first["action"] == "created"
        raw = path.read_bytes()
        assert b"DAPS ART RULES BEGIN" in raw
        assert art_rules.RULES in raw.decode("utf-8-sig").replace("\r\n", "\n")
        assert art_rules.install(client, env)["action"] == "unchanged"
        assert path.read_bytes() == raw
        assert art_rules.remove(client, env)["action"] == "removed"
        assert path.read_bytes() == b""
    assert art_rules.rule_path("agy", env) == expected["antigravity"]

    # A caller can roll back an installation without losing earlier text.
    target = expected["claude"]
    target.write_bytes(b"my own instructions\n")
    before = art_rules.capture("claude", env)
    art_rules.install("claude", env)
    after = art_rules.capture("claude", env)
    art_rules.restore(before, after)
    assert target.read_bytes() == b"my own instructions\n", repr(target.read_bytes())
    art_rules.install("claude", env)
    after = art_rules.capture("claude", env)
    target.write_bytes(target.read_bytes() + b"other writer\n")
    try:
        art_rules.restore(before, after)
        raise AssertionError("concurrent edit overwritten")
    except ValueError:
        pass
    art_rules.remove("claude", env)

    # Preserve foreign text, BOM, CRLF and a missing final newline byte for byte.
    target = expected["codex"]
    for original in (b"user guidance\n", b"\xef\xbb\xbfuser guidance\r\n", b"user guidance"):
        target.write_bytes(original)
        art_rules.install("codex", env)
        assert target.read_bytes().startswith(original)
        assert art_rules.remove("codex", env)["state"] == "absent"
        assert target.read_bytes() == original
    target.write_bytes(b"user guidance")
    art_rules.install("codex", env)
    target.write_bytes(target.read_bytes() + b"later content\n")
    art_rules.remove("codex", env)
    assert target.read_bytes() == b"user guidance\nlater content\n"

    # The global Codex override is the effective file when non-empty.
    override = target.with_name("AGENTS.override.md")
    override.write_text("driver override\n", encoding="utf-8")
    assert art_rules.rule_path("codex", env) == override
    art_rules.install("codex", env)
    assert target.read_bytes() == b"user guidance\nlater content\n"
    assert "DAPS ART RULES BEGIN" in override.read_text(encoding="utf-8")
    art_rules.remove("codex", env)
    override.unlink()

    # An intact old block can be updated without touching surrounding text.
    target.write_bytes(b"my text\n")
    art_rules.install("codex", env)
    target.write_bytes(target.read_bytes().replace("禁止偷懒".encode(), "旧版规则".encode()))
    assert art_rules.check("codex", env)["state"] == "outdated"
    assert art_rules.install("codex", env)["action"] == "updated"
    assert art_rules.check("codex", env)["state"] == "current"
    art_rules.remove("codex", env)
    assert target.read_bytes() == b"my text\n"

    # Gemini's configured context filename takes precedence over the default.
    settings = home / ".gemini" / "settings.json"
    settings.write_text(json.dumps({"context": {"fileName": "GLOBAL.md"}}), encoding="utf-8")
    assert art_rules.rule_path("gemini", env) == settings.with_name("GLOBAL.md")
    settings.write_text(json.dumps({"context": {"fileName": "settings.json"}}), encoding="utf-8")
    original_settings = settings.read_bytes()
    try:
        art_rules.install("gemini", env)
        raise AssertionError("rule manager wrote into a JSON configuration")
    except ValueError:
        pass
    assert settings.read_bytes() == original_settings
    settings.write_text(json.dumps({"context": {"fileName": "../escape.md"}}), encoding="utf-8")
    try:
        art_rules.install("gemini", env)
        raise AssertionError("unsafe Gemini path accepted")
    except ValueError:
        pass

    # Damaged or duplicate markers cannot be silently replaced.
    broken = expected["dsh"]
    broken.write_text("private\n<!-- DAPS ART RULES BEGIN sep=0 -->\n", encoding="utf-8")
    before = broken.read_bytes()
    assert art_rules.check("dsh", env)["state"] == "damaged"
    try:
        art_rules.install("dsh", env)
        raise AssertionError("damaged block accepted")
    except ValueError:
        pass
    assert broken.read_bytes() == before

    # A failed atomic replacement leaves the original byte sequence in place.
    broken.write_bytes(b"private\n")
    old_replace = art_rules._atomic_replace
    def fail_replace(*_args):
        raise OSError("simulated write failure")
    art_rules._atomic_replace = fail_replace
    try:
        try:
            art_rules.install("dsh", env)
            raise AssertionError("failure did not propagate")
        except OSError:
            pass
        assert broken.read_bytes() == b"private\n"
    finally:
        art_rules._atomic_replace = old_replace

    # A user-owned symlink never becomes a rule write target.
    link = home / "linked-dsh"
    try:
        link.symlink_to(home / "dsh-custom", target_is_directory=True)
    except (OSError, NotImplementedError):
        pass
    else:
        linked_env = dict(env, DSH_HOME=str(link))
        try:
            art_rules.install("dsh", linked_env)
            raise AssertionError("linked home accepted")
        except ValueError:
            pass

    # The shipped Skill script is itself the explicit CLI entry point.
    cli = subprocess.run([sys.executable, "-B", ROOT / "skills/daps/scripts/art_rules.py",
                          "check", "--client", "antigravity"],
                         env=env, capture_output=True, encoding="utf-8", timeout=20)
    assert cli.returncode == 0, cli.stderr
    assert json.loads(cli.stdout)["state"] == "absent"
    for operation, wanted in (("install", "current"), ("remove", "absent")):
        cli = subprocess.run([sys.executable, "-B", ROOT / "skills/daps/scripts/art_rules.py",
                              operation, "--client", "agy"],
                             env=env, capture_output=True, encoding="utf-8", timeout=20)
        assert cli.returncode == 0, cli.stderr
        assert json.loads(cli.stdout)["state"] == wanted

print("DAPS global rules: 5 clients, effective paths, exact preservation, damaged guards, rollback and isolated CLI")
