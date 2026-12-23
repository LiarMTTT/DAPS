"""Verify stored review evidence without loading Blender or trusting user-supplied path components."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath

from dynamic_contract import need, number, is_hash, validate_results

ARTIFACTS = ("plan.json", "profile.json", "frames.json", "edges.json")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load(path):
    def unique(rows):
        obj = dict(rows)
        need(len(rows) == len(obj), "duplicate JSON key")
        return obj
    return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)


def attachments(folder, entries):
    need(isinstance(entries, dict), "expected attachment map")
    base = folder.resolve(strict=True)
    seen = set()
    for rel, code in entries.items():
        need(isinstance(rel, str) and rel and is_hash(code), "invalid attachment")
        win = PureWindowsPath(rel)
        need(not win.drive and not win.root and "\\" not in rel and
             all(x and x not in (".", "..") and x == x.strip() and ":" not in x and not x.endswith(".")
                 for x in rel.split("/")), "unsafe attachment path")
        path = base.joinpath(*rel.split("/"))
        resolved = path.resolve(strict=True)
        need(path == resolved and base in resolved.parents and path not in seen and path.is_file() and
             digest(path) == code, "attachment changed: " + rel)
        seen.add(path)


def readback(folder, manifest, profile, plan):
    if manifest is None:
        return None
    need(isinstance(manifest, dict) and {"receipt", "files"} == set(manifest), "invalid playback record")
    files = manifest["files"]
    attachments(folder, files)
    need(manifest["receipt"] in files, "missing playback record")
    data = load(folder / manifest["receipt"])
    need(data["schema"] == "daps.uv.readback.1" and data["signoff"] is None and
         data["candidate_sha256"] == plan["candidate_sha256"] and data["range"] == plan["range"] and
         data["fps"] == profile["fps"] and data["triangles"] == profile["triangles"] and
         data["slots"] == len(profile["routes"]), "wrong delivery")
    n = plan["range"][1] - plan["range"][0] + 1
    imports = data["imports"]
    need(isinstance(imports, list) and imports and len({p["asset"] for p in imports}) == len(imports)
         and data["target"]["name"].strip() and data["target"]["version"].strip()
         and data["target"]["asset"] in {p["asset"] for p in imports}, "missing named target or duplicate import")
    for take in [*data["imports"], data["target"]]:
        need(take["asset"] in files and files[take["asset"]] == take["sha256"] and
             type(take["frames"]) is int and take["frames"] == n and take["fps"] == profile["fps"] and
             len(take["errors"]) == n and all(number(x) and x >= 0 for x in take["errors"]) and
             max(take["errors"]) == take["max_error"] and number(take["uv_error"]) and take["uv_error"] >= 0,
             "incomplete playback samples")
    need(data["target"]["movie"] in files and data["views"] and
         len({(r["frame"], r["camera"]) for r in data["views"]}) == len(data["views"]), "missing camera samples")
    for shot in data["views"]:
        pictures = {shot[k] for k in ("flat", "neutral", "reopen", "target")}
        need(type(shot["frame"]) is int and plan["range"][0] <= shot["frame"] <= plan["range"][1] and
             shot["camera"].strip() and len(pictures) == 4 and pictures <= files.keys() and
             all(extra in files for extra in shot.get("images", {}).values()),
             "missing aligned view")
    return dict(name=data["target"]["name"], version=data["target"]["version"], frames=n,
                views=len(data["views"]), status="recorded_only")


def handback(report, source, candidate):
    need(candidate is not None and source.suffix.lower() == candidate.suffix.lower() == ".blend"
         and not source.samefile(candidate), "independent source and candidate required")
    data = load(report)
    need(data["schema"] == "daps.uv.dynamic.1" and data["status"] == "needs_visual_review" and
         data["signoff"] is None and set(data["files"]) == set(ARTIFACTS), "invalid dynamic UV report")
    attachments(report.parent, data["files"])
    plan, profile, frames, edges = (load(report.parent / key) for key in ARTIFACTS)
    need(digest(source) == plan["input_sha256"] == data["input_sha256"] and
         digest(candidate) == plan["candidate_sha256"] == data["candidate_sha256"], "stale .blend")
    summary = validate_results(plan, profile, frames, edges)
    need(data["summary"] == summary, "incorrect summary")
    images = data["external_images"]
    attachments(candidate.parent, images)
    expected = {r[k]["sha256"] for r in profile["routes"] for k in ("base", "orm")
                if r[k]["stored"] != "packed"}
    need(set(images.values()) == expected, "incomplete texture dependencies")
    delivery = readback(candidate.parent, data["delivery"], profile, plan)
    need(digest(source) == data["input_sha256"] and digest(candidate) == data["candidate_sha256"] and
         data == load(report), "review changed during validation")
    return dict(parent="daps", child="daps-uv-texture", stage="P10", status="needs_visual_review",
                checked_report_sha256=digest(report), input_sha256=data["input_sha256"],
                candidate_sha256=data["candidate_sha256"], summary=summary, playback=delivery,
                next="inspect_fixed_views_and_motion", signoff=None)


def attach(report, source, candidate, receipt, evidence, out):
    """Link only explicitly supplied files, leaving the original scanner report intact."""
    original = handback(report, source, candidate)
    need(original["playback"] is None, "start with the original diagnostic report")
    base = candidate.parent.resolve(strict=True)
    dest = out.absolute()
    need(dest.resolve() == dest and dest.parent.is_dir() and not dest.exists(), "choose an unused report path")
    body = load(report)
    attachments(dest.parent, body["files"])
    paths = {}
    for file in [receipt, *evidence]:
        file = file.absolute()
        name = file.relative_to(base).as_posix()
        need(file.resolve(strict=True) == file and file.is_file() and file not in (source, candidate, report)
             and name not in paths, "use unique local delivery files")
        paths[name] = digest(file)
    body["delivery"] = dict(receipt=receipt.absolute().relative_to(base).as_posix(), files=paths)
    playback = readback(base, body["delivery"], load(report.with_name("profile.json")), load(report.with_name("plan.json")))
    need(original["checked_report_sha256"] == digest(report) and digest(source) == original["input_sha256"] and
         digest(candidate) == original["candidate_sha256"], "review changed during assembly")
    with dest.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(body, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")
    need(handback(dest, source, candidate)["playback"] == playback, "could not confirm assembled review")
    return playback


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for option in ("report", "source", "candidate", "receipt", "out"):
        parser.add_argument("--"+option, type=Path, required=True)
    parser.add_argument("--evidence", nargs="+", type=Path, required=True)
    print(json.dumps(attach(**vars(parser.parse_args())), ensure_ascii=False, indent=2))
