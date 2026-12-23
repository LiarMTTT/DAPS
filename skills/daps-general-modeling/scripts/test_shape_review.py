import copy
import unittest
from shape_review import compare


def strip(x0, x1, z0, z1, depth=0):
    return ([(x0, depth, z0), (x1, depth, z0), (x1, depth, z1), (x0, depth, z1)],
            [(0, 1, 2), (2, 3, 0)])


def specimen(mode, points, names=("main",), tolerance=.01):
    return {"schema": "daps.shape.1", "frame": 1, "groups": {"part": list(names)},
            "views": {"A": {"projection": "ortho", "origin_px": [50, 100], "size": [100, 120],
                            "right": [1, 0, 0], "up": [0, 0, 1], "mm_per_px": 1}},
            "scans": [{"id": "arc", "group": "part", "view": "A", "mode": mode,
                       "points": points, "tolerance_px": tolerance, "repair": "review profile"}]}


def rows(plan, meshes):
    return compare(plan, meshes)["checks"][0]["samples"]


class ShapeReview(unittest.TestCase):
    def test_same_bounds_do_not_hide_flat_top(self):
        plan = specimen("top", [[30, 40], [50, 20], [70, 40]])
        peak = ([(-30, 0, 50), (0, 0, 80), (30, 0, 50)], [(0, 1, 2)])
        a = compare(plan, {"main": peak})
        b = compare(plan, {"main": strip(-30, 30, 50, 80)})
        self.assertEqual(a["status"], "review_visual")
        self.assertIsNone(a["signoff"])
        self.assertEqual(b["status"], "review_deviation")
        self.assertEqual([p["delta_mm"] for p in b["checks"][0]["samples"]], [-20, 0, -20])

    def test_empty_ray_is_not_a_gap(self):
        mesh = {"main": strip(0, 10, 10, 40)}
        self.assertEqual(rows(specimen("gap-x", [[40, 72]]), mesh)[0]["state"], "missing")
        self.assertEqual(rows(specimen("top", [[40, 72]]), mesh)[0]["state"], "missing")

    def test_signed_edges_and_scale(self):
        mesh = {"main": strip(0, 10, 10, 40)}
        for mode, point, delta in [("left", [49, 90], 2), ("right", [57, 90], -4),
                                   ("bottom", [53, 94], 2), ("top", [53, 81], -2)]:
            plan = specimen(mode, [point])
            plan["views"]["A"]["mm_per_px"] = 2
            self.assertEqual(rows(plan, mesh)[0]["delta_mm"], delta)
        plan = specimen("left", [[40, 80]])
        plan["views"]["A"]["right"] = [-1, 0, 0]
        self.assertEqual(rows(plan, mesh)[0]["delta_px"], 0)

    def test_air_width_and_intervening_layer(self):
        parts = {"a": strip(-20,-6,10,40), "b": strip(6,20,10,40), "c": strip(-8,8,10,40,5)}
        original = copy.deepcopy(parts)
        p = specimen("gap-x", [[50,70], [50,70,4], [50,70,12]], ["a","b"])
        self.assertEqual([x["state"] for x in rows(p, parts)], ["inside","outside","inside"])
        self.assertEqual(rows(p, parts)[1]["endpoint_errors_px"], [-4,4])
        p["groups"]["part"].append("c")
        self.assertEqual(rows(p, parts)[0]["state"], "missing")
        self.assertEqual(original, parts)

    def test_gap_rotated_and_edge_on(self):
        parts = {"a": strip(0,25,10,20), "b": strip(0,25,30,40), "c": strip(13,13,10,40)}
        q = rows(specimen("gap-y", [[63,75,10]], parts), parts)[0]
        self.assertEqual(q["run_px"], [70,80])
        self.assertEqual(q["part"], ["b","a"])

    def test_clip_holes_and_slack(self):
        parts = {"main": strip(0,10,20,30)}
        q = rows(specimen("cover-x", [[50,75],[61,75],[63,75]], tolerance=1), parts)
        self.assertEqual([v["state"] for v in q], ["inside","inside","outside"])

    def test_depth_at_current_tolerance_and_target_on_a_slope(self):
        parts = {"main": strip(10, 18, 10, 40, -4),
                 "back": strip(-10, 20, 10, 40, 6),
                 "slope": ([(-10, -16, 10), (20, 14, 10), (20, 14, 40), (-10, -16, 40)],
                            [(0, 1, 2), (2, 3, 0)])}
        plan = specimen("left", [[50, 72], [35, 72], [60, 72]], tolerance=1)
        original = copy.deepcopy(parts)
        plan["groups"]["head"] = ["slope", "back"]
        plan["scans"][0]["against"] = "head"
        a, b, c = rows(plan, parts)
        self.assertEqual(a["depth_gap_mm"], {"current": 8, "limit": -1, "target": -2})
        self.assertIsNone(b["depth_gap_mm"]["target"])
        self.assertIsNone(b["depth_gap_mm"]["limit"])
        self.assertEqual(c["depth_gap_mm"], {"current": 8, "limit": 8, "target": 8})
        self.assertEqual(original, parts)

    def test_depth_reversed_camera_vertical_and_scaled(self):
        p = specimen("top", [[51, 82], [51, 96]])
        p["groups"]["body"] = ["other"]
        p["views"]["A"].update(mm_per_px=2, right=[-1,0,0])
        p["scans"][0]["against"] = "body"
        data = {"main": strip(-10, 10, 12, 30, 3), "other": strip(-10, 10, 10, 40, -1)}
        a, b = rows(p, data)
        self.assertEqual(a["depth_gap_mm"], {"current": 4, "limit": 4, "target": 4})
        self.assertEqual(b["depth_gap_mm"], {"current": 4, "limit": None, "target": None})
        self.assertEqual(b["state"], "outside")
        p["views"]["A"]["right"] = [1,0,0]
        self.assertEqual(rows(p, data)[0]["depth_gap_mm"]["current"], -4)

    def test_depth_rejects_unrelated_or_ambiguous_scans(self):
        for mode, names in [("left", None), ("left", ["main"]), ("gap-x", ["other"]),
                            ("cover-y", ["other"])]:
            p = specimen(mode, [[50, 70]])
            if names:
                p["groups"]["body"] = names
            p["scans"][0]["against"] = "body"
            with self.assertRaises(ValueError):
                compare(p, {"main":strip(0,10,20,30), "other":strip(0,10,10,20)})

    def test_optional_depth_keeps_missing_and_unprobed_rows_unchanged(self):
        p = specimen("right", [[50, 70], [50, 93]])
        data = {"main": strip(0, 10, 20, 30), "other":strip(-10, 12, 10, 40)}
        base = rows(p, data)
        p["groups"]["body"] = ["other"]
        p["scans"][0]["against"] = "body"
        a, b = rows(p, data)
        self.assertEqual(a.pop("depth_gap_mm"), {"current": 0, "limit": 0, "target": 0})
        self.assertEqual([a,b], base)

    def test_fail_invalid_inputs(self):
        for mode, points in [("bad", [[5,9]]), ("left", [[5,9,2]]), ("top", [[-1,30]]),
                             ("gap-y", [[1,3,10]]), ("gap-x", [[1,1,-1]]), ("left", []),
                             ("left", [[1, 2, 3, 4]])]:
            with self.assertRaises(ValueError):
                compare(specimen(mode, points), {"main": strip(0,10,20,30)})
        p = specimen("left", [[5,9]])
        with self.assertRaises(ValueError):
            compare(p, {})
        for k,v in [("projection","perspective"), ("mm_per_px",0), ("up",[1,0,0]),
                    ("origin_px",[float('nan'), 9])]:
            q = copy.deepcopy(p)
            q["views"]["A"][k] = v
            with self.assertRaises(ValueError):
                compare(q, {"main":strip(0,10,20,30)})


if __name__ == "__main__":
    unittest.main()
