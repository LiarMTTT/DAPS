"""Regression exercises, run in a clean Blender background session."""
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import unittest

import bpy
import numpy as np

if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('run in a fresh, unsaved background process')
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from uv_mesh import Mesh
from uv_console import build_object, save_reopen, write, trial, open_mesh, sha
from uv_audit import audit, overlaps, near_pairs
from uv_paint import bind, png, verify_material
from uv_assemble import assemble

PLAN = dict(schema='daps.uv-selection.1', faces=[0, 1], locked=[], seams=[], part='test')
POINTS = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
FACES = [(0, 1, 2), (0, 2, 3)]
UV = [(.1, .1), (.5, .1), (.5, .5), (.1, .1), (.5, .5), (.1, .5)]


def model(points=POINTS, faces=FACES):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return build_object('test', points, faces, 'source-test')


def result(coords, seam=False, padding=1):
    ob = model()
    layer = ob.data.uv_layers.new(name='paint')
    layer.uv.foreach_set('vector', np.array(coords, dtype='f').ravel())
    if seam:
        next(e for e in ob.data.edges if set(e.vertices) == {0, 2}).use_seam = True
    ob.data.update()
    return audit(Mesh(ob), 'paint', size=256, padding=padding)


class Guard(unittest.TestCase):
    def test_token_and_locks(self):
        ob = model()
        m = Mesh(ob)
        req = dict(PLAN, token=m.token)
        self.assertEqual(m.validate(req)[0], [0, 1])
        boundary = int(np.flatnonzero(m.degree == 1)[0])
        for changes in (dict(locked=[0]), dict(faces=[True]), dict(faces=[1, 1]),
                        dict(seams=[boundary]), dict(part=' '), dict(faces=[-1])):
            with self.assertRaises(ValueError, msg=str(changes)):
                m.validate(req | changes)
        ob.data.vertices[0].co.z += .001
        with self.assertRaisesRegex(ValueError, 'stale'):
            Mesh(ob).validate(req)

    def test_uv_and_seam_revision(self):
        ob = model()
        tokens = {Mesh(ob).token}
        uv = ob.data.uv_layers.new()
        tokens.add(Mesh(ob).token)
        uv.uv[0].vector.x = .375
        tokens.add(Mesh(ob).token)
        ob.data.edges[0].use_seam = True
        tokens.add(Mesh(ob).token)
        self.assertEqual(len(tokens), 4)

    def test_local_selection(self):
        mesh = Mesh(model())
        e = int(np.flatnonzero(mesh.degree == 2)[0])
        self.assertEqual(mesh.select(0, 1, 10), [0, 1])
        self.assertEqual(mesh.select(0, 1, 10, barriers={e}), [0])
        self.assertEqual(mesh.select(0, 1, 10, locked={1}), [0])
        with self.assertRaisesRegex(ValueError, 'locked'):
            mesh.select(0, 1, 10, locked={0})

    def test_multi_and_winding(self):
        mesh = Mesh(model(POINTS+[(0, 0, 1)], FACES+[(0, 2, 4)]))
        self.assertEqual(mesh.describe()['multi_edges'], 1)
        self.assertEqual(mesh.adjacent(), [[], [], []])
        with self.assertRaisesRegex(ValueError, 'conflict'):
            mesh.validate(dict(PLAN, token=mesh.token))
        mesh = Mesh(model(POINTS, [FACES[0], (0, 3, 2)]))
        self.assertEqual(len(mesh.bad_winding), 1)
        with self.assertRaisesRegex(ValueError, 'conflict'):
            mesh.validate(dict(PLAN, token=mesh.token))

    def test_stacked_ray(self):
        pts = [(x, z, y) for z in (-.4, .5) for x, y, _ in POINTS]
        m = Mesh(model(pts, FACES+[(4, 5, 6), (4, 6, 7)]))
        hits = m.probe(dict(center=[.5, 0, .5], size=[100, 100], scale=100,
                            yaw=0, pitch=0), [.6, .6])
        self.assertEqual([h['face'] for h in hits], [0, 2])
        self.assertAlmostEqual(hits[0]['depth'], .4)

    def test_actual_cuts(self):
        a = result(UV, True)
        self.assertEqual(a['island_count'], 1)
        self.assertEqual(len(a['marked_continuous']), 1)
        self.assertFalse(any(a['blocking'].values()))
        b = result(UV[:3]+[(.6, .6), (.9, .9), (.6, .9)])
        self.assertEqual(b['island_count'], 2)
        self.assertEqual(len(b['unmarked_cuts']), 1)
        self.assertEqual(b['cut_graph']['components'], 1)
        c = result(UV[:3]+[(.1, .1), (.5, .6), (.1, .5)])
        self.assertEqual(c['island_count'], 2)
        self.assertEqual(c['blocking']['close_pairs'], 1)

    def test_blocking(self):
        self.assertEqual(result(UV[:3]*2)['blocking']['overlap'], 1)
        self.assertEqual(result(UV[:3]+[UV[0]]*3)['blocking']['zero_area'], 1)
        self.assertEqual(result(UV[:3]+UV[3:][::-1])['blocking']['reversed'], 1)
        self.assertEqual(result([(-.1, .1)]+UV[1:])['blocking']['outside'], 1)
        self.assertEqual(result(UV, padding=30)['blocking']['margin'], 1)

    def test_contacts(self):
        t = np.array([[[0., 0], [1, 0], [0, 1]], [[1, 0], [0, 1], [1, 1]],
                      [[.1, .1], [.1, .3], [.2, .1]], [[0, .9], [1, .9], [.5, .15]]])
        hits = overlaps(t, np.ones(4, bool))
        self.assertEqual({tuple(sorted(pair)) for pair in hits}, {(0, 2), (0, 3), (1, 3)})
        s = np.array([[[0., 0], [1, 0]], [[.3, .01], [.3, 1.]]])
        gap = near_pairs(s, np.array([0, 1]), 100, 2)
        self.assertAlmostEqual(gap[0]['pixels'], 1)

    def test_duplicate(self):
        mesh = Mesh(model(POINTS, FACES+[FACES[1][::-1]]))
        self.assertEqual(mesh.duplicates, [[1, 2]])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            mesh.validate(dict(PLAN, token=mesh.token))

    def test_pipeline(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/'base.blend'
            source = Mesh(save_reopen(model(), path))
            origin = sha(path)
            trials = []
            for i in (0, 1):
                out = root/str(i)
                out.mkdir()
                plan = root/f'{i}.json'
                write(plan, dict(PLAN, token=source.token, faces=[i]))
                info = trial(Namespace(source=path, object=None, out=out, size=256, plan=plan,
                                       padding=4, method='ANGLE_BASED', rotate=90))
                self.assertEqual(info['status'], 'needs_visual_review')
                write(out/'report.json', info)
                trials.append(out)
            candidate = trials[0]/'candidate.blend'
            for cmd in ('canvas', 'bind'):
                out = root/cmd
                out.mkdir()
                paint = root/'canvas'/'paint-here.png'
                args = Namespace(cmd=cmd, source=candidate, paint=paint, out=out,
                                 manifest=trials[0]/'template.json')
                if cmd == 'bind':
                    with self.assertRaisesRegex(ValueError, 'unchanged'):
                        bind(open_mesh(candidate), args)
                    args.out = root/'binding'
                    args.out.mkdir()
                    args.paint = root/'test-pattern.png'
                    pattern = np.full((256, 256, 3), 44, dtype=np.uint8)
                    pattern[::8, :, 0] = 255
                    png(args.paint, pattern)
                info = bind(open_mesh(candidate), args)
                write(args.out/'report.json', info)
            moved = root/'moved'
            shutil.copytree(args.out, moved)
            verify_material(open_mesh(moved/'paint.blend'), moved/'basecolor.png', 256, 'DAPS.Paint')
            target = root/'ctx'
            target.mkdir()
            req = Namespace(out=target, source=path, object=None, patch=[moved, trials[1]])
            info = assemble(req)
            self.assertEqual([info['mapped'], info['unassigned'], info['cross_atlas']], [2, 0, 1])
            self.assertEqual(sha(path), origin)
            req.out = root/'conflict'
            req.out.mkdir()
            req.patch = [moved, trials[0]]
            with self.assertRaisesRegex(ValueError, 'same base face'):
                assemble(req)
            self.assertFalse((req.out/'context.blend').exists())
            self.assertEqual(sha(path), origin)
            bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Guard)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError('UV regressions failed')
