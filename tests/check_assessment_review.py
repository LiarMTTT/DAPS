"""Synthetic assessment decisions and paired read-only review tests. No mesh files."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/daps-mesh-assessment/scripts'))
import review
from decision import decide


def check(area, result='ok', test='bend', extent='zone'):
    return dict(object='Body',area=area,result=result,test=test,extent=extent,note='observed in test')


class Decision(unittest.TestCase):
    def setUp(self):
        self.metrics=dict(input_sha256='a',scene_meshes=['Body'],objects=[dict(
            object='Body',regions=[],evaluated=dict(triangles=8),defects={},warnings=[])])
        self.brief=dict(input_sha256='a',purpose='animation',target='close',scope='asset',
            motions=['bend'],checks=[check('all',test='rest',extent='object'),check('right')])
    def run_case(self,expected):
        d=decide(self.metrics,self.brief)
        self.assertIsNone(d['signoff'])
        self.assertEqual(d['action'],expected)
        return d['components'][0]

    def test_zone_cannot_clear_whole_motion(self):
        self.assertEqual(self.run_case('inspect')['missing'],['bend'])
        self.brief['checks'].append(check('all',extent='object'))
        self.run_case('keep')

    def test_bilateral(self):
        self.brief['motion_areas']={'bend':{'Body':['left','right']}}
        self.assertEqual(self.run_case('inspect')['missing'],['bend / left'])
        self.brief['checks'].append(check('left'))
        self.run_case('keep')

    def test_explicit_full_keeps_scope(self):
        self.brief['checks']=[check('all',extent='object',test='rest'),check('right',result='flow')]
        self.brief.update(topology_scope='full',motion_areas={'bend':{'Body':['right']}})
        self.run_case('retopo')
        self.brief['topology_scope']='local'
        self.run_case('local')

    def test_object_flow_missing_or_conflict(self):
        self.brief['checks']=[check('all','flow','rest','object')]
        self.run_case('inspect')
        self.brief['checks'].append(check('all',extent='object'))
        self.brief['topology_scope']='local'
        self.run_case('inspect')
        self.brief['topology_scope']='full'
        self.brief['checks'].append(check('left','shape','form'))
        self.run_case('inspect')

    def test_reject_bad_motion_region(self):
        self.brief['motion_areas']={'bend':{'Other':['left']}}
        with self.assertRaises(ValueError):
            decide(self.metrics,self.brief)


class Paired(unittest.TestCase):
    def setUp(self):
        info=dict(object='Body',frame=1,units='METRIC',scale_length=1.)
        rows=[dict(name='leg',layer='exterior',stats=dict(angle_faces=4))]
        boxes=[dict(name='leg',guard=['angle_rate'])]
        scan=dict(boxes=boxes,info=info,saved_shape=False,angle_deviation=45.,area_ratio=2.,regions=rows)
        row=dict(object='Body',dependencies=dict(weighted_groups=['leg'],uv=['atlas','trim']),
            modifiers=['ARMATURE'],protection=['uv_layers'],shape_keys=[dict(name='A',empty=False,
            parent='Basis',vertex_group=None,quality=None)],base=dict(faces=4),flow=scan,defects={},warnings=[])
        self.old=(row,dict(action='inspect',components=[dict(missing=['bend'])]),dict(topology_scope='full'))
        self.new=deepcopy(self.old)
        self.flow=dict(schema='daps.topology.flow.1',writes_mesh=False,signoff=None,
            high=dict(info,sha256='a'),base=dict(info,sha256='b'),spec=dict(regions=boxes),
            saved_shape=False,regions=[dict(name='leg',layer='exterior',source=dict(angle_faces=4),
            candidate=dict(angle_faces=4),same_skew_corner_sets=2,increased=[])],joins=[],
            blockers=[],status='needs_review',limits=dict(angle_deviation=45.,area_ratio=2.))
    def run_case(self):
        with patch.object(review,'assessment',side_effect=[self.old,self.new]):
            return review.review('a','b',self.flow,None,'full')

    def test_no_signoff_or_implicit_joint_pass(self):
        result=self.run_case()
        self.assertEqual(result['status'],'needs_review')
        self.assertIn('no_joint_comparison',result['unverified'])
        self.assertIn('declare_retained_interfaces_or_document_why_none',result['unverified'])
        self.assertIsNone(result['signoff'])
        self.assertFalse(result['writes_mesh'])

    def test_single_uv_and_key_loss(self):
        self.new[0]['dependencies']['uv'].pop()
        self.new[0]['shape_keys'][0]['empty']=True
        self.new[0]['defects']['winding_conflicts']=1
        result=self.run_case()
        self.assertEqual(result['status'],'blocked')
        self.assertEqual(len(result['blockers']),3)

    def test_stat_or_pose_drift(self):
        self.new[0]['flow']['regions'][0]['stats']['angle_faces']=0
        with self.assertRaises(ValueError):
            self.run_case()
        self.new=deepcopy(self.old)
        self.new[0]['flow']['saved_shape']=True
        with self.assertRaises(ValueError):
            self.run_case()

    def test_propagate_declared_problem(self):
        self.flow.update(blockers=['leg:guard:angle_rate'],status='blocked')
        self.assertIn('leg:guard:angle_rate',self.run_case()['blockers'])

    def test_stale_joint_archive(self):
        stub=dict(schema='daps.topology.joints.1',writes_mesh=False,signoff=None,
            max_bone_matrix_difference=0.,source=dict(sha256='b'),candidate=dict(sha256='a'))
        with self.assertRaises(ValueError):
            review.motion(stub,self.flow)


if __name__=='__main__':
    unittest.main(verbosity=2)
