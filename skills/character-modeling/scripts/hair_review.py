"""DAPS hair review on a saved Blender scene. No operators besides open_mainfile."""
import sys
import hashlib
import json
import math
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from strand_profile import bottleneck, edge, edges, incidence, profile, require, section, walk


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, separators=(",", ":"), sort_keys=True,
                                     allow_nan=False).encode("utf-8")).hexdigest()


def file_hash(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def topology(mesh):
    return fingerprint([len(mesh.vertices), [list(p.vertices) for p in mesh.polygons]])


def validate(plan):
    require(isinstance(plan, dict) and plan.get("schema") == "daps.hair.review.1" and
            type(plan.get("frame")) is int, "invalid review schema or frame")
    require(isinstance(plan.get("targets"), list) and plan["targets"], "select targets")
    require(set(plan) <= {"schema", "frame", "targets"}, "unknown plan field")
    names = set()
    for item in plan["targets"]:
        require(isinstance(item, dict) and set(item) <= {"part","object","side","topology_sha256",
                                                       "heights_mm","band","region"}, "target fields")
        require(all(isinstance(item.get(k), str) and item[k].strip() for k in ("part", "object", "side")),
                "part, side and object required")
        key = item["part"], item["side"]
        require(key not in names and key[1] in ("left", "right", "center"), "duplicate target or bad side")
        names.add(key)
        levels = item.get("heights_mm", [])
        require(isinstance(levels, list) and all(type(x) in (float, int) and math.isfinite(x) for x in levels)
                and (not levels or len(levels) >= 3) and all(a > b for a, b in zip(levels, levels[1:])), "heights must descend")
        require(len(levels) >= 3 or "band" in item, "need a band or three different section levels")
        if "band" in item or "region" in item or "topology_sha256" in item:
            token = item.get("topology_sha256")
            require(isinstance(token, str) and len(token) == 64 and set(token) <= set("0123456789abcdef"),
                    "check topology before using indices")
        if "band" in item:
            band = item["band"]
            require(isinstance(band, dict) and {"seed","face","rows"} <= band.keys()
                    and set(band) <= {"seed","face","rows","closed","opposite"}, "band fields")
            seed = band["seed"]
            closed = band.get("closed", False)
            require(type(closed) is bool and type(band["face"]) is int and band["face"] >= 0 and
                    type(band["rows"]) is int and band["rows"] >= 3 and isinstance(seed, list) and
                    len(seed) >= (3 if closed else 2) and all(type(i) is int and i >= 0 for i in seed)
                    and len(set(seed)) == len(seed), "directed seed, face and row count")
            require((closed and type(band.get("opposite")) is int and 0 < band["opposite"] < len(seed))
                    or (not closed and "opposite" not in band), "mark opposite only on closed rings")
        if "region" in item:
            r = item["region"]
            require(isinstance(r, dict) and type(r.get("face")) is int and r["face"] >= 0 and set(r) in
                    ({"face"}, {"face","attribute","value"}), "region fields")
            if "attribute" in r:
                require(isinstance(r["attribute"], str) and r["attribute"] and type(r["value"]) is int,
                        "region needs an integer face attribute")


def region_ids(faces, seed, mask):
    """An explicit edge-connected component inside an optional native face mask."""
    require(type(seed) is int and 0 <= seed < len(faces) and seed in mask, "seed outside mask")
    lookup = incidence(faces)
    chosen, stack = {seed}, [seed]
    while stack:
        i = stack.pop()
        for e in edges(faces[i]):
            adjacent = [j for j in lookup[e] if j in mask]
            require(len(adjacent) <= 2, "ambiguous mask branch")
            for j in adjacent:
                if j not in chosen:
                    chosen.add(j)
                    stack.append(j)
    return chosen


def signature(points, polygons, ids):
    used = sorted({v for i in ids for v in polygons[i]})
    require(used, "empty selection")
    return fingerprint([[i, polygons[i]] for i in sorted(ids)] + [[v, points[v]] for v in used])


def points_mm(ob, mm):
    return [tuple(float(c)*mm for c in ob.matrix_world @ v.co) for v in ob.data.vertices]


def mesh_context(ob, graph, mm):
    evaluated = ob.evaluated_get(graph)
    m = evaluated.data
    m.calc_loop_triangles()
    return dict(ob=ob, token=topology(ob.data),
                control=points_mm(ob, mm), faces=[tuple(f.vertices) for f in ob.data.polygons],
                evaluated=points_mm(evaluated, mm), polygons=[tuple(f.vertices) for f in m.polygons],
                triangles=[(t.polygon_index, tuple(t.vertices)) for t in m.loop_triangles])


def measure(item, ob, token, control, faces, evaluated, polygons, triangles):
    if "topology_sha256" in item:
        require(item["topology_sha256"] == token, "stale selection for " + item["object"])
    raw, final = set(range(len(faces))), set(range(len(polygons)))
    if "region" in item:
        require(len(control) == len(evaluated) and faces == polygons,
                "cannot reuse polygon IDs after topology changes")
        region = item["region"]
        if "attribute" in region:
            at = ob.data.attributes.get(region["attribute"])
            require(at and at.domain == "FACE" and at.data_type == "INT", "expected integer FACE attribute")
            raw = {i for i, v in enumerate(at.data) if v.value == region["value"]}
        final = raw = region_ids(faces, region["face"], raw)
    row = dict(part=item["part"], side=item["side"], object=item["object"],
               control_faces=len(raw), evaluated_faces=len(final), topology_sha256=token,
               selection_sha256=fingerprint(sorted(raw)), control_sha256=signature(control, faces, raw),
               evaluated_sha256=signature(evaluated, polygons, final),
               modifiers=[m.type for m in ob.modifiers if m.show_viewport], unknown=[])
    if "band" in item:
        b = item["band"]
        try:
            ids = walk(faces, b["seed"], b["face"], b["rows"], b.get("closed", False))
            if "region" in item:
                lookup = incidence(faces)
                for strip, after in zip(ids, ids[1:]):
                    for e in edges(strip)[:len(strip) if b.get("closed") else len(strip)-1]:
                        require(any(i in raw and set(faces[i])-set(e) <= set(after) for i in lookup[e]),
                                "band leaves the selected region")
            row["band_selection_sha256"] = fingerprint(sorted(i for stripe in ids for i in stripe))
            row["band_sha256"] = fingerprint([[(v, control[v]) for v in strip] for strip in ids])
            row["band"] = profile(control, ids, b.get("closed", False), b.get("opposite"))
        except ValueError as err:
            row["unknown"].append(str(err))
    if item.get("heights_mm"):
        tris = [t for i, t in triangles if i in final]
        cuts = [section(evaluated, tris, z) for z in item["heights_mm"]]
        row["sections"] = cuts
        row["narrow_y"] = bottleneck([c["span_y_mm"] for c in cuts])
        if any(c["state"] != "single" for c in cuts):
            row["unknown"].append("see missing or ambiguous sections")
    return row


def summary(plan, rows):
    """Coverage is about the named measurements only, never about artistic quality."""
    by_part, unseen = {}, []
    require(len(rows) == len(plan["targets"]) and
            all(all(a[k] == b[k] for k in ("part", "side", "object"))
                for a,b in zip(rows, plan["targets"])), "target evidence mismatch")
    for r in rows:
        by_part.setdefault(r["part"], {})[r["side"]] = r
    for part, group in by_part.items():
        if set(group) == {"center"}:
            continue
        for side in ("left", "right"):
            if side not in group:
                unseen.append(dict(part=part, side=side))
        if "left" in group and "right" in group:
            a, b = group["left"], group["right"]
            if a["object"] == b["object"] and a["selection_sha256"] == b["selection_sha256"]:
                if not a.get("band") or not b.get("band") or a["band_selection_sha256"] == b["band_selection_sha256"]:
                    a["unknown"].append("same selection on both sides")
                    b["unknown"].append("same selection on both sides")
                if "sections" in a or "sections" in b:
                    a["unknown"].append("sections combine both sides")
                    b["unknown"].append("sections combine both sides")
    return dict(schema="daps.hair.report.1", frame=plan["frame"], plan_digest=fingerprint(plan),
                targets=rows, unmeasured_sides=unseen, writes_mesh=False, visual=None, signoff=None,
                status="partial" if unseen or any(r["unknown"] for r in rows) else "inspect_views")


def inspect(bpy, plan):
    validate(plan)
    scene = bpy.context.scene
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length > 0,
            "confirm metric scene scale first")
    require(scene.frame_current == plan["frame"] and not scene.frame_subframe, "wrong frame")
    mm = scene.unit_settings.scale_length*1000
    graph = bpy.context.evaluated_depsgraph_get()
    cache, rows = {}, []
    for t in plan["targets"]:
        name = t["object"]
        if name not in cache:
            ob = scene.objects.get(name)
            require(ob and ob.type == "MESH" and ob.visible_get() and ob.mode == "OBJECT"
                    and not ob.is_instancer, "expected visible source mesh in Object Mode " + name)
            cache[name] = mesh_context(ob, graph, mm)
        rows.append(measure(t, **cache[name]))
    return dict(summary(plan, rows), blender=bpy.app.version_string, scale_mm=mm, scene=scene.name)


def row_choices(faces, coords, face, budget=32):
    """Trace local transverse alternatives through a chosen quad, never choose a root.

    The strip may be walked in either direction. Stop at a pole/triangle or at a
    complete ring. Only list the first cross-row, never dump the whole asset.
    """
    require(type(face) is int and 0 <= face < len(faces) and len(faces[face]) == 4,
            "choose a quad on the control mesh")
    lookup = incidence(faces)

    def across(f, v, w):
        k = f.index(v)
        return f[k-1] if f[k-1] != w else f[(k+1) % 4]

    def extend(first, second):
        current, chain, via = face, [first], []
        side = across(faces[face], first, second)
        visited = {face}
        while len(chain) < budget:
            adjacent = lookup[edge(chain[-1], side)]
            if len(adjacent) != 2:
                return chain, via, "boundary" if len(adjacent) == 1 else "branch"
            other = next((i for i in adjacent if i != current), None)
            if other in visited or other is None:
                return chain, via, "cycle"
            f = faces[other]
            if len(f) != 4:
                return chain, via, "non_quad"
            new = across(f, chain[-1], side)
            side = across(f, side, chain[-1])
            if new in chain:
                return chain, via, "cycle"
            chain.append(new)
            via.append(other)
            if new == second:
                return chain, via, "ring"
            current = other
            visited.add(other)
        return chain, via, "local_limit"

    result = []
    f = faces[face]
    for a, b in zip(f, (*f[1:], f[0])):
        left, owners, start = extend(a, b)
        right, backwards, end = extend(b, a)
        seed = left if start == "ring" else left[::-1]+right
        if len(seed) != len(set(seed)):
            continue
        first = owners[0 if start == "ring" else -1] if owners else face
        reverse_face = backwards[0 if end == "ring" else -1] if backwards else face
        closed = start == "ring" and end == "ring"
        lift = sum(coords[v][2] for v in seed)/len(seed)
        next_z = (coords[across(f,a,b)][2]+coords[across(f,b,a)][2])/2
        candidate = dict(edge=[a,b], seed=seed, face=first, reverse_face=reverse_face,
                         closed=closed, ends=[start,end],
                         mean_control_z_mm=round(lift,3),
                         first_step_z_mm=round(next_z-(coords[a][2]+coords[b][2])/2,3))
        try:
            walk(faces, seed, first, 3, closed)
            candidate["three_rows"] = True
        except ValueError:
            candidate["three_rows"] = False
        result.append(candidate)
    return result


def locate(bpy, name, face):
    """Read only the local adjacency, Z ranges and proposed cross-rows of a working mesh."""
    scene = bpy.context.scene
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length > 0,
            "explicit metric units required")
    obj = scene.objects.get(name)
    require(obj and obj.type == "MESH" and obj.visible_get() and obj.mode == "OBJECT" and not obj.is_instancer,
            "choose a visible working mesh in object mode")
    ctx = mesh_context(obj, bpy.context.evaluated_depsgraph_get(), scene.unit_settings.scale_length*1000)
    points, faces = ctx["control"], ctx["faces"]
    require(points and ctx["evaluated"] and faces, "empty object")
    def heights(xyz):
        z = [v[2] for v in xyz]
        return [round(min(z),3), round(max(z),3)]
    result = dict(object=name, frame=scene.frame_current, writes_mesh=False, signoff=None,
                  topology_sha256=ctx["token"], control_z_mm=heights(points),
                  evaluated_z_mm=heights(ctx["evaluated"]), polygons=len(faces))
    if face is None:
        lookup = incidence(faces)
        # Height is only a navigation aid. Curled, tied and reversed locks need explicit selection.
        boundary = {owners[0] for owners in lookup.values() if len(owners)==1 and len(faces[owners[0]])==4}
        ordered = sorted(boundary, key=lambda i: (-sum(points[v][2] for v in faces[i]),i))
        result.update(boundary_quads=len(ordered), high_candidates=ordered[:8], low_candidates=ordered[-8:])
    else:
        require(0 <= face < len(faces), "face outside object")
        lookup = incidence(faces)
        result.update(face=face, corners=list(faces[face]),
                      adjacent=[{"edge":e,"faces":lookup[e]} for e in edges(faces[face])],
                      choices=row_choices(faces, points, face) if len(faces[face])==4 else [])
    return result


def cut_differences(x, y):
    data = dict(measured=[], changed=[], unknown=[])
    for a, b in zip(x.get("sections", []), y.get("sections", []), strict=True):
        z = a["z_mm"]
        require(z == b["z_mm"], "section height changed")
        if a["state"] != "single" or b["state"] != "single":
            data["unknown"].append(z)
            continue
        data["measured"].append(z)
        if a != b:
            data["changed"].append(z)
    return data


def compare(before, after):
    """A fingerprint change requires reinspection. Unchanged samples cannot claim a correction."""
    require(all(r.get("schema") == "daps.hair.report.1" for r in (before, after))
            and before["plan_digest"] == after["plan_digest"] and before["frame"] == after["frame"]
            and before["scale_mm"] == after["scale_mm"], "incompatible measurement plans")
    result = []
    for x, y in zip(before["targets"], after["targets"], strict=True):
        require(all(x[k] == y[k] for k in ("part","side","object")), "target mismatch")
        same = all(x[k] == y[k] for k in ("topology_sha256","selection_sha256"))
        comparable = same and not x["unknown"] and not y["unknown"]
        result.append(dict(part=x["part"], side=x["side"],
                           control_changed=x["control_sha256"] != y["control_sha256"] if same else None,
                           evaluated_changed=x["evaluated_sha256"] != y["evaluated_sha256"] if same else None,
                           band_changed=(x["band_sha256"] != y["band_sha256"])
                           if same and "band_sha256" in x and "band_sha256" in y else None,
                           sections_changed=x["sections"] != y["sections"]
                           if comparable and "sections" in x and "sections" in y else None,
                           cuts=cut_differences(x,y) if same and "sections" in x and "sections" in y else None,
                           reselect=not same, unresolved=not comparable))
    return dict(targets=result, signoff=None, visual=None)


def main():
    import bpy
    sys.stdout.reconfigure(encoding="utf8")
    require(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
            "isolated --background --factory-startup --disable-autoexec session required")
    args = sys.argv[sys.argv.index("--")+1:]
    require(len(args) >= 2, "model.blend followed by plan.json [before.blend], --inventory or --locate mesh [face]")
    inventory, location = args[1] == "--inventory", args[1] == "--locate"
    if location:
        require(len(args) in (3,4), "expected --locate mesh [face]")
    elif inventory:
        require(len(args) == 2, "inventory needs only the model")
    else:
        require(len(args) in (2,3), "plan.json [before.blend]")
        spec = Path(args[1]).resolve(strict=True)
        require(spec.suffix.lower() == ".json", "expected plan.json")
        plan_id = file_hash(spec)
        plan = json.loads(spec.read_text("utf-8-sig"))
        validate(plan)

    def read_one(name):
        f = Path(name).resolve(strict=True)
        require(f.suffix.lower() == ".blend", "expected saved Blender model")
        token = file_hash(f)
        require(bpy.ops.wm.open_mainfile(filepath=str(f), load_ui=True, use_scripts=False) == {"FINISHED"}
                and Path(bpy.data.filepath).resolve() == f, "model not opened")
        if location:
            data = locate(bpy, args[2], int(args[3]) if len(args)==4 else None)
        elif inventory:
            data = dict(plates=[dict(name=o.name, packed=bool(o.data.packed_file), visible=o.visible_get())
                                for o in bpy.context.scene.objects
                                if o.type=="EMPTY" and o.empty_display_type=="IMAGE" and o.data],
                        objects={o.name: topology(o.data) for o in bpy.context.scene.objects
                                 if o.type == "MESH" and o.visible_get()}, frame=bpy.context.scene.frame_current,
                        writes_mesh=False, signoff=None)
        else:
            data = inspect(bpy, plan)
            require(plan_id == file_hash(spec), "plan changed")
            data["plan_sha256"] = plan_id
        require(token == file_hash(f), "model changed")
        return dict(data, model_sha256=token)

    before = read_one(args[2]) if len(args) == 3 and not location else None
    report = read_one(args[0])
    if before:
        report["comparison"] = dict(compare(before, report), before_sha256=before["model_sha256"])
    print("DAPS_HAIR " + json.dumps(report, ensure_ascii=False, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
