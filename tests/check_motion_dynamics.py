"""Check the 0.3.0 readers and routing with in-memory inputs. No character, solver or file writes."""
from copy import deepcopy
from pathlib import Path
import math
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[1] / "skills"
sys.path[:0] = [str(root / name / "scripts") for name in ("daps", "daps-animation", "daps-physics-tuning")]
import bus
from natural_gravity import audit, vector
from motion_windows import bend_direction, hand_motion, support_windows


def reject(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except ValueError:
        return
    raise AssertionError("Invalid observation accepted")


def test_gravity():
    assert vector("Y") == [0, -9.81, 0]
    assert vector("Z", 0.01) == [0, 0, -981]
    for invalid in (True, 0, -1, float("inf"), float("nan")):
        reject(vector, "Z", invalid)
    reject(vector, "x")
    ids = ["hair", "coat", "strap"]
    trace = dict(schema="daps.live-bones.1", up="Y", metres_per_unit=1, range=[41, 43],
                 primary=["wrist"], expected=ids, unweighted=["strap"],
                 samples=[dict(frame=f, solver_step=f*8, gravity=[0, -9.81000042, 0],
                               solving=ids[:], written=ids[::-1], overridden=[]) for f in range(41, 44)])
    out = audit(trace)
    assert out["status"] == "coverage_observed" and not out["issues"] and out["signoff"] is None
    assert out["unweighted"] == ["strap"] and out["expected"] == 3
    bad = deepcopy(trace)
    bad["primary"].append("hair")
    row = bad["samples"][1]
    row.update(solving=["hair", "coat", "other"], written=["hair", "hair", "strap"],
               solver_step=41*8, overridden=["coat"], gravity=[0, -981, 0])
    bad["samples"][2]["written"] = []
    out = audit(bad)
    assert out["primary_overlap"] == ["hair"] and out["status"] == "needs_review"
    issues = out["issues"]
    assert set(issues) == {"solving_missing", "solving_extra", "written_missing", "written_duplicate",
                           "overridden", "solver_not_advancing", "gravity_mismatch"}
    assert issues["solving_missing"]["ids"] == ["strap"]
    assert issues["written_duplicate"]["ids"] == ["hair"]
    assert issues["written_missing"] == dict(first=42, last=43, frames=2, ids=["coat", "hair", "strap"])
    bad["samples"].pop()
    reject(audit, bad)
    bad = deepcopy(trace)
    bad["expected"].append("coat")
    reject(audit, bad)


def test_motion():
    # A forward step does not move the anchor of either plant.
    sequence = [(f, {"toe": (x, 0, z), "heel": (x-120, 0, z+1)})
                for f, (x, z) in enumerate([(0, 0), (3, -4), (115, 57), (300, 0), (300, 2)], 31)]
    result = support_windows(iter(sequence), [(31, 32), (34, 35)], up="Z", metres_per_unit=.001)
    a, b = result["support"]
    assert a["horizontal_mm"]["value"] == 3 and a["drift_mm"]["value"] == 5
    assert a["below_floor_mm"] == dict(frame=32, value=4)
    assert b["horizontal_mm"]["value"] == 0 and b["above_floor_mm"]["value"] == 2
    assert result["swing"]["clearance_mm"] == dict(frame=33, value=57)
    reject(support_windows, sequence[1:], [(31, 32)], up="Z")
    reject(support_windows, sequence, [(31, 32), (32, 34)], up="Z")
    reject(support_windows, sequence[:-1], [(34, 35)], up="Z")
    reject(support_windows, sequence[:2]+sequence[3:], [(31, 32)], up="Z")
    def zturn(deg):
        a = math.radians(deg/2)
        return [0, 0, math.sin(a), math.cos(a)]
    # Middle joint moves 12 degrees relative to a finger carried around by the palm.
    frames = [(f, dict(palm=zturn(k), digit=zturn(k), mid=zturn(k+offset)))
              for f, (k, offset) in enumerate([(0, 0), (90, 12), (120, 12)], 1)]
    frames[2][1]["mid"] = [-x for x in frames[2][1]["mid"]]
    res = hand_motion(iter(frames), dict(digit="palm", mid="digit"))
    assert res["digit"]["excursion_deg"]["value"] < 1e-5
    assert math.isclose(res["mid"]["excursion_deg"]["value"], 12, abs_tol=1e-5)
    assert res["mid"]["step_deg"]["frame"] == 2
    reject(hand_motion, frames, dict(missing="palm"))
    for y, expected in [(1, 1), (-1, -1), (0, None)]:
        v = bend_direction([0, 0, 0], [1, y, 0], [2, 0, 0], [1, 3, 0], tolerance=1e-5)
        assert v == expected


def test_routes():
    cases = {
        "重力预设": "physics", "自然重力预设": "physics", "Natural gravity preset": "physics",
        "检查动骨回写": "physics-check", "Check bone feedback": "physics-check",
        "手的动作可以配上": "animate", "配上手部动作": "animate", "Animate a hand wave": "animate",
        "迈步转身急停挥手": "animate", "检查手指跟转": "motion-check",
        "检查挥手时衣袖穿模": "physics-check", "自然重力下检查鞋底漂移": "motion-check",
        "Check foot support intervals": "motion-check", "检查手指权重": "rig-check",
        "Live2D 头发物理调试": "live2d", "动作迁移": "retarget"
    }
    for cue, task in cases.items():
        found = bus.library.query(bus.OWNERS, cue).get("primary") or {}
        assert found.get("task") == task, (cue, found.get("task"), task)
    for name, key, tasks in (("daps-animation", "motion_windows.py", ["animate", "retarget", "motion-check"]),
                             ("daps-physics-tuning", "natural_gravity.py", ["physics", "physics-check"])):
        for task in tasks:
            for lang in ("zh", "en"):
                method = bus.library.methods.lookup(root, name, task, "P13", lang=lang)
                assert method["available"] and not method["missing_files"]
                assert any(f.endswith("/"+key) for f in method["files"]), task


def test_distribution():
    # A source checkout must not hide missing files in the installed Skills.
    manifest = (root.parent / "scripts" / "release-files.txt").read_text(encoding="utf-8").splitlines()
    files = set(manifest)
    presets = {v for v in files if v.startswith("daps-physics-tuning/references/") and v.endswith(".json")}
    preset = "daps-physics-tuning/references/natural-gravity.json"
    assert preset in presets and {v for v in presets if "gravity" in v} == {preset}
    task_map = bus.library.route_map()["tasks"]
    for skill in ("daps-animation", "daps-physics-tuning"):
        for task in bus.CHILDREN[skill]:
            for stage in task_map[task]:
                for lang in ("zh", "en"):
                    method = bus.library.methods.lookup(root, skill, task, stage, lang=lang)
                    assert method["available"] and not method["missing_files"]
                    for ref in method["files"]:
                        file = (root / "daps" / ref).resolve().relative_to(root).as_posix()
                        assert file in files, file
                    if skill == "daps-physics-tuning":
                        assert method["files"].count("../"+preset) == 1, (task, stage, lang)


if __name__ == "__main__":
    test_gravity()
    test_motion()
    test_routes()
    test_distribution()
    print("PASS constant gravity, full feedback, foot plants, local rotations, pole direction and routes")
