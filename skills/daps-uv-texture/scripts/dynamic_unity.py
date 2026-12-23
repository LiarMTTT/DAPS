"""Build an explicit Unity Built-in import manifest. Never modifies the FBX or Blender file."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from dynamic_check import opened, Snapshot, write, read
from dynamic_delivery import digest, handback
from dynamic_contract import need


def small_weights(snap, joints):
    """Match by rest position and UV in the tested Blender (-Z,Y) FBX -> Unity convention."""
    sel = np.zeros(len(snap.xyz), bool)
    for v, links in enumerate(snap.weights):
        params = [(b,w) for b,w in links if w > 0]
        need(1 <= len(params) <= 4 and all(b in joints and 0 < w <= 1 for b,w in params)
             and abs(sum(w for _,w in params) - 1.) < 1e-6, "expected normalized, up to four bone weights")
        sel[v] = min(w for _,w in params) < .001
    if not sel.any():
        return []
    vertices = snap.vertices[sel[snap.vertices]]
    samples = np.unique(np.column_stack((snap.uv[sel[snap.vertices]], vertices)), axis=0)
    need(len(set(vertices.tolist())) == int(sel.sum()), "unreferenced weighted vertex")
    rows, groups = [], {}
    for u, v, index in samples:
        i = int(index)
        x, y, z = snap.xyz[i]
        rest = np.array([-x, z, -y], float)
        active = sorted(((b,w) for b,w in snap.weights[i] if w > 0), key=lambda it: (-it[1], it[0]))
        key = (float(u), float(v))
        for pos in groups.setdefault(key, []):
            need(np.linalg.norm(rest - pos) >= .000004, "ambiguous rest positions on an identical UV")
        groups[key].append(rest)
        rows.append(dict(uv=list(key), rest=rest.tolist(), bone=[b for b,_ in active], value=[w for _,w in active]))
    for j in np.flatnonzero(~sel[snap.vertices]):
        key = tuple(snap.uv[j])
        if key in groups:
            x,y,z = snap.xyz[snap.vertices[j]]
            need(all(np.linalg.norm(pos - [-x,z,-y]) >= .000004 for pos in groups[key]),
                 "another vertex could be mistaken for a small weight key")
    return rows


def manifest(candidate, fbx, plan, profile):
    need(fbx.suffix == ".fbx" and all(c.isalnum() or c in "-_" for c in fbx.stem), "invalid FBX name")
    sc, obj, rig = opened(candidate, plan)
    snap = Snapshot(obj)
    fps = sc.render.fps / sc.render.fps_base
    need(all(profile[k] == v for k,v in snap.lock.items()) and fps == profile["fps"] and
         sc.unit_settings.scale_length == profile["unit"] == 1.0, "review does not match the import candidate")
    need(all(np.array_equal(np.asarray(a.matrix_world), np.eye(4)) for a in (obj, rig)) and
         not obj.modifiers[0].use_deform_preserve_volume and len(obj.data.uv_layers) == 1,
         "expects identity transforms, single UV and linear skinning")
    def hierarchy(bone):
        yield bone.name
        for child in sorted(bone.children, key=lambda item: item.name):
            yield from hierarchy(child)
    joints = [name for root in rig.data.bones if not root.parent for name in hierarchy(root)]
    need(len(joints) == profile["joints"] and sum(b.parent is None for b in rig.data.bones) == 1,
         "expected one identified export hierarchy")
    result = []
    for i, entry in enumerate(snap.routes):
        seed = snap.textures[i][0].filepath
        base, orm = entry["base"], entry["orm"]
        tag = Path(seed).name.removesuffix("_BaseColor.png")
        need(tag and all(c.isalnum() or c in "-_" for c in tag), "name the images <label>_BaseColor.png and <label>_ORM.png")
        size, h = base["size"]
        need(size == h and size >= 32 and size <= 8192 and not size & (size - 1)
             and base["size"] == orm["size"], "expected paired square power-of-two maps")
        for suffix, img in (("BaseColor", base), ("ORM", orm)):
            image = fbx.parent / "Textures" / (tag + "_" + suffix + ".png")
            need(image.resolve(strict=True) == image and digest(image) == img["sha256"], "image changed or redirected")
        params = entry["parameters"]
        spec = 2 * params["Specular IOR Level"]
        need(entry["double_sided"] and params["Alpha"] == 1 and 1 <= params["IOR"] <= 2.5 and 0 <= spec <= 1,
             "opaque double-sided material with standard IOR and specular weight required")
        need(not any(c in entry["name"] for c in '<>:"/\\|?*') and ".." not in entry["name"], "invalid material name")
        result.append(dict(label=tag,slot=entry["name"],size=size,
                           triangles=int((snap.mat[snap.faces] == i).sum()),baseHash=base["sha256"],
                           ormHash=orm["sha256"],ior=params["IOR"],specular=spec))
    need(all(len({x[k].casefold() for x in result}) == len(result) for k in ("label","slot")),
         "duplicate material names or labels")
    template = HERE.parent / "assets/unity/DapsORM.shader"
    need(digest(template) == digest(fbx.parent / template.name), "shader template changed")
    return dict(schema="daps.surface.unity.1", fbx=fbx.stem, fbxHash=digest(fbx), shaderHash=digest(template),
                maps=result,bones=joints,frames=plan["range"][1]-plan["range"][0]+1,fps=int(fps) if fps.is_integer() else fps,
                weights=small_weights(snap, set(joints)))


def main():
    need(bpy.app.background and not bpy.data.filepath and all(x in sys.argv[:sys.argv.index("--")]
         for x in ("--factory-startup", "--disable-autoexec", "--offline-mode")), "fresh offline process only")
    parser = argparse.ArgumentParser(allow_abbrev=False,description=__doc__)
    for key in ("report","source","candidate","fbx","out"):
        parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    report, src, dst, fbx = (p.resolve(strict=True) for p in (args.report,args.source,args.candidate,args.fbx))
    dest = args.out.absolute()
    need(not dest.exists() and dest.parent.is_dir() and dest.resolve()==dest, "choose a new local manifest")
    start = digest(fbx)
    prior = handback(report,src,dst)
    plan = read(report.with_name("plan.json"))
    profile = read(report.with_name("profile.json"))
    data = manifest(dst,fbx,plan,profile)
    need(data["fbxHash"] == start == digest(fbx) and prior == handback(report,src,dst), "inputs changed while reading")
    write(dest,data)
    print("DAPS_RESULT",len(data["maps"]),"slots",len(data["weights"]),"small weight keys. Playback untested.")


if __name__ == "__main__":
    main()
