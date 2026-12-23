"""Editable, pre-skinning deformation on a copy. No destructive shape baking."""
import bpy
import numpy as np
from fit_math import need


def place(head, label, dimensions, spacing, center, delta, strength=1., collection=None):
    """Use an axis-aligned local grid (U fastest, millimetres). No changes to the skeleton."""
    need(head.type == 'MESH' and label not in head.modifiers, 'missing mesh or duplicate identity')
    need(len(dimensions)==3 and all(4 <= int(i) <= 64 and int(i)==i for i in dimensions)
         and np.prod(dimensions) <= 32000, 'lattice resolution')
    dims = np.asarray(dimensions, dtype=int)
    spacing, center, delta = (np.asarray(a, dtype=float) for a in (spacing, center, delta))
    need(spacing.shape == center.shape == (3,) and (spacing > 0.).all()
         and delta.shape == (int(np.prod(dims)),3)
         and all(np.isfinite(a).all() for a in (spacing,center,delta)) and 0. <= strength <= 1.,
         'invalid lattice coordinates')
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
    (collection or head.users_collection[0]).objects.link(cage)
    # A shared parent preserves object space during transform and animation.
    cage.parent = head.parent
    cage.matrix_parent_inverse = head.matrix_parent_inverse.copy()
    from mathutils import Matrix, Vector
    cage.matrix_basis = head.matrix_basis @ Matrix.Translation(Vector(center*.001)) @ Matrix.Diagonal((*list(size*.001),1.))
    cage.hide_render = True
    cage.hide_set(True)
    cage.display_type = 'WIRE'
    mod = head.modifiers.new(label, 'LATTICE')
    mod.object, mod.strength = cage, float(strength)
    head.modifiers.move(len(head.modifiers)-1, 0)
    return mod
