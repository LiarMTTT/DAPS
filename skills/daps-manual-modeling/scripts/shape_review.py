"""Read-only orthographic silhouette checks on artist-selected parts of a saved model.

Run in a fresh background Blender with autoexec disabled, or call compare() on
triangles already in world millimetres. Inputs are explicit, not fitted to a candidate.
No vertex data leaves the module. A match never confers approval.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

EPS = 1e-7
MODES = ("left", "right", "top", "bottom", "gap-x", "gap-y", "cover-x", "cover-y")


def require(value, message):
    if not value:
        raise ValueError(message)


def vector(v, length):
    require(isinstance(v, (tuple, list)) and len(v) == length and
            all(type(q) in (int, float) and math.isfinite(q) for q in v), "invalid vector")
    return tuple(v)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def digest(path):
    sha = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            sha.update(block)
    return sha.hexdigest()


def spans(triangles, fixed, along):
    """Union of covered intervals. Keep the outer owner for local manual edits."""
    at = 1 - along
    pieces = []
    for part, a, b, c in triangles:
        if fixed < min(a[at], b[at], c[at]) or fixed > max(a[at], b[at], c[at]):
            continue
        hits = []
        for p, q in ((a, b), (b, c), (c, a)):
            delta = q[at] - p[at]
            if abs(delta) < EPS:
                if abs(p[at] - fixed) < EPS:
                    hits.extend((p[along], q[along]))
            elif min(p[at], q[at]) <= fixed <= max(p[at], q[at]):
                hits.append(p[along] + (q[along] - p[along]) * (fixed - p[at]) / delta)
        if hits:
            pieces.append((min(hits), max(hits), part))
    union = []
    for x, y, name in sorted(pieces):
        if not union or x > union[-1][1] + EPS:
            union.append([x, y, name, name])
        elif y > union[-1][1]:
            union[-1][1], union[-1][3] = y, name
    return union


def front_at(triangles, x, y, owner=None):
    """Distance toward the viewer, interpolated on the foremost projected triangle."""
    nearest = None
    for name, a, b, c in triangles:
        if owner is not None and name != owner:
            continue
        if (x < min(a[0], b[0], c[0])-EPS or x > max(a[0], b[0], c[0])+EPS or
                y < min(a[1], b[1], c[1])-EPS or y > max(a[1], b[1], c[1])+EPS):
            continue
        dx, dy = x-a[0], y-a[1]
        ux, uy = b[0]-a[0], b[1]-a[1]
        vx, vy = c[0]-a[0], c[1]-a[1]
        area = ux*vy-uy*vx
        if abs(area) <= EPS:
            continue
        u, v = (dx*vy-dy*vx)/area, (ux*dy-uy*dx)/area
        if min(u, v, 1-u-v) >= -EPS:
            z = a[2] + u*(b[2]-a[2]) + v*(c[2]-a[2])
            if nearest is None or z > nearest:
                nearest = z
    return nearest


def sample(triangles, mode, point, tolerance, scale, against=None):
    along = 0 if mode in ("left", "right", "gap-x", "cover-x") else 1
    fixed, goal = point[1 - along], point[along]
    runs = spans(triangles, fixed, along)
    result = {"point": point[:2], "state": "missing"}
    if len(point) == 3:
        result["target_width_px"] = point[2]
    if not runs:
        return result
    if mode in ("top", "left"):
        edge, owner = runs[0][0], runs[0][2]
    elif mode in ("bottom", "right"):
        edge, owner = runs[-1][1], runs[-1][3]
    else:
        # Distance to the nearest interval of the requested kind. A gap must
        # have material on both sides. Exterior air cannot stand in for a slit.
        if mode.startswith("gap"):
            runs = [(p[1], q[0], p[3], q[2]) for p, q in zip(runs, runs[1:])]
        if not runs:
            return result
        a, b, left, right = min(runs, key=lambda t: max(t[0] - goal, goal - t[1], 0))
        edge, owner = min(max(a, goal), b), [left, right]
        result["run_px"] = [round(a, 3), round(b, 3)]
        if len(point) == 3:
            # A point in empty air says nothing about slit width or opening angle.
            # Pair by position first. Never jump to a nearby, better-shaped gap.
            ends = (goal - point[2]/2, goal + point[2]/2)
            worst = max(range(2), key=lambda i: abs((a, b)[i] - ends[i]))
            edge, goal = (a, b)[worst], ends[worst]
            result["edge"] = worst
            result["endpoint_errors_px"] = [round(a-ends[0], 3), round(b-ends[1], 3)]
    error = edge - goal
    result.update(state="outside" if abs(error) > tolerance + EPS else "inside", part=owner,
                  observed_px=round(edge, 3), delta_px=round(error, 3), delta_mm=round(error * scale, 3))
    if against is not None:
        # Slide one edge sample in screen space at constant depth. This is an
        # occlusion warning only. It neither moves the mesh nor certifies contact.
        def xy(value):
            return (value, fixed) if along == 0 else (fixed, value)

        z = front_at(triangles, *xy(edge), owner=owner)

        def gap(value):
            other = front_at(against, *xy(value))
            return None if z is None or other is None else round(z-other, 3)

        limit = min(max(edge, goal-tolerance), goal+tolerance)
        result["depth_gap_mm"] = {"current": gap(edge), "limit": gap(limit), "target": gap(goal)}
    return result


def validate(plan):
    require(plan.get("schema") == "daps.shape.1" and type(plan.get("frame")) is int, "invalid plan or frame")
    require(plan.get("views") and plan.get("groups") and plan.get("scans"), "empty plan")
    for key, view in plan["views"].items():
        require(view.get("projection") == "ortho", "orthographic reference required")
        vector(view["origin_px"], 2)
        require(min(vector(view["size"], 2)) > 0, "image size")
        require(vector([view["mm_per_px"]], 1)[0] > 0, "unit scale")
        x, y = vector(view["right"], 3), vector(view["up"], 3)
        require(max(abs(dot(x, y)), abs(dot(x, x)-1), abs(dot(y, y)-1)) < 1e-5, "view basis")
    for names in plan["groups"].values():
        require(isinstance(names, list) and names and all(isinstance(p, str) and p.strip() for p in names)
                and len(set(names)) == len(names), "explicit unique mesh names required")
    used = set()
    for item in plan["scans"]:
        require(item.get("id") and item["id"] not in used and item.get("repair"), "unique scan and repair required")
        used.add(item["id"])
        require(item["group"] in plan["groups"] and item["view"] in plan["views"], "unknown group or view")
        require(item["mode"] in MODES and item["points"], "missing samples")
        if "against" in item:
            require(item["mode"] in ("top", "bottom", "left", "right"), "depth probe needs an outer edge")
            require(item["against"] in plan["groups"] and
                    not set(plan["groups"][item["against"]]).intersection(plan["groups"][item["group"]]),
                    "depth probe requires a separate reference group")
        require(vector([item["tolerance_px"]], 1)[0] >= 0, "negative tolerance")
        size = plan["views"][item["view"]]["size"]
        for pt in item["points"]:
            require(isinstance(pt, (tuple, list)) and len(pt) in (2, 3), "invalid sample length")
            if len(pt) == 3:
                require(item["mode"].startswith("gap-") and vector(pt, 3)[2] > 0, "invalid target width")
                axis = 0 if item["mode"].endswith("x") else 1
                require(pt[axis] - pt[2]/2 >= 0 and pt[axis] + pt[2]/2 < size[axis], "gap outside sheet")
            require(all(0 <= n < limit for n, limit in zip(vector(pt[:2], 2), size)), "point outside sheet")


def project(meshes, names, view, depth=False):
    ox, oy = view["origin_px"]
    scale = view["mm_per_px"]
    x, y = view["right"], view["up"]
    normal = (x[1]*y[2]-x[2]*y[1], x[2]*y[0]-x[0]*y[2], x[0]*y[1]-x[1]*y[0])
    result = []
    for name in names:
        require(name in meshes, "missing mesh " + name)
        vertices, faces = meshes[name]
        require(len(vertices) > 0 and len(faces) > 0, "empty mesh " + name)
        points = []
        for p in vertices:
            p = vector(p, 3)
            xy = (ox + dot(p, x)/scale, oy - dot(p, y)/scale)
            points.append(xy + (dot(p, normal),) if depth else xy)
        for face in faces:
            require(len(face) == 3 and all(type(i) is int and 0 <= i < len(points) for i in face),
                    "triangles with valid indices required")
            a, b, c = (points[i] for i in face)
            area = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])
            if abs(area) > EPS:
                result.append((name, a, b, c))
    return result


def coverage(names, rows):
    """Count edge ownership, including both sides of a slit, without counting twice per sample."""
    hits = dict.fromkeys(names, 0)
    for row in rows:
        part = row.get("part")
        for name in set(part if isinstance(part, list) else [part]):
            if name in hits:
                hits[name] += 1
    return {"samples_by_owner": hits, "unmeasured": [k for k, v in hits.items() if not v]}


def compare(plan, meshes):
    validate(plan)
    checks, cache = [], {}
    for item in plan["scans"]:
        view = plan["views"][item["view"]]

        def projected(group):
            key = item["view"], group
            if key not in cache:
                cache[key] = project(meshes, plan["groups"][group], view, depth=True)
            return cache[key]

        triangles = projected(item["group"])
        against = projected(item["against"]) if "against" in item else None
        rows = [sample(triangles, item["mode"], p, item["tolerance_px"], view["mm_per_px"], against)
                for p in item["points"]]
        bad = sum(row["state"] != "inside" for row in rows)
        checks.append({**{k: v for k, v in item.items() if k != "points"}, "flagged": bad, "samples": rows,
                       "coverage": coverage(plan["groups"][item["group"]], rows)})
    return {"schema": "daps.shape.report.1", "frame": plan["frame"], "checks": checks,
            "status": "review_deviation" if any(q["flagged"] for q in checks) else "review_visual",
            "visual": None, "signoff": None}


def check_plate(obj, view, mm, bpy):
    """Supports plain, unit-scale locked image empties, even in hidden collections."""
    require(obj and obj.type == "EMPTY" and obj.empty_display_type == "IMAGE" and obj.data is not None,
            "missing image empty")
    require(not obj.parent and not obj.constraints and not obj.animation_data and
            all(obj.lock_location) and all(obj.lock_rotation) and all(obj.lock_scale),
            "need a fixed, locked, unparented plate")
    image = obj.data
    require(image.source == "FILE" and list(image.size) == view["size"] and
            tuple(image.display_aspect) == (1.0, 1.0), "image dimensions or aspect changed")
    sha = (hashlib.sha256(image.packed_file.data).hexdigest() if image.packed_file
           else digest(bpy.path.abspath(image.filepath, library=image.library)))
    require(sha == view["image_sha256"], "reference image changed")
    m = obj.matrix_basis
    x, y = m.to_3x3().col[0], m.to_3x3().col[1]
    require(all(abs(i-j) < 1e-5 for a, b in ((x, view["right"]), (y, view["up"]))
                for i, j in zip(a, b)), "wrong direction or rescaled plate")
    w, h = image.size
    scale = mm * obj.empty_display_size / max(w, h)
    require(abs(scale - view["mm_per_px"]) < 1e-5, "plate scale changed")
    origin = [-obj.empty_image_offset[0]*w - m.translation.dot(x)*mm/scale,
              (1+obj.empty_image_offset[1])*h + m.translation.dot(y)*mm/scale]
    require(math.dist(origin, view["origin_px"]) < .01, "plate origin changed")
    return sha


def inspect_blender(plan, bpy):
    validate(plan)
    scene = bpy.context.scene
    require(scene.unit_settings.system == "METRIC", "explicit metric units required")
    require(scene.frame_current == plan["frame"] and scene.frame_subframe == 0, "wrong frame")
    mm = 1000 * scene.unit_settings.scale_length
    verified = {name: check_plate(scene.objects.get(v["empty"]), v, mm, bpy)
                for name, v in plan["views"].items()}
    graph = bpy.context.evaluated_depsgraph_get()
    meshes = {}
    for name in sorted({n for part in plan["groups"].values() for n in part}):
        ob = scene.objects.get(name)
        require(ob and ob.type == "MESH" and ob.visible_get() and not ob.is_instancer,
                "missing, hidden or instanced part " + name)
        current = ob.evaluated_get(graph)
        mesh = current.data
        mesh.calc_loop_triangles()
        meshes[name] = ([tuple(c*mm for c in (current.matrix_world @ v.co)) for v in mesh.vertices],
                        [tuple(t.vertices) for t in mesh.loop_triangles])
    result = compare(plan, meshes)
    result.update(plates=verified, groups=plan["groups"], blender=bpy.app.version_string)
    return result


def main():
    import bpy
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    require(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
            "use an isolated --background --factory-startup --disable-autoexec session")
    args = sys.argv[sys.argv.index("--") + 1:]
    require(len(args) == 2, "expected a .blend and a plan.json")
    model, spec = (Path(s).resolve(strict=True) for s in args)
    require(model.suffix.lower() == ".blend" and spec.suffix.lower() == ".json", "wrong input file types")
    model_id, plan_id = digest(model), digest(spec)
    plan = json.loads(spec.read_text("utf-8-sig"))
    validate(plan)
    require("FINISHED" in bpy.ops.wm.open_mainfile(filepath=str(model), load_ui=True, use_scripts=False)
            and Path(bpy.data.filepath).resolve() == model, "unable to read requested model")
    report = inspect_blender(plan, bpy)
    require(digest(model) == model_id and digest(spec) == plan_id, "input changed during check")
    report.update(model_sha256=model_id, plan_sha256=plan_id)
    print("DAPS_SHAPE " + json.dumps(report, ensure_ascii=False, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
