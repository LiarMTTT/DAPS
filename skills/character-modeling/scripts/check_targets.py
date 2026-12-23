"""Report which base meshes actually changed. Run in a fresh Blender background process."""
import argparse
from array import array
from hashlib import sha256
import json
import math
from pathlib import Path
import sys


def summarize_scene(bpy):
    records = {}
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        if obj.mode != 'OBJECT' or obj.name in records:
            raise ValueError('需要对象模式和唯一部件名 ' + obj.name)
        mesh = obj.data
        topology = sha256()
        for items, field, size in ((mesh.edges, 'vertices', 2), (mesh.loops, 'vertex_index', 1),
                                   (mesh.polygons, 'loop_total', 1)):
            data = array('i', [0]) * (size * len(items))
            items.foreach_get(field, data)
            topology.update(len(data).to_bytes(8, 'little'))
            topology.update(data)
        points = array('f', [0]) * (3 * len(mesh.vertices))
        mesh.vertices.foreach_get('co', points)
        if not all(map(math.isfinite, points)):
            raise ValueError('控制点坐标无效 ' + obj.name)
        topology.update(len(points).to_bytes(8, 'little'))
        records[obj.name] = (topology.hexdigest(), sha256(points).hexdigest())
    if not records:
        raise ValueError('当前场景没有网格')
    return records


def compare(before, after, targets, protect=()):
    wanted, locked = set(targets), set(protect)
    if (not wanted or wanted & locked or len(wanted) != len(targets)
            or len(locked) != len(protect) or any(not n.strip() for n in wanted | locked)):
        raise ValueError('目标与保护名单须明确、互斥且无重复')
    shared = before.keys() & after.keys()
    changed = {n for n in shared if before[n] != after[n]}
    retopo = {n for n in shared if before[n][0] != after[n][0]}
    missing = (wanted | locked) - shared
    unrelated = changed - wanted
    removed, added = before.keys() - after.keys(), after.keys() - before.keys()
    untouched = (wanted & shared) - changed
    if missing or removed or added or retopo:
        state = 'recheck_mapping'
    elif locked & changed:
        state = 'protected_changed'
    elif untouched:
        state = 'missed_target'
    elif unrelated:
        state = 'review_scope'
    else:
        state = 'needs_visual_review'
    return dict(schema='daps.character.targets.1', status=state, common=len(shared),
                targets_sorted=sorted(wanted), changed=sorted(changed), unchanged_targets=sorted(untouched),
                outside_targets=sorted(unrelated), protected_changed=sorted(locked & changed),
                topology_or_order_changed=sorted(retopo), added=sorted(added), removed=sorted(removed),
                missing=sorted(missing), signoff=None, writes_mesh=False,
                coverage='仅比较同名对象的局部基础点坐标、点序和连接。单独复查对象身份、局部范围、变换、形态键、修改器和外观。')


def digest(f):
    h = sha256()
    with f.open('rb') as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    import bpy
    if not (bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
            and '--disable-autoexec' in sys.argv):
        raise ValueError('须在全新后台 Blender 中禁用脚本自动执行')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf8')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('before', type=Path)
    p.add_argument('after', type=Path)
    p.add_argument('--target', action='append', required=True)
    p.add_argument('--protect', action='append', default=[])
    p.add_argument('--report', type=Path)
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    files = [f.resolve(strict=True) for f in (args.before, args.after)]
    if any(not f.is_file() or f.suffix.lower() != '.blend' for f in files):
        p.error('输入须为已保存的 .blend 工程')
    hashes = [digest(f) for f in files]
    scenes = []
    for f in files:
        if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(f), load_ui=False, use_scripts=False):
            raise ValueError('工程读取失败')
        scenes.append(summarize_scene(bpy))
    result = compare(*scenes, args.target, args.protect)
    if [digest(f) for f in files] != hashes:
        raise ValueError('核对期间源件发生变化，须重新取样')
    result.update(before_sha256=hashes[0], after_sha256=hashes[1])
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.report:
        if args.report.suffix.lower() != '.json':
            p.error('报告须为新的 .json 文件')
        with args.report.open('x', encoding='utf8') as out:
            out.write(text + '\n')
    else:
        print(text)


if __name__ == '__main__':
    main()
