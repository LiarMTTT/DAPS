"""Portable, stdlib-only validation for the dynamic UV review and its attachments."""
import math
import re


def need(ok, message):
    if not ok:
        raise ValueError(message)


def is_hash(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value) is not None


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def sequence(values, count=None, minimum=0):
    return (isinstance(values, (list, tuple)) and (count is None or count == len(values)) and
            all(type(v) is int and v >= minimum for v in values) and len(values) == len(set(values)))


def validate_plan(p):
    need(p["schema"] == "daps.uv.dynamic.plan.1" and p["signoff"] is None, "expected a review plan")
    need(all(is_hash(p[k]) for k in ("input_sha256", "candidate_sha256")), "missing version")
    need(isinstance(p["object"], str) and p["object"].strip(), "missing object")
    need(sequence(p["range"], 2, -1048574) and p["range"][0] < p["range"][1] <= 1048574, "bad interval")
    need(isinstance(p["regions"], dict) and not set(p["regions"]).intersection({"all", "tessellation", "area_min"}),
         "reserved region")
    for name, ids in p["regions"].items():
        need(isinstance(name, str) and name.strip() and ids and sequence(ids), "invalid triangle region")
    need(sequence(p["weight_vertices"]), "bad weight mask")
    levels = p["mip_levels"]
    need(levels and sequence(levels) and levels[0] == 0 and sorted(levels) == levels and max(levels) <= 8,
         "bad mip levels")
    need(type(p["steps"]) is int and 1 <= p["steps"] <= 64, "invalid edge probe count")
    need(isinstance(p["rgb_sha256"], dict) and p["rgb_sha256"] and
         all(is_hash(k) and is_hash(v) for k, v in p["rgb_sha256"].items()), "missing decoded RGB fingerprints")


def validate_results(plan, profile, frames, edges):
    validate_plan(plan)
    n, v, faces = profile["triangles"], profile["vertices"], profile["faces"]
    need(all(type(x) is int and x > 0 for x in (n, v, faces, profile["joints"])) and n >= faces and
         number(profile["fps"]) and profile["fps"] > 0 and number(profile["unit"]) and profile["unit"] > 0,
         "invalid mesh or timeline")
    need(all(is_hash(profile[k]) for k in ("geometry", "normals", "uv", "slots", "rig", "poses")),
         "unproven geometry or rig")
    need(sequence(profile["changed_weights"]) and set(profile["changed_weights"]) <= set(plan["weight_vertices"])
         and all(x < v for x in plan["weight_vertices"]), "unexpected changed vertices")
    need(len(profile["return_error"]) == 2 and all(number(e) and e >= 0 for e in profile["return_error"]),
         "missing endpoint checks")
    routes = profile["routes"]
    need(routes and sum(s["faces"] for s in routes) == faces, "incomplete material coverage")
    samples = set()
    for index, mat in enumerate(routes):
        need(mat["index"] == index and type(mat["faces"]) is int and mat["faces"] > 0 and mat["occlusion"] is True,
             "missing slot or occlusion")
        for key, color in (("base", "sRGB"), ("orm", "Non-Color")):
            tex = mat[key]
            need(tex["color_space"] == color and tex["layer"] == profile["layer"] and
                 tex["extension"] == "EXTEND" and tex["interpolation"] == "Linear" and
                 tex["stored"] in ("relative", "packed", "absolute") and len(tex["size"]) == 2 and
                 all(type(w) is int and w > 0 for w in tex["size"]), "sampling mismatch")
            samples.add(tex["sha256"])
    need(samples == set(plan["rgb_sha256"]), "missing or untracked sampled image")
    counts = edges["counts"]
    need(set(counts) <= {"split", "material", "continuous", "open", "nonmanifold", "winding"} and
         all(type(c) is int and c >= 0 for c in counts.values()) and sum(counts.values()) > 0 and
         counts.get("split", 0) == len(edges["split"]) and counts.get("material", 0) == len(edges["protected"]) and
         edges["steps"] == plan["steps"] and edges["levels"] == plan["mip_levels"], "edge coverage")
    seen = set()
    for side in ("split", "protected"):
        for edge in edges[side]:
            a = edge["vertices"]
            need(sequence(a, 2) and a[0] < a[1] < v and tuple(a) not in seen and
                 sequence(edge["faces"], 2) and max(edge["faces"]) < faces, "bad edge identity")
            seen.add(tuple(a))
            if side == "split":
                need(type(edge["slot"]) is int and 0 <= edge["slot"] < len(routes), "unknown slot")
                for key in ("base", "orm"):
                    need(len(edge[key]) == len(edges["levels"]) and
                         all(number(c) and 0 <= c <= 255 for c in edge[key]), "bad edge sample")
            else:
                need(sequence(edge["slots"], 2) and max(edge["slots"]) < len(routes), "not a material boundary")

    start, stop = plan["range"]
    need(len(frames) == stop - start + 1, "incomplete interval")
    region = {"all": range(n), **{k: set(ix) for k, ix in plan["regions"].items()}}
    need(all(max(ix) < n for k, ix in region.items() if k != "all"), "region outside mesh")
    for index, row in enumerate(frames, start):
        need(type(row["frame"]) is int and row["frame"] == index and is_hash(row["rig"]) and
             is_hash(row["protected"]), "motion order or pose")
        for state in ("source", "candidate"):
            part = row[state]
            need(type(part["tessellation"]) is int and 0 <= part["tessellation"] <= n and
                 number(part["area_min"]) and part["area_min"] >= 0, "invalid area or tessellation")
            for k, ids in region.items():
                high, low, imax, imin, long_count, short_count = part[k]
                need(number(low) and number(high) and 0 <= low <= high + 1e-10 and
                     all(type(i) is int and i in ids for i in (imax, imin)) and
                     all(type(c) is int and 0 <= c <= len(ids) for c in (long_count, short_count)) and
                     (high > 2) == (long_count > 0) and (low < .5) == (short_count > 0),
                     "invalid strain result")
                if k != "all":
                    need(high <= part["all"][0] and low >= part["all"][1] and
                         long_count <= part["all"][4] and short_count <= part["all"][5], "region mismatch")
    return dict(object=plan["object"], triangles=n, vertices=v, frames=len(frames), slots=len(routes),
                seams=len(edges["split"]), protected=len(edges["protected"]), changed=len(profile["changed_weights"]),
                samples=len(edges["split"]) * plan["steps"] * len(edges["levels"]),
                peak_before=max(r["source"]["all"][0] for r in frames),
                peak_after=max(r["candidate"]["all"][0] for r in frames))
