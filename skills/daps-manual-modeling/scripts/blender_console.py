"""DAPS local modeling console. One bounded trial, no scene edits or file I/O.

Run on Blender's main thread. The caller owns successful, unlinked Mesh copies.
Failure disposes only the trial copy. Never invokes supplied code or operators.
"""
from hashlib import sha256
import json
from math import isfinite
from time import perf_counter

import bpy
import bmesh
from mathutils import Vector
from mesh_guard import snapshot_mesh, check_step


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _state(obj):
    _require(obj.type == 'MESH' and obj.mode == 'OBJECT' and not obj.data.is_editmode,
             'sync edit mesh and enter object mode first')
    snap = snapshot_mesh(obj)
    key = [obj.name_full, obj.data.name_full, [tuple(row) for row in obj.matrix_world],
           snap.vertices, snap.faces, [tuple(e.vertices) for e in obj.data.edges],
           sorted(snap.selected), [(m.type, m.name, m.show_viewport) for m in obj.modifiers]]
    return snap, sha256(json.dumps(key, separators=(',', ':')).encode()).hexdigest()


def inspect(obj):
    """Return a revision token and the actual selected local coordinates."""
    snap, token = _state(obj)
    return dict(object=obj.name_full, token=token,
                selected={i: snap.vertices[i] for i in sorted(snap.selected)},
                counts=[len(snap.vertices), len(snap.edges), len(snap.faces)],
                layers=[layer.name for layer in obj.data.uv_layers],
                shape_keys=bool(obj.data.shape_keys))


def _vector(xyz):
    _require(len(xyz) == 3 and all(isfinite(x) for x in xyz), 'expected finite xyz')
    return Vector(xyz)


def comparison_svg(source, candidate, report):
    """Return a local wire preview for the caller to view before accepting."""
    before, token = _state(source)
    after = snapshot_mesh(candidate)
    _require(token == report['source'] and _geometry_id(after) == report['candidate'],
             'preview revision mismatch')
    focus = before.selected | set(range(len(before.vertices), len(after.vertices)))
    panels = []
    points = []
    for snap in (before, after):
        edges = sorted(tuple(sorted(e)) for e in snap.edges if e & focus)
        _require(0 < len(edges) <= 12000, 'isolate a smaller local selection')
        panels.append(edges)
        points.extend(snap.vertices[i] for e in edges for i in e)
    center = [(min(a)+max(a))/2 for a in zip(*points)]
    radius = max((Vector(p)-Vector(center)).length for p in points)
    _require(radius > 0, 'zero-size selection')
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="742" viewBox="0 0 1140 742">',
           '<rect width="1140" height="742" fill="#101922"/>',
           '<g font-family="Segoe UI,Microsoft YaHei,sans-serif" fill="#edf3fa">',
           '<text x="38" y="48" font-size="19" fill="#73ddcb">DAPS   /   BLENDER</text>',
           '<text x="38" y="94" font-size="30" font-weight="600">局部网格对照</text>',
           '<text x="1100" y="49" text-anchor="end" fill="#ffc97d" font-size="17">等待视觉复查</text>',
           f'<text x="1100" y="90" text-anchor="end" font-size="16">源网格 {token[:12]}　→　候选 {report["candidate"][:12]}</text>']
    for col, (label, project) in enumerate((
            ('XY', lambda x,y,z:(x,y)), ('XZ', lambda x,y,z:(x,z)),
            ('斜视', lambda x,y,z:((x-y)*.707107,(x+y-2*z)*.408248)))):
        cx = 264+335*col
        svg.append(f'<text x="{cx}" y="144" text-anchor="middle" font-size="17" fill="#9bb2c8">{label}</text>')
        for row, (snap, edges) in enumerate(zip((before,after),panels)):
            cy = 278+258*row
            svg.append(f'<rect x="{cx-161}" y="{cy-119}" width="322" height="238" rx="10" fill="#192735"/>')
            if col == 0:
                title = ('原件','候选')[row]
                svg.append(f'<text x="33" y="{cy+5}" font-size="18">{title}</text>')
            paths = [[],[]]
            for a,b in edges:
                bright = int((a in focus and b in focus) or
                             (row and frozenset((a,b)) not in before.edges))
                for cmd, i in (('M',a),('L',b)):
                    u,v = project(*(x-y for x,y in zip(snap.vertices[i],center)))
                    paths[bright].append(f'{cmd}{cx+u*106/radius:.2f},{cy-v*106/radius:.2f}')
            for path, color, width in zip(paths, ('#738ba2','#77e2cf'), (1.2,2)):
                if path:
                    svg.append(f'<path d="{"".join(path)}" fill="none" stroke="{color}" stroke-width="{width}"/>')
    svg.append('<text x="38" y="705" fill="#abbfd2" font-size="16">青色为选区内及新增连边　·　仅显示选区邻边　·　对象局部坐标，同尺度投影　·　不含材质、遮挡或修改器效果</text></g></svg>')
    return ''.join(svg)


def _geometry_id(snap):
    return sha256(repr((snap.vertices, sorted(tuple(sorted(e)) for e in snap.edges),
                        snap.faces)).encode()).hexdigest()


def _wall(bm, ring, rows):
    _require(len(ring) >= 3 and 1 <= len(rows) <= 32, 'expected closed rim and 1..32 rows')
    size = len(ring)
    # Orient the new strip opposite to the existing face along the shared edge.
    reverse = None
    for a, b in zip(ring, ring[1:] + ring[:1]):
        edge = bm.edges.get((a, b))
        _require(edge and edge.is_boundary and sum(e.is_boundary for e in a.link_edges) == 2,
                 'rim is not a simple open boundary or wall already present')
        same = edge.link_loops[0].vert == a
        if reverse is None:
            reverse = same
        _require(same == reverse, 'inconsistent rim winding')
    for row in rows:
        _require(len(row) == size, 'incomplete wall correspondence')
        new = [bm.verts.new(_vector(co)) for co in row]
        for i in range(size):
            j = (i+1) % size
            quad = (ring[i], ring[j], new[j], new[i])
            face = bm.faces.new(quad[::-1] if reverse else quad)
            _require(face.calc_area() > 0, 'collapsed wall face')
        ring = new


def trial(obj, *, token, indices, bounds, moves=None, rows=None, pairs=(),
          max_motion=None, tolerance=1e-5):
    """Fit selected points OR extend one already verified open rim.

    indices is the operator-confirmed ordered selection from inspect(), valid
    only for that token. moves are local deltas, rows absolute local positions.
    No arbitrary callbacks. All proposed edits stay in an unlinked mesh.
    """
    start = perf_counter()
    before, current = _state(obj)
    _require(current == token, 'stale revision or selection')
    _require(not obj.data.shape_keys and not obj.data.library and not obj.library,
             'use an independent local mesh without shape keys')
    _require(indices and all(type(i) is int for i in indices) and
             len(set(indices)) == len(indices) and set(indices) == before.selected,
             'selection mismatch')
    _require(bounds is not None and (moves is None) != (rows is None), 'choose one bounded edit')
    if moves is not None:
        _require(len(moves) == len(indices) and max_motion is not None, 'set a motion limit per fit')
    else:
        _require(pairs and max_motion is None, 'provide independent expected pairs for new wall')
        _require(len(pairs) == len(indices)*len(rows), 'need one pair per new wall vertex')
        expected = {tuple(map(tuple,pair)) for pair in pairs}
        prior = [before.vertices[i] for i in indices]
        # The work order specifies ordered anchor-to-anchor pairs independently
        # from the construction rows. Avoid searching the whole mesh per anchor.
        for row in rows:
            _require(len(row) == len(indices), 'incomplete wall correspondence')
            for a,b in zip(prior,row):
                _require((tuple(a),tuple(b)) in expected, 'pair_not_connected')
            prior = row
    scratch = obj.data.copy()
    try:
        bm = bmesh.new()
        try:
            bm.from_mesh(scratch)
            bm.verts.ensure_lookup_table()
            chosen = [bm.verts[i] for i in indices]
            _require(not any(v.hide for v in chosen), 'hidden selection')
            if rows is not None:
                _wall(bm, chosen, rows)
            else:
                for v, delta in zip(chosen, moves):
                    v.co += _vector(delta)
            bm.normal_update()
            _require(all(face.calc_area() > 0 for v in chosen for face in v.link_faces),
                     'degenerate local face')
            bm.to_mesh(scratch)
        finally:
            bm.free()
        scratch.update()
        edited = perf_counter()
        after = snapshot_mesh(scratch)
        if rows is not None:
            start_index = len(before.vertices)
            parent = indices
            for row in rows:
                child = list(range(start_index, start_index+len(indices)))
                for a,b,xyz in zip(parent,child,row):
                    _require(frozenset((a,b)) in after.edges and
                             (Vector(after.vertices[b])-_vector(xyz)).length <= tolerance,
                             'pair_not_connected')
                parent = child
                start_index += len(indices)
        # Both operations preserve all original vertex indices within this copy.
        _require(all(co == after.vertices[i] for i, co in enumerate(before.vertices)
                     if rows is not None or i not in before.selected), 'protected points changed')
        report = check_step(before, after, allowed_bbox=bounds, max_motion=max_motion,
                            vertex_map={i:i for i in range(len(before.vertices))},
                            expected_pairs=pairs if rows is None else (), allow_topology=rows is not None,
                            tolerance=tolerance)
        _require(report.ok, ', '.join(report.issues))
        _require(_state(obj)[1] == token, 'source changed during trial')
        candidate = _geometry_id(after)
        end = perf_counter()
        return scratch, dict(status='needs_visual_review', source=token,
                             candidate=candidate, stats=report.stats, selected=len(indices),
                             prepare_edit_ms=round((edited-start)*1000, 3),
                             verify_ms=round((end-edited)*1000, 3),
                             recheck=['geometry','visual','motion','uv','texture'])
    except BaseException:
        bpy.data.meshes.remove(scratch)
        raise
