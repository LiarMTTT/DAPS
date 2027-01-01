"""Small, host-neutral consumers of revisioned DAPS geometry. No bpy or live I/O."""
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

SKILLS = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=None)
def _tool(skill, filename):
    # Targets are constants below, never tool arguments from a model or report.
    path = SKILLS / skill / 'scripts' / (filename + '.py')
    if not path.is_file() or path.resolve() != path or not (SKILLS / skill / 'SKILL.md').is_file():
        raise ValueError('请先安装匹配的 DAPS 专项 ' + skill)
    spec = spec_from_file_location('_daps_' + skill.replace('-', '_') + '_' + filename, path)
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(spec.name, None)
        raise
    return module


SINGLE_PARTS = {
    'assess': ('rig', 'shapes'), 'mesh-check': (), 'topology-check': (), 'hair-study': ('uv',),
    'rig-check': ('rig',), 'material-readback': ('uv',), 'base-register': ('rig','shapes'),
    'topology-plan': (), 'shape-review': (), 'hair-review': (), 'diagnose': ('uv',),
}
PAIR_PARTS = {'character-review': (), 'key-compare': ('rig','shapes'), 'base-check': ('uv','rig','shapes')}


def required(mode):
    return SINGLE_PARTS.get(mode, PAIR_PARTS.get(mode, ()))


def _metric(page):
    if not page.meta['scale_known'] or page.meta['unit'] != '工程毫米':
        raise ValueError('原始比例未确认，不能按毫米进行保护区或位移判定')
    return page['p'].astype(float) * .001


def _surface(page):
    if page.meta.get('schema') != 'pcme.geometry.1' or page.meta.get('basis') != 'local_rest':
        raise ValueError('需要同一坐标系的原始多边面数据')
    faces = tuple(tuple(p.tolist()) for p in page.polygons())
    edges = {tuple(sorted((a, b))) for f in faces for a,b in zip(f, f[1:] + f[:1])}
    return faces, tuple(sorted(edges))


def _topology(page, faces, edges):
    tool = _tool('daps-topology-optimization', 'edit_check')
    dependencies = tuple(k for k, exists in (('shape_keys', page.meta['shape_count']),
        ('armature', page.meta['bone_count']), ('uv', page.meta['uv_names'])) if exists)
    return tool.Snapshot(page.meta['name'], tuple(map(tuple, page['p'].tolist())), faces, edges,
                         tuple(page['vid'].tolist()), dependencies=dependencies, id_attribute='vid')


def _layout(page):
    return _tool('daps-rigging', 'skin_compare').layout_key(len(page['vid']), page['loops'], page['counts'])


def _weights(page, name):
    names = page.meta['groups']
    if name in names:
        return page['weights'][:, names.index(name)]


def _pairs(page):
    arrays, meta = page['keys'], page.meta['keymeta']
    # PCME stores absolute key positions. Compare at the key storage precision.
    neutral = page['p'].astype(arrays.dtype, copy=False)
    for i, item in enumerate(meta):
        parent = item['rel']
        yield (i+1, item['name'], meta[parent]['name'] if parent >= 0 else 'Basis', item['group'],
               arrays[parent] if parent >= 0 else neutral, arrays[i],
               (item['min'], item['max']))


def assess(page):
    """Full local assessment, including relative key masks. No modifier-stack evaluation."""
    import numpy as np
    if not page.meta['whole_scene']:
        raise ValueError('网格密度与覆盖率需要全模，请移除 --rings')
    _, edges = _surface(page)
    protections = [k for k, exists in (('shape_keys', page.meta['shape_count']),
                  ('vertex_groups', page.meta['groups']), ('uv_layers', page.meta['uv_names'])) if exists]
    group = lambda k: _weights(page, k)
    regions = [dict(name=page.meta['selection'], vertices=np.flatnonzero(page['selected']).tolist())]
    result = _tool('daps-mesh-assessment', 'geometry').inspect_arrays(
        page.meta['name'], page['p'], np.asarray(edges, dtype=int).reshape(-1, 2),
        page['tri'], page['tf'], len(page['fid']), set(np.flatnonzero(page['counts'] == 3).tolist()),
        regions=regions, group=group, key_pairs=_pairs(page), protection=protections,
        warnings=['rest_geometry_only', 'polygon_edges_only', 'no_modifier_evaluation'])
    result.update(unit=page.meta['unit'], basis=page.meta['basis'], model=page.model, revision=page.revision)
    return result


def _registration(page):
    """Fingerprints address the current template only. Matching counts cannot register a second mesh."""
    import hashlib
    import numpy as np
    if not page.meta['whole_scene']:
        raise ValueError('素体登记需要完整原件，请移除 --rings')
    ids = np.ascontiguousarray(page['vid'], dtype='<i8')
    return dict(coverage='rest_inventory', layout=_layout(page),
                vertex_order_sha256=hashlib.sha256(ids.tobytes()).hexdigest(),
                bone_roots=sum(not x.get('parent') for x in page.meta['bones']),
                groups=len(page.meta['groups']), locked_total=int(page['locked'].sum()),
                seams=len(page['seams']), relative_keys=sum(v['rel'] >= 0 for v in page.meta['keymeta']),
                scale_confirmed=bool(page.meta['scale_known']), neck_verified=False, fit_performed=False)


def _uv_diagnosis(page):
    """Use original polygon corners, including UV splits. UDIM, mirrors and folds need review."""
    import numpy as np
    counts = page['counts']
    starts = np.cumsum(counts, dtype=np.int64) - counts
    n = len(page['loops'])
    following = np.arange(1, n + 1)
    following[starts + counts - 1] = starts
    summaries = []
    for i, layer in enumerate(page['uv']):
        a = layer.astype(float)
        b = a[following]
        # Signed polygon area can also cancel on a self-intersection.
        twice_area = np.add.reduceat(a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0], starts) if n else np.array([])
        zero = np.flatnonzero(np.abs(twice_area) <= 2e-12)
        summaries.append(dict(layer=i, zero_signed_area=len(zero),
            sample_faces=page['fid'][zero[:3]].tolist(), reversed_winding=int((twice_area < -2e-12).sum()),
            outside_unit_corners=int(((a < 0) | (a > 1)).any(axis=1).sum())))
    active=page.meta.get('uv_active',0)
    shown=summaries[:4]
    if 4<=active<len(summaries):shown[-1]=summaries[active]
    return dict(coverage='corner_uv', state='review' if summaries else 'missing_uv',active_layer=active,
                seams=len(page['seams']), layers=shown, omitted_layers=max(0, len(summaries)-4),
                overlap_checked=False, dynamic_checked=False)


def _sections(page, hair, *, levels=None):
    """Sample only wholly selected triangles in rest space. Do not fill gaps or fit reference images."""
    import numpy as np
    points = _metric(page) * 1000.
    tri = page['tri']
    tri = tri[page['selected'][tri].all(axis=1)]
    out = dict(coverage='selected_rest_sections', axis='local_z', triangles=len(tri), sections=[],
               reference_aligned=False, evaluated=False)
    if not len(tri):
        return dict(out, state='no_complete_triangle')
    z = points[:, 2]
    zmin, zmax = z[tri].min(axis=1), z[tri].max(axis=1)
    lo, hi = float(zmin.min()), float(zmax.max())
    if hi - lo < 1e-8:
        return dict(out, state='flat_on_axis')
    if hair:
        tool = _tool('character-modeling', 'strand_profile')
        coords = points.tolist()
    else:
        tool = _tool('daps-general-modeling', 'shape_review')
    for at in levels if levels is not None else [lo + (hi-lo)*frac for frac in (.75, .5, .25)]:
        cross = tri[(zmin <= at + 1e-8) & (zmax >= at - 1e-8)]
        if hair:
            detail = tool.section(coords, cross.tolist(), at)
            for key in ('z_mm','span_x_mm','span_y_mm'):
                if detail.get(key) is not None:
                    detail[key] = round(detail[key], 2)
        else:
            spans = tool.spans(((0,*t) for t in points[cross][:,:,(0,2)].tolist()), at, 0)
            detail = dict(z_mm=round(at, 2), intervals=len(spans),
                          span_x_mm=round(spans[-1][1]-spans[0][0], 2) if spans else None,
                          covered_x_mm=round(sum(s[1]-s[0] for s in spans), 2))
        out['sections'].append(detail)
    incomplete = any((r['state']!='single' if hair else not r['intervals']) for r in out['sections'])
    return dict(out, state='reselect_or_review' if incomplete else 'measured')


def _polygon_summary(info):
    return dict(edges=info['edges'], quads=info['quads'], triangles=info['triangles']['count'],
                ngons=info['ngons']['count'], boundary_edges=info['boundary_edges']['count'],
                errors={k:v['count'] for k,v in info['errors'].items()},
                review={k:v['count'] for k,v in info['review'].items()})


def inspect(page, mode):
    """Return a small result. Full arrays and per-region measurements stay with the caller."""
    import numpy as np
    if not set(required(mode)) <= set(page.meta['parts']):
        raise ValueError('缺少附加页 ' + ','.join(required(mode)))
    result = dict(task=mode, basis=page.meta['basis'], local=not page.meta['whole_scene'],
                  writes_mesh=False, signoff=None, coverage='polygon_edges_only')
    if mode == 'assess':
        detail = assess(page)
        result.update(schema=detail['schema'], regions=len(detail['regions']), keys=len(detail['shape_keys']),
                      shape_key_vertices=detail['coverage']['shape_key_vertices'], warnings=detail['warnings'][:6],
                      original_triangles=detail['base']['original_triangle_faces'])
    elif mode in ('topology-check', 'mesh-check', 'topology-plan'):
        if mode == 'topology-plan' and result['local']:
            raise ValueError('拓扑规划需要全模基线，请移除 --rings')
        info = _tool('daps-topology-optimization', 'edit_check').inspect(_topology(page, *_surface(page)))
        result.update(_polygon_summary(info), boundary_includes_crop=result['local'])
        if mode == 'topology-plan':
            result.update(dependencies=dict(keys=page.meta['shape_count'], bones=page.meta['bone_count'],
                                            uv_layers=len(page.meta['uv_names'])), plan_approved=False)
    elif mode == 'base-register':
        result.update(_registration(page))
    elif mode == 'diagnose':
        result.update(_uv_diagnosis(page))
    elif mode in ('shape-review', 'hair-review'):
        result.update(_sections(page, mode == 'hair-review'))
    elif mode == 'hair-study':
        if not len(page['uv']):
            raise ValueError('缺少 UV 层，不能分析发束分岛')
        polygons = tuple(tuple(f.tolist()) for f in page.polygons())
        corners = np.split(page['uv'][0], np.cumsum(page['counts'])[:-1])
        info = _tool('character-modeling', 'hair_flow').describe(
            page['p'].tolist(), polygons, [x.tolist() for x in corners], page['material'].tolist())
        result.update(schema=info['schema'], regions=len(info['regions']), unused=info['unused_vertices'],
                      uv_charts=sum(len(x['uv_charts']) for x in info['regions']), uv_layer=page.meta['uv_names'][0])
    elif mode == 'rig-check':
        weights = page['weights']
        names = {b['name'] for b in page.meta['bones'] if b.get('deform', True)}
        active = [i for i, v in enumerate(page.meta['groups']) if v in names]
        result.update(layout=_layout(page), weight_columns=weights.shape[1], deform_groups=len(active),
                      weighted=int((weights[:, active] > .0001).any(axis=1).sum()), pose_checked=False)
    elif mode == 'material-readback':
        slots = page.meta['slots']
        channels = [k for v in slots.values() for k in v['images']]
        maps=page.meta.get('uv_maps',[])
        if maps:
            channels.extend(v['channel'] for v in maps)
            result.update(face_maps=len(maps),active_layer=page.meta['uv_active'],
                          mapped_faces={k[8:]:int((arr>0).sum()) for k,arr in page.arrays.items() if k.startswith('f_uvmap_')})
        result.update(slots=len(slots), material_slots=len(page.meta['materials']),
                      state='stored_images' if channels else 'no_stored_images', channels={k:channels.count(k) for k in sorted(set(channels))},
                      images=len({v for x in slots.values() for v in x['images'].values()}|{v['id'] for v in maps}),
                      coverage='slots_and_polygon_maps' if maps else 'stored_slots_only', rendered=False)
    else:
        raise ValueError('此专项没有原生几何检查入口')
    return result


def _key_deltas(before, after, order, tolerance):
    """Compare stored deltas relative to each key's actual parent, before drivers and pose evaluation."""
    import numpy as np
    def table(page):
        entries = list(_pairs(page))
        if len({row[1] for row in entries}) != len(entries):
            raise ValueError('存在同名形态键，需显式映射')
        return {row[1]: (row[4], row[5]) for row in entries}
    a, b = table(before), table(after)
    peak, changed = 0., 0
    for name in a.keys() & b.keys():
        p, v = a[name]
        q, w = b[name]
        diff = (w[order].astype(float) - q[order]) - (v.astype(float) - p)
        value = float(np.linalg.norm(diff, axis=1).max(initial=0.))
        peak = max(peak, value)
        changed += int(value > tolerance)
    return dict(matched=len(a.keys() & b.keys()), lost=len(a.keys() - b.keys()), added=len(b.keys() - a.keys()),
                metadata_equal=before.meta['keymeta']==after.meta['keymeta'],
                values_equal=bool(np.array_equal(before['values'], after['values'])),
                changed=changed, peak_mm=round(peak, 3), drivers_checked=False, posed=False)


def inspect_pair(before, after, mode, *, tolerance_mm=.01):
    """Read-only matched revisions. This cannot mint a fit, transfer, motion or edit receipt."""
    import numpy as np
    if mode not in PAIR_PARTS or type(tolerance_mm) not in (int, float) or not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError('无效的双版工序或毫米容差')
    for page in (before, after):
        if (page.meta['basis']!='local_rest' or not page.meta['whole_scene']
                or not set(PAIR_PARTS[mode]) <= set(page.meta['parts'])):
            raise ValueError('前后对照需要两份完整静置几何和对应附加页')
    if before.meta['uuid'] != after.meta['uuid']:
        raise ValueError('不能把不同工程的点号当作同一映射')
    ids = {int(v):i for i,v in enumerate(after['vid'])}
    if (len(ids) != len(after['vid']) or len(ids) != len(before['vid'])
            or set(before['vid'].tolist()) != ids.keys()):
        raise ValueError('两版稳定点号不完整，请转专项明确改网后的映射')
    order = np.array([ids[v] for v in before['vid'].tolist()], dtype=int)
    p, q = _metric(before), _metric(after)[order]
    delta = np.linalg.norm((q-p)*1000., axis=1)
    target = before['selected'] & ~before['locked']
    changed = delta > tolerance_mm
    def stat(mask):
        return dict(count=int(mask.sum()), moved=int((changed & mask).sum()),
                    peak_mm=round(float(delta[mask].max(initial=0.)), 3))
    layout = all(np.array_equal(before[k], after[k]) for k in ('vid','fid','counts','loops'))
    result = dict(task=mode, basis='local_rest', coverage='whole_stable_ids', writes_mesh=False, signoff=None,
                  source_model=before.model, candidate_model=after.model, layout_equal=layout,
                  tolerance_mm=tolerance_mm, target=stat(target), protected=stat(~target),
                  explicit_scope=bool(target.any() and not target.all()), state='review')
    if mode in ('key-compare', 'base-check'):
        keys = _key_deltas(before, after, order, tolerance_mm)
        result.update(keys=keys,
            weights_equal=before.meta['groups']==after.meta['groups'] and np.array_equal(before['weights'], after['weights'][order]),
            bind_equal=before.meta['bones']==after.meta['bones'] and all(
                np.array_equal(before[k], after[k]) for k in ('matrices','tails')))
        if mode=='key-compare' and not keys['matched']:
            result['state'] = 'no_matching_keys'
    if mode=='base-check':
        result.update(uv_equal=bool(layout and before.meta['uv_names']==after.meta['uv_names']
                                    and np.array_equal(before['uv'], after['uv'])),
                      protected_checked=False, socket_verified=False)
        if result['explicit_scope']:
            check = _tool('daps-base-mesh-fitting', 'fit_scope')
            if not result['protected']['moved']:
                check.assess_vertices(p, q, np.flatnonzero(~target), tolerance_mm)
            result['protected_checked'] = True
    if mode in ('character-review','base-check'):
        if not result['explicit_scope']:
            result['state'] = 'scope_required'
        elif result['protected']['moved']:
            result['state'] = 'protected_motion'
        elif not result['target']['moved']:
            result['state'] = 'target_unchanged'
    return result


def _patch_motion(before, after, limit_mm):
    """Measure a single replayed PCME patch. All coordinates here are rest-space mm."""
    import numpy as np
    if (not np.isfinite(limit_mm) or limit_mm < 0 or before.meta.get('patch') != 'pcme.patch/1'
            or after.meta.get('patch_count') != before.meta.get('patch_count', -2)+1):
        raise ValueError('需要连续的两版拓扑记录与有效的位移上限')
    old, new = ({v:i for i,v in enumerate(s['vid'].tolist())} for s in (before,after))
    op = after.meta['last_patch']
    added, retired = new.keys()-old.keys(), old.keys()-new.keys()
    if (len(old)!=len(before['vid']) or len(new)!=len(after['vid'])
            or sorted(added)!=sorted(after['added_ids'].tolist())
            or sorted(retired)!=sorted(after['retired_ids'].tolist())
            or op not in ('extrude_faces','inset_faces','bevel_edge','loop_cut','knife',
                          'split_edge','bridge','weld','delete_elements')):
        raise ValueError('新增点、退役点或拓扑工序对不上')
    allowed = set(before['vid'][before['selected'] & ~before['locked']].tolist())
    if not retired <= allowed:
        raise ValueError('退役点越出原授权范围')
    p, q = before['p'], after['p']
    if not np.isfinite(p).all() or not np.isfinite(q).all():
        raise ValueError('无效点坐标')
    # No existing point may be silently moved by a polygon patch.
    kept = old.keys() & new.keys()
    if not np.array_equal(p[[old[v] for v in kept]],q[[new[v] for v in kept]]):
        raise ValueError('拓扑操作改变了保留点坐标')
    names, ptr, parents, coeff, shifts = (after['vertex_source_'+k] for k in
                                          ('id','indptr','parents','weight','offset'))
    rows = {v:i for i,v in enumerate(names.tolist())}
    if (len(rows)!=len(names) or not added <= rows.keys() or len(ptr)!=len(names)+1 or ptr[0]!=0
            or not (np.diff(ptr)>0).all() or ptr[-1]!=len(parents) or len(parents)!=len(coeff)
            or shifts.shape!=(len(names),3)):
        raise ValueError('新点缺失可核验的来源')
    peak = 0.
    for v in added:
        i = rows[v]
        span = slice(ptr[i],ptr[i+1])
        ids, w = parents[span].tolist(), coeff[span]
        if (not set(ids)<=allowed or len(set(ids))!=len(ids) or not np.isfinite(w).all()
                or not np.isfinite(shifts[i]).all() or (w<0).any() or abs(w.sum()-1.)>1.e-9
                or (op!='extrude_faces' and shifts[i].any())):
            raise ValueError('无效的父点、权重或位移来源')
        src = p[[old[u] for u in ids]]
        anchor = src[0]+w@(src-src[0])
        actual = q[new[v]]-anchor
        if np.linalg.norm(actual-shifts[i])>1.e-6:
            raise ValueError('新增点实测位置与来源不符')
        peak = max(peak,float(np.linalg.norm(actual)))
        if op=='weld':
            if len(added)!=1 or len(retired)<2 or not set(ids)<=retired:
                raise ValueError('焊接点缺失来源')
            # Include the discarded end even when the weld ratio is zero or one.
            peak = max(peak,*(float(np.linalg.norm(q[new[v]]-p[old[u]])) for u in retired))
    return dict(kept=len(kept), inserted=len(added), retired=len(retired), peak_mm=peak,
                limit_mm=limit_mm, within_limit=bool(peak<=limit_mm+1.e-6))


def compare(before, after, *, max_move_mm=None, topology=False):
    """Check stable point identity, layout and protected geometry across two whole snapshots."""
    import numpy as np
    if (not before.meta['whole_scene'] or not after.meta['whole_scene'] or
            before.meta['uuid'] != after.meta['uuid'] or before.meta['unit'] != after.meta['unit']):
        raise ValueError('跨版对照需要同一工程和同单位的两份全模')
    tools = _tool('daps-topology-optimization', 'edit_check')
    surfaces = [_surface(p) for p in (before, after)]
    left, right = [_topology(p, *s) for p,s in zip((before,after), surfaces)]
    delta = tools.compare(left, right)
    index = {v:i for i,v in enumerate(right.ids)}
    mapping = {i:index[v] for i,v in enumerate(left.ids) if v in index}
    result = dict(layout_equal=_layout(before)==_layout(after), ids_equal=left.ids==right.ids,
                  mapped=len(mapping), status=delta['status'], lost=delta['missing_dependencies'],
                  triangle_policy=delta['triangle_policy'], coverage='polygon_edges_only', signoff=None,
                  polygons={k:_polygon_summary(delta[k]) for k in ('before','after')})
    # Layout and attached data are comparable even when distances cannot be
    # expressed in millimetres. Missing pages must never look like a match.
    for k in ('p', 'uv', 'weights', 'material', 'seams'):
        result[k+'_equal'] = bool(k in before.arrays and k in after.arrays and
                                  np.array_equal(before[k], after[k]))
    if max_move_mm is None and not all(x.meta['scale_known'] and x.meta['unit']=='工程毫米' for x in (before,after)):
        return dict(result, metric_check='scale_unknown', guard=None)
    guard = _tool('daps-general-modeling', 'mesh_guard')
    def capture(page, surface):
        faces, edges = surface
        return guard.Snapshot(tuple(map(tuple, _metric(page).tolist())), frozenset(map(frozenset, edges)), faces,
                              frozenset(np.flatnonzero(page['selected']).tolist()))
    a, b = [capture(p,s) for p,s in zip((before,after), surfaces)]
    limit = None if max_move_mm is None else max_move_mm / 1000.
    issues = []
    if topology and limit is not None and after.meta.get('patch')=='pcme.patch/1' and (
            len(mapping)!=len(left.ids) or len(mapping)!=len(right.ids)):
        # mesh_guard requires a bijection for motion. Check the affine correspondence
        # separately, leaving the real edge and face sets intact for its topology tests.
        result['patch_motion'] = _patch_motion(before, after, max_move_mm)
        if not result['patch_motion']['within_limit']:
            issues.append('motion_limit')
        limit = None
    report = guard.check_step(a, b, vertex_map=mapping, tolerance=1e-9, allow_topology=topology,
                              max_motion=limit)
    result.update(guard=report.ok and not issues, issues=(issues+list(report.issues))[:12])
    protected = np.flatnonzero(~before['selected'] | before['locked'])
    if result['ids_equal'] and len(protected):
        tool = _tool('daps-base-mesh-fitting', 'fit_scope')
        result['protection'] = tool.assess_vertices(a.vertices, b.vertices, protected)
    return result


def recheck(mode, before, after, comparison):
    """Use only the replayed selection and the two verified snapshots. Never reopen by display name."""
    check = dict(task=mode, signoff=None, writes_mesh=False, scope='verified_history',
                 state='review', basis='local_rest')
    if mode=='rig-check':
        if not all(comparison.get(k+'_equal') for k in ('ids','layout','p','uv','material')):
            raise ValueError('绑定前后基础网格、UV 或材质发生变化')
        check.update(before=inspect(before,mode),after=inspect(after,mode),coverage='whole_skeleton',geometry_preserved=True)
    elif mode in ('diagnose','material-readback'):
        if not all(comparison.get(k+'_equal') for k in ('ids','layout','p','weights','material')):
            raise ValueError('UV 交回后顶点、面布局、权重或材质索引不一致')
        check.update(before=inspect(before,mode),after=inspect(after,mode),coverage='full_corner_snapshot',
                     geometry_preserved=True,active_layer=after.meta.get('uv_active',0),pins=after.meta.get('uv_pins',[]))
    elif mode in ('mesh-check','topology-check'):
        # compare() has already run the same specialist on both complete polygon sets.
        check.update(coverage='whole_polygons', **comparison['polygons'])
        if check['after']['errors']:
            check['state'] = 'inspect_before_continuing'
    elif comparison.get('metric_check') == 'scale_unknown':
        check.update(state='scale_unknown')
    elif mode == 'character-review':
        if (comparison['mapped'] == len(before['vid']) == len(after['vid'])):
            check.update(inspect_pair(before, after, mode))
        else:
            check.update(state='mapping_required')
    elif mode in ('shape-review','hair-review'):
        # Anchor both samples to the same source planes, even when the extent changed.
        selected = before['tri'][before['selected'][before['tri']].all(axis=1)]
        if not len(selected):
            return dict(check, state='no_complete_triangle')
        z = before['p'][:,2][selected]
        levels = [float(z.min() + (z.max()-z.min())*f) for f in (.75,.5,.25)]
        check.update(coverage='selected_rest_sections', axis='local_z')
        for name,page in (('before',before), ('after',after)):
            sample = _sections(page, mode=='hair-review', levels=levels)
            check[name] = dict(state=sample['state'], triangles=sample['triangles'], sections=sample['sections'])
            if sample['state'] != 'measured':
                check['state'] = 'reselect_or_review'
    else:
        raise ValueError('未知的候选复查工序')
    if comparison.get('metric_check') == 'scale_unknown':
        check['metric_check'] = 'scale_unknown'
        if check['state'] == 'review':
            check['state'] = 'scale_unknown'
    return check


def brief(action, result):
    """Bound the CLI result. The full engine report remains in local storage."""
    out = {k:result[k] for k in ('revision', 'current_revision', 'model', 'after', 'candidate', 'status',
           'applied', 'waiting', 'valid', 'choice', 'duplicate', 'visual', 'stage', 'task') if k in result}
    out.update(host='pcme', action=action, signoff=None)
    if action == 'select' and 'selection' in result:
        s = result['selection']
        out['selection'] = {**s, 'name':s['name'][:128], 'label':s['label'][:128]}
    if 'trials' in result:
        out['trials'] = [{k:v for k,v in t.items() if k in
                          ('index','status','candidate','points','reason','failed','checks')}
                         for t in result['trials'][:4]]
        feedback = result.get('feedback') or {}
        detail = feedback.get('affected', {})
        if detail:
            out['change'] = {k:detail[k] for k in ('moved', 'touched', 'outside') if k in detail}
            if 'max_move' in detail:
                out['change']['peak'] = round(detail['max_move'], 4)
    if result.get('modifier',{}).get('sculpt'):
        layer=result['modifier']['sculpt']
        out['sculpt']={k:layer[k] for k in ('schema','level','highest','residuals','protected','keys')}
        out['sculpt']['baked']=result['modifier']['baked']
        out['sculpt']['read']='pcme sculpt'
    if result.get('stage_edit'):
        proof=result['stage_edit']
        out['stage_edit']={k:v for k,v in proof.items() if k!='actions'}
        out['stage_edit']['last']=proof['actions'][-1]
    if result.get('rig_edit'):
        proof=result['rig_edit']
        out['rig_edit']={k:v for k,v in proof.items() if k!='actions'}
        out['rig_edit']['last']=proof['actions'][-1]
    if result.get('uv_edit'):
        uv=result['uv_edit']
        out['uv_edit']={k:uv[k] for k in ('schema','steps','active','layers','maps','seams','touched')}
        out['uv_edit']['last']=uv['actions'][-1]
    if result.get('saved'):
        saved = result['saved']
        out['saved'] = {k:saved[k] for k in ('file', 'reopened', 'model', 'steps', 'sha256') if k in saved}
        daps = saved['daps']
        out['saved']['daps'] = {k:daps[k] for k in ('file','schema','sha256','child','source','source_snapshot','input_sha256')}
        out['saved']['daps'].update({k:daps[k] for k in ('task','stage') if k in daps})
        out['saved']['checks'] = len(saved['retest'])
        change = dict(daps['change'])
        change['peak'] = round(change['peak'], 4)
        out['change'] = change
    return out
