"""Compare two animated Blender copies with frozen topology, UV sampling and bone motion.

Run only in a fresh offline Blender process. The caller provides the two SHA-256
digests, the object, the exact review interval, permitted weights and optional
triangle regions. There is no operator for changing or saving either scene.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LIB = HERE / "_shared"
if not LIB.is_dir():
    LIB = HERE.parents[1] / "daps-general-modeling" / "scripts"
sys.path[:0] = [str(HERE), str(LIB)]

import bpy
import numpy as np
from dynamic_uv import cuts, require, seam_table, Strain
from uv_materials import inspect_slot
from uv_mesh import column, fingerprint
from uv_console import sha
from dynamic_contract import validate_plan, validate_results
from dynamic_delivery import load as read


def write(path, value):
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"),
                  default=lambda x: x.tolist())
        f.write("\n")


def opened(path, plan):
    require("FINISHED" in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False),
            "cannot open scene")
    bpy.context.preferences.filepaths.use_auto_save_temporary_files = False
    scene = bpy.context.scene
    first, last = plan["range"]
    require(scene.frame_start <= first < last <= scene.frame_end, "outside scene frames")
    scene.frame_set(first)
    obj = scene.objects.get(plan["object"])
    require(obj and obj.type == "MESH" and not obj.library and not obj.data.library and
            not obj.data.is_editmode and not obj.data.shape_keys and obj.instance_type == "NONE",
            "use an independent skinned mesh with no shape keys")
    mods = list(obj.modifiers)
    require(len(mods) == 1 and mods[0].type == "ARMATURE" and mods[0].object and
            mods[0].show_render and mods[0].show_viewport, "expected one active armature")
    return scene, obj, mods[0].object


def vertex_weights(obj):
    labels = [g.name for g in obj.vertex_groups]
    return [tuple(sorted((labels[x.group], x.weight) for x in v.groups))
            for v in obj.data.vertices]


def routing(obj):
    mesh = obj.data
    slots = column(mesh.polygons, "material_index")
    cache, rows, textures = {}, [], {}
    require(set(slots.tolist()) == set(range(len(obj.material_slots))), "missing or unused slot")
    for index, slot in enumerate(obj.material_slots):
        entry = inspect_slot(obj, index, cache)
        mat = slot.material
        require(not mat.animation_data and not mat.node_tree.animation_data and
                not mat.library and not obj.data.animation_data, "animated or linked sampling")
        require(slot.link == "DATA", "use mesh data material slots")
        require(entry["orm"] and entry["occlusion"], "expected explicit Base Color and packed RGB ORM")
        for key in ("base", "orm"):
            tex = entry[key]
            require(tex["interpolation"] == "Linear" and tex["extension"] == "EXTEND" and
                    tex["layer"] == mesh.uv_layers.active.name, "clamp, linear and active UV required")
        entry["faces"] = int(np.count_nonzero(slots == index))
        entry["double_sided"] = not mat.use_backface_culling
        tree = mat.node_tree
        bs = next(x for x in tree.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output)
        bs = bs.inputs["Surface"].links[0].from_node
        base = bs.inputs["Base Color"].links[0].from_node.image
        orm = bs.inputs["Roughness"].links[0].from_node.inputs["Color"].links[0].from_node.image
        require(not any(s.is_linked for s in bs.inputs if s.name not in ("Base Color","Roughness","Metallic"))
                and bs.inputs["Alpha"].default_value == 1, "use a single opaque Base Color + ORM pass")
        require(not any(getattr(t, "animation_data", None) or t.library for t in (base, orm)), "linked or animated texture")
        textures[index] = (base, orm)
        entry["parameters"] = {}
        for name in ("IOR", "Specular IOR Level", "Alpha"):
            socket = bs.inputs[name]
            require(not socket.is_linked, "unsupported linked parameter " + name)
            entry["parameters"][name] = float(socket.default_value)
        rows.append(entry)
    return rows, textures


def decoded(image, digest):
    # Exact cross-check against independently decoded, top-down raw RGB bytes.
    # The byte/linear buffer distinction depends on the image and Blender build.
    w, h = image.size
    require(not image.is_float and image.channels == 4, "expected byte RGB(A) buffers")
    arr = np.empty(w * h * 4, dtype="<f4")
    image.pixels.foreach_get(arr)
    arr = arr.reshape(h, w, 4)[::-1]
    require(np.isfinite(arr).all() and (arr[:, :, 3] == 1).all(), "transparency needs a dedicated pass")
    rgb = np.rint(arr[:, :, :3] * 255).clip(0, 255).astype("u1", order="C")
    if hashlib.sha256(rgb).hexdigest() != digest and image.colorspace_settings.name == "sRGB":
        for lo in range(0, h, 64):
            row = arr[lo:lo+64, :, :3]
            srgb = np.where(row <= .0031308, 12.92 * row, 1.055 * np.power(row, 1 / 2.4) - .055)
            rgb[lo:lo+64] = np.rint(srgb * 255).clip(0, 255)
    require(hashlib.sha256(rgb).hexdigest() == digest, "mismatched RGB bytes or colour conversion")
    return rgb


def edge_report(snapshot, textures, plan):
    counts, edges = cuts(snapshot.vertices, snapshot.starts, snapshot.uv, snapshot.mat)
    pairs = [e for e in edges if e.kind == "split"]
    records = [dict(vertices=e.vertices, faces=e.faces, slot=e.materials[0]) for e in pairs]
    protected = [dict(vertices=e.vertices, faces=e.faces, slots=e.materials)
                 for e in edges if e.kind == "material"]
    levels, steps = plan["mip_levels"], plan["steps"]
    for slot, tex_pair in textures.items():
        use = [i for i, e in enumerate(pairs) if e.materials[0] == slot]
        for k, key in enumerate(("base", "orm")):
            code = snapshot.routes[slot][key]["sha256"]
            pixels = decoded(tex_pair[k], plan["rgb_sha256"][code])
            if use:
                score = seam_table([pairs[i] for i in use], {slot: pixels}, levels=levels,
                                   steps=steps, srgb=(key == "base"))
                for i, values in zip(use, score.max(axis=1)):
                    records[i][key] = np.round(values, 5).tolist()
            del pixels
    return dict(counts=counts, split=records, protected=protected, levels=levels, steps=steps)


class Snapshot:
    def __init__(self, obj):
        m = obj.data
        self.xyz = column(m.vertices, "co", 3, "<f4")
        self.vertices = column(m.loops, "vertex_index")
        self.starts = column(m.polygons, "loop_start")
        self.tri = column(m.loop_triangles, "vertices", 3)
        self.faces = column(m.loop_triangles, "polygon_index")
        self.mat = column(m.polygons, "material_index")
        self.uv_name = m.uv_layers.active.name
        self.uv = column(m.uv_layers.active.uv, "vector", 2, "<f4")
        require(np.isfinite(self.uv).all() and self.uv.min() >= 0 and self.uv.max() <= 1,
                "single 0-1 tile required")
        uv3 = self.uv[column(m.loop_triangles, "loops", 3)]
        self.measure = Strain(self.xyz, self.tri, uv3)
        require((self.measure.uv_area != 0).all(), "zero area UV triangle")
        self.weights = vertex_weights(obj)
        self.routes, self.textures = routing(obj)
        self.lock = dict(geometry=fingerprint(self.xyz, self.vertices, self.starts, self.tri, self.faces),
                         normals=fingerprint(column(m.corner_normals, "vector", 3, "<f4")),
                         uv=fingerprint(self.uv_name, self.uv, column(m.edges, "use_seam", dtype=bool)),
                         slots=fingerprint(self.mat), triangles=len(self.tri), vertices=len(self.xyz),
                         faces=len(self.starts), routes=self.routes, layer=self.uv_name,
                         negative_uv=int((self.measure.uv_area < 0).sum()))

    def evaluate(self, obj, arm):
        graph = bpy.context.evaluated_depsgraph_get()
        ob = obj.evaluated_get(graph)
        rig = arm.evaluated_get(graph)
        m = ob.data
        require(len(m.vertices) == len(self.xyz) and
                np.array_equal(self.vertices, column(m.loops, "vertex_index")) and
                np.array_equal(self.starts, column(m.polygons, "loop_start")) and
                np.array_equal(self.mat, column(m.polygons, "material_index")) and
                np.array_equal(self.uv, column(m.uv_layers[self.uv_name].uv, "vector", 2, "<f4")) and
                [x.name for x in m.materials] == [r["name"] for r in self.routes],
                "evaluated topology, face slot or UV drift")
        # Tessellation may change even when the original polygon loops do not.
        actual = column(m.loop_triangles, "vertices", 3)
        changed = int(np.any(self.tri != actual, axis=1).sum())
        pose = np.array([np.array(b.matrix, dtype="<f4") for b in rig.pose.bones])
        require(np.isfinite(pose).all(), "invalid pose")
        key = fingerprint(np.asarray(rig.matrix_world), np.asarray(ob.matrix_world), pose)
        return column(m.vertices, "co", 3, "<f4"), key, changed


def row(indices, hi, lo):
    a, b = hi[indices], lo[indices]
    return [float(a.max()), float(b.min()), int(indices[a.argmax()]), int(indices[b.argmin()]),
            int(np.count_nonzero(a > 2)), int(np.count_nonzero(b < .5))]

def compare(paths, plan):
    first, last = plan["range"]
    rows, edge_data, frozen, allowed, regions, pose_hash = [], None, None, None, {}, []
    for version, path in enumerate(paths):
        sc, ob, arm = opened(path, plan)
        snap = Snapshot(ob)
        bones = [(b.name, b.parent.name if b.parent else None, list(map(list, b.matrix_local))) for b in arm.data.bones]
        snap.lock.update(rig=fingerprint(bones), joints=len(bones),
                         fps=sc.render.fps / sc.render.fps_base, unit=sc.unit_settings.scale_length)
        if version == 0:
            frozen = snap.lock
            reference = snap.weights
            allowed = np.zeros(frozen["vertices"], bool)
            permitted = plan["weight_vertices"]
            require(all(v < len(allowed) for v in permitted), "unknown weight vertex")
            allowed[permitted] = True
            regions = {"all": np.arange(len(snap.tri))}
            for key, tri in plan["regions"].items():
                require(max(tri) < len(snap.tri), "unknown triangle")
                regions[key] = np.asarray(tri, dtype=int)
            edge_data = edge_report(snap, snap.textures, plan)
        else:
            require(frozen == snap.lock, "geometry, normal, sampling, rig, FPS or unit changed")
            changed = [i for i, (a, b) in enumerate(zip(reference, snap.weights)) if a != b]
            require(all(allowed[v] for v in changed), "weights outside the permitted region changed")
        for f in range(first, last + 1):
            sc.frame_set(f)
            points, key, diagonal = snap.evaluate(ob, arm)
            protected = fingerprint(points[~allowed])
            if version == 0:
                rows.append(dict(frame=f, rig=key, protected=protected))
                pose_hash.append(key)
            item = rows[f - first]
            require(item["rig"] == key and item["protected"] == protected,
                    "skeleton motion or protected coordinates differ at frame " + str(f))
            hi, lo, area = snap.measure.measure(points)
            state = {k: row(ix, hi, lo) for k, ix in regions.items()}
            state["tessellation"] = diagonal
            state["area_min"] = float(area.min())
            item["candidate" if version else "source"] = state
            if f == first:
                initial = points
        frozen_return = float(np.max(np.linalg.norm(points - initial, axis=1)))
        if version == 0:
            before = frozen_return
        else:
            after = frozen_return
        require(routing(ob)[0] == frozen["routes"], "material changed during playback")
    frozen["changed_weights"] = changed
    frozen["return_error"] = [before, after]
    frozen["poses"] = fingerprint(pose_hash)
    files = {}
    for index, pair in snap.textures.items():
        for key, image in zip(("base", "orm"), pair):
            if not image.packed_file:
                require(image.filepath.startswith("//"), "use relative or packed candidate images")
                original_path = Path(bpy.path.abspath(image.filepath)).absolute()
                path = original_path.resolve(strict=True)
                require(path == original_path, "redirected candidate image")
                rel = path.relative_to(paths[1].parent).as_posix()
                value = frozen["routes"][index][key]["sha256"]
                require(sha(path) == value, "changed candidate texture")
                files[rel] = value
    return frozen, rows, edge_data, files


def main():
    require(bpy.app.background and not bpy.data.filepath and all(v in sys.argv[:sys.argv.index("--")]
            for v in ("--factory-startup", "--disable-autoexec", "--offline-mode")), "fresh offline process only")
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    for key in ("source", "candidate", "plan", "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    opt = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    src, dst, spec = (p.resolve(strict=True) for p in (opt.source, opt.candidate, opt.plan))
    require(src.suffix.lower() == dst.suffix.lower() == ".blend" and not src.samefile(dst),
            "two independent blend files are required")
    plan = read(spec)
    validate_plan(plan)
    digests = [plan["input_sha256"], plan["candidate_sha256"]]
    require([sha(src), sha(dst)] == digests, "stale review inputs")
    out = opt.out.absolute()
    require(out.resolve() == out and not out.exists(), "choose a new non-linked output directory")
    out.mkdir(parents=True)
    try:
        profile, frames, edges, images = compare((src, dst), plan)
        require([sha(src), sha(dst)] == digests and read(spec) == plan, "input changed during inspection")
        summary = validate_results(plan, profile, frames, edges)
        parts = {"plan.json": plan, "profile.json": profile, "frames.json": frames, "edges.json": edges}
        for name, value in parts.items():
            write(out / name, value)
        report = dict(schema="daps.uv.dynamic.1", status="needs_visual_review", signoff=None,
                      blender=bpy.app.version_string, input_sha256=digests[0], candidate_sha256=digests[1],
                      summary=summary, files={name: sha(out / name) for name in parts},
                      external_images=images, delivery=None)
        write(out / "report.json", report)
        print("DAPS_RESULT", report["status"], summary, flush=True)
    except Exception as exc:
        write(out / "failed.json", dict(status="failed", reason=str(exc)))
        raise


if __name__ == "__main__":
    main()
