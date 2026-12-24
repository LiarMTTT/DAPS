"""Offline client manifest and DSH installation regression checks."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from release import metadata, tree

files = tree()
versions, _ = metadata(files)
assert len(versions) == 14 and "daps" in versions
for client in ("antigravity", "claude", "codex"):
    data = json.loads((ROOT / f".{client}-plugin/plugin.json").read_text(encoding="utf-8"))
    assert data["name"] == "daps" and data["version"] == versions["daps"], client
    assert (ROOT / data.get("skills", "skills")).resolve() == ROOT / "skills", client

with TemporaryDirectory() as tmp:
    project = Path(tmp) / "character project"
    project.mkdir()
    root = project / ".dsh" / "skills"

    def run():
        return subprocess.run([sys.executable, "-B", ROOT / "scripts/install-dsh.py", project],
                              capture_output=True, encoding="utf-8", timeout=30)

    shared = project / ".agents" / "skills"
    shared.mkdir(parents=True)
    old = shared / "daps.md"
    old.write_text("custom", encoding="utf-8")
    caught = run()
    assert caught.returncode == 1 and "daps.md" in caught.stderr and not root.exists()
    assert old.read_text(encoding="utf-8") == "custom"
    old.unlink()

    other = root / "other-skill"
    other.mkdir(parents=True)
    (other / "SKILL.md").write_text("leave this in place", encoding="utf-8")
    if os.name != "nt":
        (root / "daps").symlink_to(project / "missing", target_is_directory=True)
        assert run().returncode == 1 and (root / "daps").is_symlink()
        (root / "daps").unlink()

    result = run()
    assert result.returncode == 0, result.stderr
    assert {p.name for p in root.iterdir()} == set(versions) | {"other-skill"}
    for name, expected in files.items():
        assert (root / name).read_bytes() == expected, name

    rerun = run()
    assert rerun.returncode == 1 and "existing DAPS" in rerun.stderr
    assert (other / "SKILL.md").read_text(encoding="utf-8") == "leave this in place"
    route = subprocess.check_output([sys.executable, "-B", "-X", "utf8",
        root / "daps/scripts/bus.py", "kb", "耳前那束没改到，耳后反而动了"],
        cwd=project, encoding="utf-8", timeout=30)
    assert "character-review" in route and "P06" in route

print(f"Client manifests + DSH isolated install: {len(versions)} Skills, {len(files)} exact files, P06 route, conflict guards")
