"""Offline client manifest and DSH installation regression checks."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT = Path(os.environ.get("DAPS_TEST_ROOT", ROOT.parent / "工作产物" / "DAPS" / "本地回归" / "测试"))
TEST_ROOT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
from release import metadata, tree

files = tree()
versions, _ = metadata(files)
assert len(versions) == 15 and {"daps", "daps-character-controls"} <= versions.keys()
for client in ("antigravity", "claude", "codex"):
    data = json.loads((ROOT / f".{client}-plugin/plugin.json").read_text(encoding="utf-8"))
    assert data["name"] == "daps" and data["version"] == versions["daps"], client
    assert (ROOT / data.get("skills", "skills")).resolve() == ROOT / "skills", client

with TemporaryDirectory(dir=TEST_ROOT) as tmp:
    temp = Path(tmp)
    home = temp / "synthetic-home"
    home.mkdir()
    session_env = dict(os.environ)
    session_env.update({key: str(temp) for key in ("TEMP", "TMP", "TMPDIR", "DAPS_TEST_ROOT")})
    session_env.update({"HOME": str(home), "USERPROFILE": str(home),
                        "CODEX_HOME": str(home / ".codex"),
                        "CLAUDE_CONFIG_DIR": str(home / ".claude"),
                        "GEMINI_CLI_HOME": str(home),
                        "DSH_HOME": str(home / ".dsh"),
                        "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    project = Path(tmp) / "character project"
    project.mkdir()
    root = project / ".dsh" / "skills"

    def run(chosen=project):
        return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8",
                               ROOT / "scripts/install-dsh.py", chosen],
                              capture_output=True, encoding="utf-8", timeout=30,
                              env=session_env)

    shared = project / ".agents" / "skills"
    shared.mkdir(parents=True)
    old = shared / "daps.md"
    old.write_text("custom", encoding="utf-8")
    caught = run()
    assert caught.returncode == 1 and "daps.md" in caught.stderr and not root.exists()
    assert old.read_text(encoding="utf-8") == "custom"
    old.unlink()

    if os.name == "nt":
        junction_project = temp / "junction project"
        junction_project.mkdir()
        target = temp / "junction target"
        target.mkdir()
        link = junction_project / ".dsh"
        mklink = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                                capture_output=True, timeout=10)
        if mklink.returncode == 0:
            denied = run(junction_project)
            assert denied.returncode == 1 and "linked skill directory" in denied.stderr
            assert not list(target.iterdir())
            link.rmdir()

    other = root / "other-skill"
    other.mkdir(parents=True)
    (other / "SKILL.md").write_text("leave this in place", encoding="utf-8")
    if os.name != "nt":
        (root / "daps").symlink_to(project / "missing", target_is_directory=True)
        assert run().returncode == 1 and (root / "daps").is_symlink()
        (root / "daps").unlink()

    global_rule = home / ".dsh" / "AGENTS.md"
    global_rule.parent.mkdir()
    global_rule.write_text("private\n<!-- DAPS ART RULES BEGIN sep=0 -->\n", encoding="utf-8")
    denied = run()
    assert denied.returncode == 1 and "markers" in denied.stderr
    assert {p.name for p in root.iterdir()} == {"other-skill"}
    assert global_rule.read_text(encoding="utf-8").startswith("private\n")
    global_rule.unlink()

    result = run()
    assert result.returncode == 0, result.stderr
    assert "DAPS ART RULES BEGIN" in global_rule.read_text(encoding="utf-8")
    assert {p.name for p in root.iterdir()} == set(versions) | {"other-skill"}
    for name, expected in files.items():
        assert (root / name).read_bytes() == expected, name

    rerun = run()
    assert rerun.returncode == 1 and "existing DAPS" in rerun.stderr
    assert "DAPS ART RULES BEGIN" in global_rule.read_text(encoding="utf-8")
    assert (other / "SKILL.md").read_text(encoding="utf-8") == "leave this in place"
    route = subprocess.check_output([sys.executable, "-B", "-X", "utf8",
        root / "daps/scripts/bus.py", "kb", "耳前那束没改到，耳后反而动了"],
        cwd=project, encoding="utf-8", timeout=30, env=session_env)
    assert "character-review" in route and "P06" in route

    # Resolve the real method files from the installed tree, with no checkout on sys.path.
    def installed_json(script, *args):
        raw = subprocess.check_output([sys.executable, "-I", "-B", "-X", "utf8",
                                       root / script, *args], cwd=project, encoding="utf-8",
                                      env=session_env, timeout=30)
        return json.loads(raw)

    for task, owner, helper in (("motion-check", "daps-animation", "motion_windows.py"),
                                ("physics", "daps-physics-tuning", "natural_gravity.py")):
        plan = installed_json("daps/scripts/bus.py", "plan", task)
        method = plan["method"]
        assert plan["child"] == owner and method["version"] == versions[owner]
        assert method["available"] and not method["missing_files"]
        resolved = {(root / "daps" / ref).resolve() for ref in method["files"]}
        assert (root / owner / "scripts" / helper).resolve() in resolved
        if task == "physics":
            preset = root / owner / "references" / "natural-gravity.json"
            assert preset.resolve() in resolved
            assert json.loads(preset.read_text(encoding="utf-8"))["reference_only"] is True
            assert installed_json(owner + "/scripts/" + helper, "--up", "Z")["gravity"] == [0, 0, -9.81]

print(f"Client manifests + DSH isolated install: {len(versions)} Skills, {len(files)} exact files, P06 route, conflict guards")
