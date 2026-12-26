"""Run with isolated Python for policy tests and fresh background Blender for geometry too."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'skills'
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / skill / 'scripts') for skill in ('daps', 'daps-topology-optimization')]
import bus
import rebuild_check as check


class Scope(unittest.TestCase):
    def test_cage_review_precedes_key_transfer(self):
        full = bus.plan('topology-plan', topology_scope='full-body')
        partner = full['assessment']
        self.assertEqual(partner['review_order'], ['source_baseline', 'cage_and_trial_bends',
                         'cage_approval', 'shape_key_transfer', 'dependency_and_motion_recheck'])
        self.assertEqual((partner['access'], full['signoff'], full['live_requests']), ('read_only', None, 0))
        routed = bus.library.query(bus.OWNERS, '给角色做全身重拓扑')
        self.assertEqual(routed['assessment']['review_order'], partner['review_order'])
        local = bus.plan('topology-plan', topology_scope='local')
        self.assertNotIn('review_order', local['assessment'])
        self.assertNotIn('review_order', bus.plan('assess', stage='P08'))
        self.assertEqual(local['assessment']['review_scope'], 'local')
        self.assertEqual(bus.plan('assess', stage='P08')['access'], 'read_only')

    def test_intents(self):
        for scope, requests in {
            'full-body': ['给这个角色做拓扑', '全身减面重建', '全身重铺，用同一套骨架',
                          '给这版素体做拓扑，参考我给的那套布线，原样子和表情得保留',
                          'Retopologize this character', 'Retopologize the whole character and keep all shape keys'],
            'local': ['只做手肘局部重拓扑', '给角色做拓扑，只做肘部', '全身不用动，仅做手肘局部重拓扑',
                      'Retopologize only the elbow'],
            'whole-target': ['在高模上重铺底模，并且保留细节', '给茶壶做拓扑']
        }.items():
            for request in requests:
                with self.subTest(request=request):
                    result = bus.library.query(bus.OWNERS, request)['primary']
                    self.assertEqual((result['task'], result['topology_scope']), ('topology-plan', scope))
                    if scope != 'whole-target':
                        self.assertIn('--topology-scope ' + scope, result['plan'])
                    plan = bus.plan(result['task'], topology_scope=None if scope == 'whole-target' else scope)
                    self.assertEqual(plan['topology_scope'], scope)
                    self.assertEqual(plan['execution'], 'plan_only')
                    self.assertIsNone(plan['signoff'])
                    self.assertTrue(any(p.endswith('/rebuild.md') for p in plan['method']['files']))

    def test_check_and_trial(self):
        for question in ('对照原件与候选复查网格体', '只读复查重拓扑前后的网格',
                         'Review the source and candidate meshes', 'Compare mesh quality before and after retopology'):
            result = bus.library.query(bus.OWNERS, question)
            self.assertEqual((result['primary']['task'], result['primary']['stage']), ('assess', 'P08'))
            self.assertFalse(any(a['task'] in ('topology-plan','topology-trial') for a in result['alternatives']))
        self.assertEqual(bus.library.query(bus.OWNERS,
            'Compare shape keys between the source and candidate meshes')['primary']['task'], 'key-compare')
        for request in ('只检查全身拓扑', '使用拓扑优化 只检查', 'Check the topology for triangles'):
            result = bus.library.query(bus.OWNERS, request)
            self.assertEqual(result['primary']['task'], 'topology-check')
            self.assertEqual(result['primary']['access'], 'read_only')
            self.assertEqual(bus.plan('topology-check')['access'], 'read_only')
            self.assertFalse({'topology-plan','topology-trial'} & set(result.get('related_tasks', [])))
            self.assertFalse(any(item['task'] in ('topology-plan', 'topology-trial')
                                 for item in result['alternatives']))
        self.assertEqual(bus.library.query(bus.OWNERS, '只做局部重拓扑试片')['primary']['task'], 'topology-trial')
        self.assertEqual(bus.library.query(bus.OWNERS, '对比重拓扑前后两版的形态键')['primary']['task'], 'key-compare')
        with self.assertRaises(ValueError):
            bus.plan('topology-trial', topology_scope='full-body')

    @unittest.skipIf('bpy' in sys.modules, 'CLI uses standalone Python')
    def test_cli_scope(self):
        for opts, expected in ((['topology-plan', '--topology-scope', 'full-body'], 0),
                               (['topology-plan', '--topology-scope', 'local', '--topology-scope', 'full-body'], 2),
                               (['topology-check', '--topology-scope', 'local'], 2)):
            proc = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', bus.__file__, 'plan', *opts],
                                  capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, expected, proc.stderr)
            if expected == 0:
                self.assertEqual(json.loads(proc.stdout)['topology_scope'], 'full-body')


class Budget(unittest.TestCase):
    def test_mixed_faces(self):
        before = {'total': dict(faces=4, triangle_equivalent=4)}
        merged = {'total': dict(faces=2, triangle_equivalent=4)}
        self.assertEqual(check.budget(before, merged)[1], ['total:no_triangle_reduction'])
        self.assertIn('total:no_face_reduction', check.budget(merged, before)[1])

    def test_layers_and_limits(self):
        def layers(exterior, inner):
            return {key: dict(faces=n, triangle_equivalent=n*2)
                    for key, n in [('total', exterior+inner), ('exterior', exterior), ('inner/X', inner)]}
        high = layers(12, 4)
        self.assertEqual(check.budget(high, layers(10, 4), 28)[1], [])
        self.assertEqual(check.budget(high, layers(10, 4), 27)[1], ['total:over_budget'])
        problems = check.budget(high, layers(13, 0))[1]
        self.assertIn('exterior:no_face_reduction', problems)
        self.assertIn('inner/X:missing_surface', problems)


@unittest.skipUnless('bpy' in sys.modules, 'run in fresh background Blender for mesh checks')
class Geometry(unittest.TestCase):
    def test_pair(self):
        import bpy
        self.assertTrue(bpy.app.background and '--factory-startup' in sys.argv
                        and '--disable-autoexec' in sys.argv and not bpy.data.filepath)
        root = Path(os.environ['DAPS_TEST_ROOT']).absolute()
        self.assertEqual(root, root.resolve(strict=True))

        def strip(name, spans):
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata([(x, y, 0) for x in spans for y in (0, 1)], [],
                             [(i, i+2, i+3, i+1) for i in range(0, 2*len(spans)-2, 2)])
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            return obj

        high = strip('High', [0, 1, 2, 3])
        high.vertex_groups.new(name='First').add([0, 1, 2, 3], 1, 'REPLACE')
        mod = high.modifiers.new('Detail', 'SUBSURF')
        mod.subdivision_type = 'SIMPLE'
        mod.levels = 1
        base = strip('Base', [0, 3])
        base.shape_key_add(name='Basis')
        key = base.shape_key_add(name='Raised')
        key.data[0].co.z = 1
        key.value = 1
        strip('Partial', [0, 1, 3])
        strip('Shifted', [0, 3]).location.z = 0.125
        strip('Mirrored', [0, 3]).modifiers.new('Mirror', 'MIRROR')
        ridge = strip('Ridge', [0, 1, 2, 3])
        for index in (2, 3):
            ridge.data.vertices[index].co.z = 0.25
        with tempfile.TemporaryDirectory(dir=root) as folder:
            path = Path(folder) / 'pair.blend'
            bpy.context.preferences.filepaths.file_preview_type = 'NONE'
            bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, relative_remap=False)
            original = check.digest(path)

            def measure(name, **kwargs):
                params = dict(object='High', base_object=name, high=path, base=path, inner_material=[],
                              rebuild_group=['First'], preview=0, evaluated_high=False, samples=500,
                              max_triangles=None, max_distance=None)
                params.update(kwargs)
                return check.compare(argparse.Namespace(**params))

            report = measure('Base', evaluated_high=True, preview=1)
            self.assertEqual(report['budget']['total']['high']['faces'], 3)
            self.assertEqual(report['high']['evaluated_counts']['total']['faces'], 12)
            self.assertEqual(report['preview_counts']['total']['faces'], 4)
            self.assertEqual(report['status'], 'needs_review')
            self.assertIsNone(report['signoff'])
            self.assertFalse(report['writes_mesh'])
            self.assertIn('coverage', report['unverified'])
            self.assertLess(report['distances']['base']['total']['from_high']['maximum']['distance'], 1e-5)
            self.assertIn('group/First:all_source_faces_retained', measure('Partial')['blockers'])
            # All base corners lie on the high. The reverse check must still find the lost ridge.
            loss = measure('Base', object='Ridge', rebuild_group=[], max_distance=0.2)
            self.assertIn('base:total:from_high:distance_exceeded', loss['blockers'])
            self.assertAlmostEqual(loss['distances']['base']['total']['from_high']['maximum']['distance'], 0.25)
            preview = measure('Base', preview=1, max_distance=0.01)
            self.assertIn('preview:total:from_high:distance_exceeded', preview['blockers'])
            self.assertNotIn('base:total:from_high:distance_exceeded', preview['blockers'])
            shifted = measure('Shifted', max_distance=0.1)
            self.assertEqual(shifted['status'], 'blocked')
            for direction in ('from_high', 'to_high'):
                self.assertAlmostEqual(shifted['distances']['base']['total'][direction]['maximum']['distance'], 0.125)
                self.assertIn('base:total:' + direction + ':distance_exceeded', shifted['blockers'])
            with self.assertRaisesRegex(ValueError, 'mirror expansion'):
                measure('Mirrored')
            self.assertEqual(check.digest(path), original)


if __name__ == '__main__':
    if not unittest.main(argv=[__file__], verbosity=2, exit=False).result.wasSuccessful():
        raise RuntimeError('retopology regression failed')
