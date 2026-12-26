"""Read-only diagnostics on synthetic cages and known joint bends. Run with Blender or Python + NumPy."""
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/daps-topology-optimization/scripts'))
import flow_check as flow
import joint_check as joint


def grid(x=(0.,1.,2.), split=False):
    # middle seam is shared unless two independent columns are requested
    p = [(i,y,0.) for i in x for y in range(3)]
    if split:
        p.extend(p[3:6])
    right = 9 if split else 3
    f = [(0,3,4,1),(1,4,5,2),(right,6,7,right+1),(right+1,7,8,right+2)]
    return flow.Cage(p,f,['exterior']*4)


class Quality(unittest.TestCase):
    def test_shape_and_no_signoff(self):
        q = grid()
        r = flow.compare(q,q,{})
        self.assertEqual((r['status'],r['signoff'],r['writes_mesh']),('needs_review',None,False))
        self.assertEqual(r['regions'][0]['source']['interior_vertices'],1)
        self.assertEqual(r['regions'][0]['source']['poles'],0)
        self.assertEqual(r['regions'][0]['source']['jump_p95'],1.)

    def test_region_guards(self):
        s = dict(regions=[dict(name='thigh',min=[-1,-1,-1],max=[4,3,1],guard=['jump_rate','edge_p95'])])
        r = flow.compare(grid(),grid((0.,.25,2.)),s)
        self.assertEqual(set(r['blockers']),{'thigh:guard:jump_rate','thigh:guard:edge_p95'})
        self.assertEqual(r['regions'][1]['candidate']['jumps'],2)
        self.assertEqual(flow.compare(grid(),grid((0.,.25,2.)),{})['status'],'needs_review')

    def test_original_density_and_missing_region(self):
        s = dict(regions=[dict(name='core',min=[0,0,-1],max=[2,2,1],improve=['density']),
                          dict(name='empty',min=[0,0,2],max=[2,2,3])])
        self.assertEqual(flow.compare(grid(),grid(),s)['blockers'],
                         ['core:improve:density','empty:missing_faces'])

    def test_weld_and_false_weld(self):
        s = dict(joins=[dict(name='join',chain=[3,4,5],closed=False)])
        r = flow.compare(grid(),grid(),s)
        self.assertFalse(r['blockers'])
        mid = r['joins'][0]['cross_edges'][0]
        self.assertEqual((mid['vertex'],mid['turn_deg'],mid['spacing_ratio']),(4,0.,1.))
        split = flow.compare(grid(),grid(split=True),s)
        self.assertTrue(split['blockers'])
        self.assertIn([4,10],split['joins'][0]['coincident_candidates'])

    def test_opposite_winding_required(self):
        a=grid()
        bad=flow.Cage(a.p,[*a.f[:2],a.f[2][::-1],a.f[3]],a.layers)
        self.assertTrue(bad.join(dict(name='split',chain=[3,4,5],closed=False),0.)['issues'])

    def test_bowtie(self):
        a=grid()
        bad=flow.Cage([*a.p,(2.,2.,1.),(3.,1.,1.)],[*a.f,(4,9,10)],['exterior']*5)
        join=bad.join(dict(name='split',chain=[3,4,5],closed=False),0.)
        self.assertIn(['disconnected_fan_or_boundary',4],join['issues'])

    def test_layers(self):
        a=grid()
        b=flow.Cage(a.p,a.f,['exterior']*2+['inner/X']*2)
        v=flow.compare(b,b,{})
        self.assertEqual([x['source']['pairs'] for x in v['regions']],[1,1])
        self.assertIn('all/inner/X:missing_faces',flow.compare(b,a,{})['blockers'])

    def test_invalid_region(self):
        for v in (dict(joins=[{'name':'x','chain':[1,2,1],'closed':True}]),
                  dict(regions=[dict(name='x',min=[0,0,0],max=[1,2,np.nan])]),
                  dict(regions=[dict(name='x',min=[0,0,0],max=[1,2,3],guard=['typo'])])):
            with self.assertRaises(ValueError):
                flow.parse_spec(v)

    def test_bend_increase(self):
        p=np.array([[0.,0,0],[0,1.,0]])
        rise=np.array([[1.,0,0],[-.5,3**.5/2,0]])
        rest=np.array([[1.,0,0],[1.,0,0]])
        group=(np.array([[0,1]]),np.array([[0,1]]),np.array([3]),np.array([1.]),np.zeros(1))
        m=joint.measure(group,(p,rest),(p,rise))
        self.assertAlmostEqual(m['peak']['pose_deg'],120.)
        self.assertAlmostEqual(m['largest_change']['change_deg'],120.)
        self.assertEqual(m['band_share'],[0,0,0,1,0])
        self.assertIsNone(joint.measure(group,(p,rest),(p,rest))['band_share'])

    def test_pose_input_is_only_data(self):
        with tempfile.TemporaryDirectory(dir=os.environ['DAPS_TEST_ROOT']) as d:
            path=Path(d)/'test.json'
            table=dict(regions={'test':dict(bone='a',groups=['a'],radius=.2)},poses={'base':{'a':[1,0,0,0]}})
            path.write_text(json.dumps(table),encoding='utf8')
            self.assertEqual(joint.read_spec(path),table)
            for bad in (dict(table,script='invalid'),dict(table,poses={'bad':{'a':[0,0,0,0]}})):
                path.write_text(json.dumps(bad),encoding='utf8')
                with self.assertRaises(ValueError):
                    joint.read_spec(path)


if __name__ == '__main__':
    suite=unittest.main(argv=[sys.argv[0]],exit=False,verbosity=2)
    if not suite.result.wasSuccessful():
        raise RuntimeError('flow checks failed')
