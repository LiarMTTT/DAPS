"""Bounded, reversible lattice fitting for one existing part in a background copy."""
import bpy
import numpy as np
from fit_math import need
from fit_scope import capture_blender, finish_blender, FIT_ENTRIES, TASK_TARGETS


def apply_lattice(task, active, label, dimensions, spacing, center, delta, strength, collection,
                  *, fit_target, protected_object, protected_vertices, source):
    """The only write path for the two fitting tools. Control coordinates are in mm."""
    need(task in TASK_TARGETS, 'select the head or body tool first')
    before = capture_blender(task, fit_target, active, protected_object, protected_vertices, source)
    lock_ids = before['lock_ids']
    need(isinstance(label, str) and label.strip() and '\x00' not in label
         and len((label + '.mask').encode('utf8')) <= 63, 'invalid or truncated fit label')
    need(label not in bpy.data.objects and label not in bpy.data.lattices and
         label not in active.modifiers and label+'.mask' not in active.vertex_groups,
         'fit label already belongs to another object or layer')
    need(len(dimensions)==3 and all(4 <= int(i) <= 64 and int(i)==i for i in dimensions)
         and np.prod(dimensions) <= 32000, 'lattice resolution')
    dims = np.asarray(dimensions, dtype=int)
    spacing, center, delta = (np.asarray(a, dtype=float) for a in (spacing, center, delta))
    need(spacing.shape == center.shape == (3,) and (spacing > 0.).all()
         and delta.shape == (int(np.prod(dims)),3)
         and all(np.isfinite(a).all() for a in (spacing,center,delta)) and 0. <= strength <= 1.,
         'invalid lattice coordinates')
    try:
        data = bpy.data.lattices.new(label)
        data.points_u, data.points_v, data.points_w = map(int,dims)
        data.interpolation_type_u = data.interpolation_type_v = data.interpolation_type_w = 'KEY_BSPLINE'
        need(len(data.points)==len(delta), f'lattice truncated to {len(data.points)}')
        original = np.array([v.co[:] for v in data.points], dtype=float)
        size = (dims-1)*spacing/np.ptp(original, axis=0)
        expected = np.indices(tuple(dims[::-1])).reshape(3,-1)[::-1].T
        need(np.allclose(original*size, (expected-.5*(dims-1))*spacing, atol=.001),
             'control order or scale differs from plan')
        data.points.foreach_set('co_deform', np.asarray(original + delta/size, dtype='f').ravel())
        cage = bpy.data.objects.new(label, data)
        (collection or active.users_collection[0]).objects.link(cage)
        # A shared parent preserves object space during transform and animation.
        cage.parent = active.parent
        cage.matrix_parent_inverse = active.matrix_parent_inverse.copy()
        from mathutils import Matrix, Vector
        cage.matrix_basis = active.matrix_basis @ Matrix.Translation(Vector(center*.001)) @ Matrix.Diagonal((*list(size*.001),1.))
        cage.hide_render = True
        cage.hide_set(True)
        cage.display_type = 'WIRE'
        mod = active.modifiers.new(label, 'LATTICE')
        mod.object, mod.strength = cage, float(strength)
        mask_name = label+'.mask'
        need(mask_name not in active.vertex_groups, 'reserved fit mask exists')
        group = active.vertex_groups.new(name=mask_name)
        free = sorted(set(range(len(active.data.vertices)))-set(lock_ids))
        need(free and lock_ids, 'fit needs protected and movable vertices')
        group.add(free, 1., 'REPLACE')
        mod.vertex_group = group.name
        if len(active.modifiers) > 1:
            if hasattr(active.modifiers, 'move'):
                active.modifiers.move(len(active.modifiers)-1, 0)
            else:
                previous = bpy.context.view_layer.objects.active
                try:
                    bpy.context.view_layer.objects.active = active
                    while list(active.modifiers).index(mod) > 0:
                        need('FINISHED' in bpy.ops.object.modifier_move_up(modifier=label),
                             'cannot place lattice before the original binding')
                finally:
                    bpy.context.view_layer.objects.active = previous
        scope = finish_blender(before, (label,), {'entrypoint': FIT_ENTRIES[task],
                              'tool_version': '0.3.1'}, allowed_mask=mask_name)
        return mod, scope
    except Exception:
        # Roll back an incomplete or unsafe layer before the caller can save.
        mod = active.modifiers.get(label)
        if mod:
            active.modifiers.remove(mod)
        group = active.vertex_groups.get(label+'.mask')
        if group:
            active.vertex_groups.remove(group)
        cage = bpy.data.objects.get(label)
        if cage and cage.type == 'LATTICE' and label not in before['before']:
            data = cage.data
            bpy.data.objects.remove(cage, do_unlink=True)
            if data and data.users == 0:
                bpy.data.lattices.remove(data)
        data = bpy.data.lattices.get(label)
        if data and data.users == 0:
            bpy.data.lattices.remove(data)
        raise
