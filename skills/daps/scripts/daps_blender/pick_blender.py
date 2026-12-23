"""Blender adapter for a single static mesh. Read-only unless the artist picks Select in the panel."""
from hashlib import sha256
import importlib.util
from pathlib import Path
from uuid import uuid4

import bpy
import numpy as np
from mathutils import Vector

from .dispatch import require
from .selection import Session, digest, fresh, review, stamp
from .pick_surface import Projection, analyze, camera, ortho


def _shared():
    root = Path(__file__).resolve().parents[1]
    # The packaged adapter lives below skills/daps/scripts. Resolve siblings
    # there, without consulting the current directory or a global installation.
    if root.name == 'scripts' and root.parent.name == 'daps':
        skills = root.parents[1]
    else:
        skills = root/'skills'
    candidates = (skills/'daps-general-modeling/scripts/uv_mesh.py',
                  skills/'daps-uv-texture/scripts/_shared/uv_mesh.py')
    script = next((p for p in candidates if p.is_file() and p.resolve() == p), None)
    require(script is not None, 'missing DAPS uv_mesh.py')
    spec = importlib.util.spec_from_file_location('daps_selection_uv_mesh', script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


uv = _shared()
Mesh = uv.Mesh
INSTANCE = uuid4().hex


def file_hash(path):
    with Path(path).open('rb') as stream:
        h = sha256()
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def uid(item):
    return f'{item.name_full}#{item.session_uid}'


def bits(ob, prop):
    return tuple(uv.column(group, prop, dtype=bool) for group in
                 (ob.data.vertices, ob.data.edges, ob.data.polygons))


def read_base(context, ob):
    require(context.view_layer.objects.active == ob and ob and ob.type == 'MESH'
            and ob.visible_get() and ob.data.users == 1, 'choose a visible, single-user mesh in Object Mode')
    require(not ob.is_instancer and not ob.data.animation_data and not ob.animation_data,
            'use a static working copy')
    mesh = Mesh(ob)
    require(np.linalg.det(mesh.matrix[:3,:3]) > 0, 'apply negative or singular transforms on a separate copy')
    return mesh


def binding(context, ob, m, scope, locked, *, generation, intent, instance=INSTANCE):
    """Snapshot native state. Neither names nor face numbers alone identify this working copy."""
    data = ob.data
    fn = bpy.data.filepath
    info = Path(fn).stat() if fn else None
    views = [(uid(item), uid(item.data) if item.data else '', list(map(list,item.matrix_world)))
             for item in context.visible_objects if item.type not in ('CAMERA','LIGHT','EMPTY')]
    pins = [uv.column(layer.pin, 'value', dtype=bool) if len(layer.pin) else [] for layer in data.uv_layers]
    uv_state = uv.fingerprint(list(m.uv), *m.uv.values(), data.uv_layers.active_index, *pins)
    return dict(instance=instance, document=digest([fn, info.st_mtime_ns if info else 0,
                info.st_size if info else 0]), scene=digest([uid(context.scene),context.view_layer.name,
                context.scene.frame_current,context.scene.frame_subframe]), object=uid(ob), mesh=uid(data),
                token=m.token, uv=uv_state, generation=generation, intent=intent, connected=True, busy=False,
                selection=uv.fingerprint(*bits(ob, 'select'), list(context.tool_settings.mesh_select_mode),
                    sorted(uid(x) for x in context.selected_objects)),
                visibility=uv.fingerprint(*bits(ob, 'hide'), views), protection=stamp(scope, locked))


def scene_blocker(context, ob):
    # Full-scene first hit detects other objects in front of the target. A hidden/instanced
    # target or an unresolved evaluated overlay may never justify selecting the base.
    deps = context.evaluated_depsgraph_get()
    scene = context.scene
    def other(origin, direction, distance):
        hit, _, _, _, found, matrix = scene.ray_cast(deps, Vector(origin), Vector(direction), distance=distance)
        if hit and (found != ob or matrix != ob.matrix_world):
            return found.name
        return None
    return other


def projection(m, view, blocker):
    if 'perspective_matrix' in view:
        capture = camera(view['perspective_matrix'], view['size'], m.token)
        require(capture == view, 'stale camera or object')
    else:
        capture = ortho(**view,token=m.token)
    return Projection(m, capture, blocker)


def inspect(context, ob, request, source_sha256, *, instance=INSTANCE, generation=0, intent=0):
    """Read a portable draft only after reloading and matching file bytes, token and object."""
    require(request['schema']=='daps.pick.request.1' and source_sha256==request['source_sha256']
            and ob.name==request['object'], 'wrong source or object')
    m = read_base(context, ob)
    require(m.token == request['token'], 'mesh, material, transform or UV changed')
    scope, locks = request['scope'], request['locked']
    require(not set(np.flatnonzero(bits(ob,'hide')[2])) & set(scope), 'hidden faces in scope')
    bound = binding(context,ob,m,scope,locks,generation=generation,intent=intent,instance=instance)
    blocker = scene_blocker(context,ob)
    views = [projection(m,v,blocker) for v in request['views']]
    result = analyze(m,bound,uuid4().hex,scope,locks,views,request['stroke'],request['radius'])
    fresh(bound,binding(context,ob,m,scope,locks,generation=generation,intent=intent,instance=instance))
    return result


def _set_flags(context, ob, flags, mode):
    context.tool_settings.mesh_select_mode = mode
    for group, values in zip((ob.data.vertices, ob.data.edges, ob.data.polygons), flags):
        group.foreach_set('select', values)
    ob.data.update()


class Picker:
    """In-memory, one-object review. Native selection only, no UV, seam or geometry writes."""

    def __init__(self):
        self.session = Session()
        self.generation = 0
        self.intent = 0
        self.scope = []
        self.locked = []
        self.last = None
        self.anchor = None
        self.undo = None

    def pause(self, reason='paused'):
        self.intent += 1
        self.session.cancel(reason)
        self.undo = None

    def invalidate(self, reason):
        self.pause(reason)
        self.generation += 1
        self.scope, self.locked, self.anchor = [], [], None

    def _read(self, context):
        ob = context.active_object
        m = read_base(context,ob)
        bound = binding(context,ob,m,self.scope,self.locked,generation=self.generation,intent=self.intent)
        return ob, m, bound

    @staticmethod
    def _scope_key(bound):
        return {k:v for k,v in bound.items() if k not in ('intent','selection','protection')}

    def define(self, context, scope, locked, *, expected_token=None):
        self.invalidate('new scope')
        ob, m, bound = self._read(context)
        require(expected_token is None or expected_token == m.token, 'scope token mismatch')
        from .selection import ids
        scope = ids(scope, len(m.normals),'scope')
        locked = ids(locked, len(m.normals),'locked')
        require(scope and not set(scope) & set(locked), 'scope is empty or intersects locks')
        require(not set(np.flatnonzero(bits(ob,'hide')[2])) & set(scope), 'hidden faces in scope')
        self.scope, self.locked = scope, locked
        self.anchor = self._scope_key(bound)
        self.last = None

    def _current(self, context):
        try:
            ob, m, bound = self._read(context)
            require(self.scope and self._scope_key(bound)==self.anchor, 'scope changed; capture again')
            return ob,m,bound
        except (ValueError, ReferenceError, RuntimeError, OSError):
            self.invalidate('native state changed')
            raise

    def begin(self, context, view):
        self.pause('new stroke')
        ob,m,bound = self._current(context)
        self.front = projection(m,view,scene_blocker(context,ob)).view
        self.last = None
        return self.session.begin(bound)

    def evaluate(self, context, key, stroke, radius, second=None):
        ob,m,bound = self._current(context)
        self.session.check(key,bound)
        if self.session.report:
            old = self.session.report
            require(old['stroke']==stroke and old['radius']==radius, 'start a new stroke for changed inputs')
        # Never leave a previous two-view result actionable if a later evaluation raises.
        self.session.report = None
        views = [self.front]+([second] if second is not None else [])
        lenses = [projection(m,v,scene_blocker(context,ob)) for v in views]
        result = analyze(m,bound,key,self.scope,self.locked,lenses,stroke,radius)
        self.session.show(key,bound,result)
        self.last = result
        return result

    def select(self, context, key, current_view):
        ob,m,bound = self._current(context)
        self.session.check(key,bound)
        require(len(context.selected_objects)==1 and ob.select_get(), 'select only the target mesh')
        old = self.session.report
        require(old and old['state']=='needs_visual_review' and old['views'][-1]==current_view,
                'recheck the second view before selecting')
        review(old,bound)
        # Recast against freshly read geometry, context and occluders, not UI line graphics.
        checked = self.evaluate(context,key,old['stroke'],old['radius'],second=current_view)
        require(checked['chain']==old['chain'], 'visibility or path changed')
        edges = self.session.take(key,bound,current_view['capture_id'])
        previous = bits(ob,'select')
        previous_mode = tuple(context.tool_settings.mesh_select_mode)
        flags = tuple(np.zeros_like(group) for group in previous)
        flags[0][m.edges[edges].ravel()] = True
        flags[1][edges] = True
        hidden = bits(ob,'hide')
        require(not any((x & y).any() for x,y in zip(hidden,flags)), 'hidden elements in selection')
        try:
            _set_flags(context,ob,flags,(False,True,False))
            require(all(np.array_equal(x,y) for x,y in zip(bits(ob,'select'),flags)), 'selection mismatch')
            after = binding(context,ob,m,self.scope,self.locked,generation=self.generation,intent=self.intent)
            self.undo = (after, previous, previous_mode)
        except Exception:
            _set_flags(context,ob,previous,previous_mode)
            raise
        return edges

    def restore(self, context):
        ob,_,bound = self._current(context)
        require(self.undo is not None, 'nothing to restore')
        expected, flags, mode = self.undo
        self.pause('restore consumed')
        fresh(expected,bound)
        _set_flags(context,ob,flags,mode)
        require(all(np.array_equal(x,y) for x,y in zip(bits(ob,'select'),flags)), 'selection not restored')
        return 'restored'
