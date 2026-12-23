"""Small analytic fixtures only. There is no mesh creation or file I/O in these tests."""
import copy
import unittest
from hair_flow import describe, path_metrics


class HairStudy(unittest.TestCase):
    def setUp(self):
        self.v = [(0,0,0),(1,0,0),(2,0,0),(0,0,1),(1,0,1),(2,0,1)]
        self.f = [(0,1,4,3),(1,2,5,4)]
        self.uv = [[(0,0),(.5,0),(.5,1),(0,1)],[(.5,0),(1,0),(1,1),(.5,1)]]
        self.slots = ['a','a']

    def report(self):
        return describe(self.v, self.f, self.uv, self.slots)

    def test_edge_uv_and_world_are_independent(self):
        src = copy.deepcopy((self.v,self.f,self.uv))
        a = self.report()
        self.assertEqual(src, (self.v,self.f,self.uv))
        self.assertIsNone(a['signoff'])
        self.assertFalse(a['writes_mesh'])
        self.assertEqual(a['regions'][0]['uv_charts'], [2])
        self.uv[1][0] = (.500001,0)
        self.assertEqual(self.report()['regions'][0]['uv_charts'], [2])
        self.uv[1][0] = (.2,0)
        b = self.report()['regions'][0]
        self.assertEqual(b['uv_charts'], [1,1])
        self.assertEqual(b['edge_sets'], [2])
        self.assertEqual(set(b['section_count']), {1})
        self.assertIsNone(b['equal_ring_run'])

    def test_touching_at_one_vertex_is_not_an_edge(self):
        self.f = [(0,1,3),(1,2,5)]
        self.uv = [c[:3] for c in self.uv]
        a = self.report()
        self.assertEqual(a['unused_vertices'], 1)
        self.assertEqual(len(a['regions']), 1)
        self.assertEqual(a['regions'][0]['edge_sets'], [1,1])
        self.assertEqual(set(a['regions'][0]['section_count']), {2})

    def test_identical_draw_pass_requires_matching_uv_corners_and_multiplicity(self):
        self.v += self.v[:]
        self.f += [(9,10,7,6),(10,11,8,7)]
        self.uv += [c[::-1] for c in self.uv]
        self.slots += ['b','b']
        a = self.report()
        self.assertEqual(len(a['regions']), 2)
        self.assertEqual(a['matching_slots'], [dict(slots=['a','b'],faces=2,complete=True)])
        self.uv[-1][0] = (1,0)
        self.assertEqual(self.report()['matching_slots'][0]['faces'], 1)
        self.assertFalse(self.report()['matching_slots'][0]['complete'])

    def test_cycle_requires_opposite_quad_walk(self):
        self.v = [(0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,0,1),(0,1,1)]
        self.f.append((2,0,3,5))
        self.uv.append(self.uv[0])
        self.slots.append('a')
        a = self.report()['regions'][0]
        self.assertEqual(a['equal_ring_run']['sides'], 3)
        self.assertEqual(a['equal_ring_run']['rows'], 2)
        self.assertEqual(a['equal_ring_run']['spacing'], [1])
        self.assertAlmostEqual(a['equal_ring_run']['perimeter'][0], 2+2**.5, 6)
        self.f.append((0,1,2))
        self.uv.append(self.uv[0][:3])
        self.slots.append('a')
        self.assertIsNone(self.report()['regions'][0]['equal_ring_run'])

    def test_measured_spacing_and_undefined_returns(self):
        metrics = path_metrics([(0,0,0),(0,0,3),(0,4,3),(0,0,3),(0,0,3)])
        self.assertEqual(metrics['spacing'], [3,4,4,0])
        self.assertEqual(metrics['turn_deg'], [90,180,None])

    def test_saddle_ambiguous_and_multi_edge_unresolved(self):
        self.f = [(0,3,1,4)]
        self.slots = ['a']
        self.uv = self.uv[:1]
        self.assertEqual(set(self.report()['regions'][0]['section_count']), {None})
        self.f *= 3
        self.slots *= 3
        self.uv *= 3
        result = self.report()['regions'][0]
        self.assertEqual(result['multi_edges'],4)
        self.assertIsNone(result['section_count'])

    def test_bad_data(self):
        self.uv[0][0] = (0,float('nan'))
        with self.assertRaises(ValueError):
            self.report()
        self.uv[0][0] = (0,0)
        self.f[0] = (0,3,4,9)
        with self.assertRaises(ValueError):
            self.report()
        self.f[0] = (0,3,4,4)
        with self.assertRaises(ValueError):
            self.report()


if __name__ == '__main__':
    unittest.main()
