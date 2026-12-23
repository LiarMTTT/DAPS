"""Numeric fixtures for read-only flow checks. No scene or output files."""
from copy import deepcopy
from math import cos, sin, radians
from types import SimpleNamespace
import unittest

from hair_review import compare, cut_differences, fingerprint, measure, region_ids, row_choices, summary, validate
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'daps-general-modeling/scripts'))
from shape_review import coverage
sys.path.pop(0)
from strand_profile import bottleneck, profile, section, walk


class Strand(unittest.TestCase):
    def setUp(self):
        self.xyz = [(-2,0,2),(0,0,2),(2,0,2), (-1,0,1),(0,0,1),(1,0,1),
                    (-2,0,0),(0,0,0),(2,0,0)]
        self.quads = [(0,1,4,3),(1,2,5,4),(3,4,7,6),(4,5,8,7)]
        self.rows = [(0,1,2),(3,4,5),(6,7,8)]
        self.tris = [(i,t) for i,(a,b,c,d) in enumerate(self.quads) for t in ((a,b,c),(a,c,d))]
        self.item = dict(part="main", side="left", object="a", topology_sha256="b"*64,
                         band=dict(seed=[0,1,2], face=0, rows=3), heights_mm=[1.9,1.1,.1])
        self.plan = dict(schema="daps.hair.review.1", frame=1, targets=[self.item])

    def run_item(self, item=None):
        return measure(item or self.item, SimpleNamespace(modifiers=[]), "b"*64,
                       self.xyz, self.quads, self.xyz, self.quads, self.tris)

    def test_walk_is_directed_and_requires_real_neighbors(self):
        self.assertEqual(walk(self.quads, [0,1,2], 0, 3), self.rows)
        self.assertEqual(walk(self.quads, [8,7,6], 3, 3), [r[::-1] for r in self.rows[::-1]])
        for seq, face in (([0,2,1], 0), ([0,1], 2), ([0,1,1], 0), ([-1,1], 0)):
            with self.assertRaises(ValueError):
                walk(self.quads, seq, face, 3)
        with self.assertRaises(ValueError):
            walk(self.quads + [(4,3,10,9)], [0,1,2], 0, 3)

    def test_find_local_seed_in_both_orders(self):
        candidates = row_choices(self.quads,self.xyz,1)
        self.assertEqual(len(candidates),4)
        root = next(c for c in candidates if c["edge"]==[1,2])
        self.assertEqual((root["seed"],root["face"],root["reverse_face"]),([0,1,2],0,1))
        self.assertTrue(root["three_rows"])
        self.assertEqual(root["first_step_z_mm"],-1)
        self.assertEqual(walk(self.quads,root["seed"][::-1],root["reverse_face"],3),
                         [r[::-1] for r in self.rows])
        self.assertFalse(any(c["closed"] for c in candidates))
        tri = self.quads+[(2,9,5)]
        self.assertIn("non_quad",row_choices(tri,self.xyz,1)[0]["ends"])
        with self.assertRaises(ValueError):
            row_choices(tri,self.xyz,4)

    def test_rising_root_is_valid(self):
        points = [(x,y,3 if i in (3,4,5) else z) for i,(x,y,z) in enumerate(self.xyz)]
        c = next(c for c in row_choices(self.quads,points,0) if c["seed"]==[0,1,2])
        self.assertGreater(c["first_step_z_mm"],0)
        self.assertTrue(c["three_rows"])
        self.assertEqual(walk(self.quads,c["seed"],c["face"],3), self.rows)

    def test_locate_a_ring_still_needs_an_axis(self):
        q = [(x,y,z) for z in [3,2,0] for x,y in [(2,0),(0,1),(-2,0),(0,-1)]]
        f = [(a+i,a+(i+1)%4,a+4+(i+1)%4,a+i+4) for a in [0,4] for i in range(4)]
        c = next(c for c in row_choices(f,q,0) if c["closed"] and c["three_rows"])
        self.assertNotIn("opposite",c)
        ids = walk(f,c["seed"],c["face"],3,True)
        self.assertEqual(walk(f,c["seed"][::-1],c["reverse_face"],3,True),[r[::-1] for r in ids])
        self.assertEqual(set(ids[0]),{0,1,2,3})

    def test_retain_valid_levels_when_ends_are_split(self):
        item = dict(self.item,heights_mm=[1.9,1.1,1.0])
        a = self.run_item(item)
        b = deepcopy(a)
        b["sections"][1]["span_x_mm"] += 2
        self.assertEqual(cut_differences(a,b),dict(measured=[1.9,1.1],changed=[1.1],unknown=[1.]))
        b["sections"][2]["z_mm"] = .9
        with self.assertRaises(ValueError):
            cut_differences(a,b)

    def test_middle_is_straight_while_both_edges_fold(self):
        result = profile(self.xyz, self.rows)
        self.assertEqual(result["narrow"], {"indices":[0,1,2], "fraction":.5})
        self.assertEqual(result["rows"][1]["rail_turn_deg"], [90,90])
        self.assertEqual(result["rows"][1]["turn_deg"], 0)
        self.assertEqual(result["rows"][1]["twist_deg"], 0)
        self.assertEqual(result["rows"][0]["turn_deg"], None)

    def test_rigid_motion_and_spacing_do_not_create_twist(self):
        q = [(x+1,3-z,y-20) for x,y,z in self.xyz]
        self.assertEqual(profile(q, self.rows), profile(self.xyz, self.rows))
        q = [(x,y,z) for y,z in [(0,8),(0,3),(2,1),(9,1)] for x in [-1,1]]
        info = profile(q, [(0,1),(2,3),(4,5),(6,7)])
        self.assertEqual([r["twist_deg"] for r in info["rows"]], [None,0,0,0])
        self.assertEqual(info["rows"][1]["turn_deg"],45)
        self.assertIsNone(info["narrow"])

    def test_turn_with_opposite_rail_rotations(self):
        q = [(i*cos(radians(a)),i*sin(radians(a)),z)
             for a,z in [(10,0),(35,1),(-5,2)] for i in [-1,0,1]]
        r = profile(q,self.rows)["rows"]
        self.assertEqual([v["twist_deg"] for v in r],[None,25,-40])
        self.assertEqual([v["chord_mm"] for v in r],[2,2,2])

    def test_view_foreshortening_does_not_imply_true_pinch(self):
        q = [(i*cos(radians(a)),i*sin(radians(a)),z)
             for a,z in [(90,0),(30,1),(90,2)] for i in [-1,0,1]]
        self.assertIsNone(profile(q,self.rows)["narrow"])
        widths = [section(q,[t for _,t in self.tris],z)["span_y_mm"] for z in [1.9,1,.1]]
        self.assertEqual(widths,[1.9,None,1.9])
        self.assertIsNone(bottleneck(widths))
        a = [section(q,[t for _,t in self.tris],z)["span_y_mm"] for z in [1.9,.99,.1]]
        self.assertGreater(bottleneck(a)["fraction"],.4)

    def test_folding_tangent_and_bad_seed_fail_closed(self):
        with self.assertRaises(ValueError):
            profile(self.xyz[:6]+self.xyz[:3], self.rows)
        with self.assertRaises(ValueError):
            profile([(0,0,0)]*9, self.rows)
        with self.assertRaises(ValueError):
            profile(self.xyz, self.rows, closed=True)

    def test_closed_ring_with_marked_axis(self):
        q = [(x,y,z) for z in [3,2,0] for x,y in [(2,0),(0,1),(-2,0),(0,-1)]]
        faces = [(a+i,a+(i+1)%4,a+4+(i+1)%4,a+i+4) for a in [0,4] for i in range(4)]
        ids = walk(faces,[0,1,2,3],0,3,True)
        r = profile(q,ids,closed=True,opposite=2)
        self.assertEqual(r["rows"][1]["chord_mm"],4)
        self.assertEqual(r["rows"][1]["rise_mm"],2)
        self.assertTrue(section(q,[t for a,b,c,d in faces for t in [(a,b,c),(a,c,d)]],1)["closed"])

    def test_sections_use_connectivity_not_nearest_point(self):
        tri = [t for i,t in self.tris]
        self.assertEqual(section(self.xyz,tri,1.5)["span_x_mm"],3)
        self.assertEqual(section(self.xyz,tri,1)["state"],"coplanar_edge")
        self.assertEqual(section(self.xyz,tri,99)["state"],"missing")
        twice = section(self.xyz*2,tri+[tuple(i+9 for i in t) for t in tri],.5)
        self.assertEqual(twice["pieces"],2)
        self.assertIsNone(twice["span_y_mm"])
        self.assertEqual(section(self.xyz,tri*2,.5)["state"],"duplicate_cut")
        with self.assertRaises(ValueError):
            section(self.xyz,[(-1,0,1)],.5)
        self.assertIsNone(bottleneck([10,4,None,3,9]))
        self.assertIsNone(bottleneck([8,7,6,5]))
        self.assertEqual(bottleneck([8,4,7,None,10,2,9])["indices"],[4,5,6])

    def test_mask_does_not_join_at_one_vertex(self):
        faces = self.quads + [(0,9,10)]
        self.assertEqual(region_ids(faces,0,{0,1,4}),{0,1})
        with self.assertRaises(ValueError):
            region_ids(faces,0,{2,3})
        with self.assertRaises(ValueError):
            region_ids(faces+[(1,4,11)],0,{0,1,5})

    def test_topology_token_and_input_failures(self):
        validate(self.plan)
        with self.assertRaises(ValueError):
            self.run_item(dict(self.item,topology_sha256="c"*64))
        for patch in [dict(side="L"),dict(heights_mm=[3,3,2]),dict(heights_mm=[3,float("nan"),1]),
                      dict(band={"seed":[1,1],"face":1,"rows":4}),dict(topology_sha256=None),
                      dict(region={"face":1,"attribute":"mask"}),dict(otro="bad")]:
            with self.assertRaises(ValueError):
                validate(dict(self.plan, targets=[dict(self.item,**patch)]))
        with self.assertRaises(ValueError):
            validate(dict(self.plan,targets=[self.item]*2))

    def test_projection_owner_and_slit_coverage(self):
        self.assertEqual(coverage(["short","long","curl"],
            [{"part":"short"},{"part":["short","short"]},{"part":["short","long"]},{}]),
            dict(samples_by_owner={"short":3,"long":1,"curl":0},unmeasured=["curl"]))

    def test_two_labels_do_not_cover_one_strip_twice(self):
        l = self.run_item()
        other = dict(self.item, side="right", band=dict(seed=[2,1,0],face=1,rows=3))
        r = self.run_item(other)
        a = summary(dict(self.plan,targets=[self.item,other]),[l,r])
        self.assertEqual(a["status"],"partial")
        self.assertIn("same selection on both sides",l["unknown"])
        self.assertFalse(a["writes_mesh"])
        self.assertIsNone(a["signoff"])

    def test_missing_side_or_excessive_walk_stays_unknown(self):
        src = deepcopy((self.item,self.xyz,self.quads))
        l = self.run_item()
        a = summary(self.plan,[l])
        self.assertEqual(a["unmeasured_sides"],[dict(part="main",side="right")])
        self.assertIsNone(a["visual"])
        self.assertEqual(src,(self.item,self.xyz,self.quads))
        q=self.run_item(dict(self.item,band=dict(self.item["band"],rows=4)))
        self.assertTrue(q["unknown"])
        self.assertNotIn("band",q)

    def test_unchanged_target_cannot_be_credited_to_neighbor(self):
        r = dict(self.item, side="right",object="b")
        p = dict(self.plan,targets=[self.item,r])
        a = dict(summary(p,[self.run_item(),self.run_item(r)]),scale_mm=1000)
        self.assertEqual(a["status"],"inspect_views")
        b = deepcopy(a)
        b["targets"][1]["control_sha256"]=fingerprint(["different area"])
        c = compare(a,b)
        self.assertFalse(c["targets"][0]["control_changed"])
        self.assertTrue(c["targets"][1]["control_changed"])
        self.assertFalse(c["targets"][1]["band_changed"])
        self.assertIsNone(c["signoff"])
        b["targets"][1]["selection_sha256"]=fingerprint([42])
        self.assertTrue(compare(a,b)["targets"][1]["reselect"])
        with self.assertRaises(ValueError):
            compare(a,dict(b,frame=2))


if __name__ == "__main__":
    unittest.main()
