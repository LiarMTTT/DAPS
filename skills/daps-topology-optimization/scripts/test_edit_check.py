"""In-memory regression examples, optionally including a fresh background Blender's edit mesh."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import edit_check as ec

QUAD = ((0, 1, 2, 3),)
SPLIT = ((0, 1, 2), (2, 3, 0))
XYZ = ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))


def make(faces, xyz=XYZ, **kw):
    edges = sorted({tuple(sorted((a, b))) for f in faces for a, b in zip(f, f[1:]+f[:1])})
    return ec.Snapshot('Patch', xyz, faces, tuple(edges), **kw)


class Edit(unittest.TestCase):
    def test_coincident_triangles_on_one_side(self):
        a = make(QUAD)
        b = make(((0, 1, 2), (4, 5, 6)), XYZ + XYZ)
        self.assertEqual(ec.compare(a, b)['triangles']['added_faces']['first'], [0, 1])
        self.assertEqual(ec.compare(b, a)['triangles']['removed_faces']['first'], [0, 1])
        self.assertIsNone(ec.compare(b, b)['triangles']['added_faces'])

    def test_quad_split_and_export(self):
        a, b = make(QUAD), make(SPLIT)
        report = ec.compare(a, b)
        self.assertEqual(report['triangles']['added_faces']['first'], [0, 1])
        self.assertEqual(report['triangle_policy'], 'use_quads_or_document_exception')
        self.assertFalse(report['after']['errors'])
        self.assertIsNone(report['signoff'])
        self.assertEqual(ec.compare(a, b, 'export-copy')['triangle_policy'], 'separate_export_review')
        self.assertEqual(ec.compare(a, b, 'game-source')['triangle_policy'], 'review_engine_budget')
        self.assertEqual(ec.compare(b, a)['triangles']['removed_faces']['first'], [0, 1])

    def test_renumber_and_flip_diagonal(self):
        a = make(SPLIT)
        b = make(((1, 2, 3), (3, 0, 1)), XYZ[1:] + XYZ[:1])
        self.assertEqual(ec.compare(a, b)['triangles']['retained'], 2)
        delta = ec.compare(a, make(((1, 2, 3), (3, 0, 1))))['triangles']
        self.assertEqual(delta['added_faces']['count'], 2)
        self.assertEqual(delta['removed_faces']['count'], 2)

    def test_extension_keeps_existing_triangles(self):
        a = make(SPLIT)
        b = make(SPLIT + ((2, 1, 4),), XYZ + ((2, 1, 0),))
        delta = ec.compare(a, b)['triangles']
        self.assertEqual(delta['retained'], 2)
        self.assertEqual(delta['added_faces']['first'], [2])
        self.assertEqual(ec.compare(b, a)['triangles']['removed_faces']['first'], [2])

    def test_moved_or_ambiguous(self):
        a = make(SPLIT)
        b = replace(a, xyz=((0, 0, 1),) + XYZ[1:])
        self.assertIsNone(ec.compare(a, b)['triangles']['added_faces'])
        ids = (4, 9, 2, 6)
        self.assertEqual(ec.compare(replace(a, ids=ids), replace(b, ids=ids))['triangles']['retained'], 2)
        with self.assertRaises(ValueError):
            ec.compare(replace(a, ids=ids), replace(b, ids=(4, 4, 2, 6)))

    def test_defects_and_cautions(self):
        bad = make(((0, 1, 2), (2, 1, 0), (1, 2, 3)), XYZ[:2] + XYZ[1:2] + XYZ[-1:])
        r = ec.compare(make(QUAD), bad)
        self.assertTrue({'collapsed_faces', 'zero_length_edges', 'duplicate_faces', 'multi_face_edges'}
                        <= r['after']['errors'].keys())
        self.assertIn('winding_conflicts', ec.inspect(make(((0, 1, 2), (0, 3, 2))))['errors'])
        crossed = ec.inspect(make(((0, 1, 3, 2),)))
        self.assertFalse(crossed['errors'])
        self.assertIn('cancelling_area_faces', crossed['review'])
        wire = ec.inspect(replace(make(QUAD), edges=make(QUAD).edges + ((0, 2),)))
        self.assertIn('wire_edges', wire['review'])
        self.assertEqual(wire['boundary_edges']['count'], 4)
        self.assertFalse(wire['errors'])

    def test_missing_dependency_and_bad_inputs(self):
        a = make(QUAD, dependencies=('uv:Map', 'key:Basis'))
        b = make(QUAD, dependencies=('uv:Map',))
        report = ec.compare(a, b)
        self.assertEqual(report['missing_dependencies'], ['key:Basis'])
        self.assertEqual(report['status'], 'inspect_before_continuing')
        for item in (replace(b, name='Other'), replace(b, faces=()), replace(b, edges=()),
                     replace(b, faces=((0, 0, 1),)), replace(b, xyz=((float('nan'), 0, 0),)+XYZ[1:])):
            with self.assertRaises(ValueError):
                ec.compare(a, item)


def blender_test():
    import bpy
    import bmesh
    if not (bpy.app.background and '--factory-startup' in sys.argv and '--disable-autoexec' in sys.argv
            and not bpy.data.filepath):
        raise ValueError('isolated Blender fixture only')
    mesh = bpy.data.meshes.new('EditCheckMesh')
    mesh.from_pydata(XYZ, [], QUAD)
    obj = bpy.data.objects.new('EditCheckObject', mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    obj.modifiers.new('EvaluateOnly', 'TRIANGULATE')
    mesh.uv_layers.new()
    ids = mesh.attributes.new('persistent', 'INT', 'POINT')
    ids.data.foreach_set('value', [4, 9, 2, 6])
    old = ec.capture(obj, 'persistent')
    assert ec.inspect(old)['quads'] == 1 and mesh.uv_layers[0].name
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    assert len(evaluated.data.polygons) == 2
    try:
        ec.capture(evaluated)
    except ValueError:
        pass
    else:
        raise AssertionError('evaluated mesh accepted')
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    selected = [v.select for v in bm.verts]
    new = ec.capture(obj, 'persistent')
    report = ec.compare(old, new)
    assert report['triangles']['added_faces']['count'] == 2
    assert not report['after']['errors'] and not report['missing_dependencies']
    assert obj.mode == 'EDIT' and selected == [v.select for v in bm.verts]
    assert new == ec.capture(obj, 'persistent')
    print('PASS Blender modifier, authored edit mesh, original mode and selected elements preserved')


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Edit))
    if not result.wasSuccessful():
        raise RuntimeError('topology checks failed')
    if 'bpy' in sys.modules:
        blender_test()
