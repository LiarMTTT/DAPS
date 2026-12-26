"""In-memory mesh assessment regressions.

blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P tests/check_assessment_geometry.py
"""
import math
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/daps-mesh-assessment/scripts"))

import bpy
from assess import structural_flags
from decision import decide
from geometry import inspect_mesh


class AssessmentGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (bpy.app.background and "--factory-startup" in sys.argv
                and "--disable-autoexec" in sys.argv and not bpy.data.filepath):
            raise RuntimeError("Use an empty background factory session with autoexec disabled")

    def mesh(self, vertices, faces):
        data = bpy.data.meshes.new("AssessmentFixture")
        data.from_pydata(vertices, [], faces)
        data.update()
        obj = bpy.data.objects.new("Fixture", data)
        bpy.context.scene.collection.objects.link(obj)
        self.addCleanup(bpy.data.meshes.remove, data)
        self.addCleanup(bpy.data.objects.remove, obj, do_unlink=True)
        return obj

    def fan(self, size=6, outer=False):
        ring = [(math.cos(math.tau*i/size), math.sin(math.tau*i/size), 0.) for i in range(size)]
        vertices = [(0., 0., 0.)] + ring
        if outer:
            vertices.extend((2*x, 2*y, 0.) for x, y, _ in ring)
        faces = []
        for i in range(1, size+1):
            j = i % size + 1
            faces.append((0, i, j))
            if outer:
                faces.extend([(i, i+size, j+size), (i, j+size, j)])
        return self.mesh(vertices, faces)

    def quad(self):
        return self.mesh([(0,0,0), (1,0,0), (1,1,0), (0,1,0)], [(0,1,2,3)])

    def inspect(self, obj, regions=None):
        bpy.context.view_layer.update()
        return inspect_mesh(obj, regions)

    def test_valence_jump_and_pole_are_independent(self):
        for degree, outer, expected in [
            (6, False, {"edge_flow_discontinuity"}),
            (6, True, set()),
            (7, False, {"edge_flow_discontinuity", "high_valence_review"}),
            (7, True, {"high_valence_review"}),
        ]:
            with self.subTest(degree=degree, outer=outer):
                row = self.inspect(self.fan(degree, outer))
                hits = [r for r in row["regions"] if r["source"] == "hotspot" and 0 in r["vertex_sample"]]
                self.assertEqual({f for r in hits for f in r["flags"]}, expected)
                if expected:
                    self.assertEqual(len(hits), 1)
                    self.assertEqual(hits[0]["maximum_valence"], degree)
                    self.assertEqual(hits[0]["incident_native_triangles"], degree)

    def test_tiny_positive_weight_intersects_hotspot(self):
        obj = self.fan()
        group = obj.vertex_groups.new(name="Knee")
        for i, weight in enumerate((1e-7, 1., 0.)):
            group.add([i], weight, "REPLACE")
        row = self.inspect(obj, [dict(name="Flexion", group=group.name)])
        plan, = [r for r in row["regions"] if r["source"] == "future_action"]
        hot, = [r for r in row["regions"] if r["source"] == "hotspot"]
        self.assertEqual(plan["vertex_sample"], [0, 1])
        self.assertEqual(plan["intersections"], [
            dict(hotspot=hot["name"], shared_vertices=1, flags=["edge_flow_discontinuity"])])
        self.assertEqual(hot["motion_regions"], [
            dict(name="Flexion", source="future_action", shared_vertices=1)])

    def test_indices_validated_before_deduplication(self):
        obj = self.quad()
        for ids in ([1, True, 1.0], [1, 1.0], [0, False], [-1], [4]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.inspect(obj, [dict(name="Region", vertices=ids)])
        row = self.inspect(obj, [dict(name="Region", vertices=[1, 1, 2])])
        self.assertEqual(row["regions"][0]["vertex_sample"], [1, 2])

    def still(self, obj, collapsed):
        row = self.inspect(obj)
        row["defects"] = structural_flags(obj.data)
        self.assertEqual(row["defects"], {})
        self.assertEqual(row["base"]["area"], 1.)
        self.assertEqual(row["evaluated"]["area"], 0. if collapsed else 1.)
        metrics = dict(input_sha256="a"*64, objects=[row], scene_meshes=[obj.name])
        check = dict(object=obj.name, area="whole", test="appearance",
                     extent="object", result="ok", note="Synthetic positive control")
        brief = dict(input_sha256=metrics["input_sha256"], purpose="still", scope="asset",
                     target="static", checks=[check])
        result = decide(metrics, brief)
        self.assertIsNone(result["signoff"])
        self.assertEqual("evaluated_surface_empty_or_invalid" in row["warnings"], collapsed)
        for item in (result, result["components"][0]):
            self.assertEqual(item["action"] == "keep", not collapsed, item)
        return row

    def test_disabled_key_is_candidate_active_collapse_blocks_keep(self):
        obj = self.quad()
        obj.shape_key_add(name="Basis")
        key = obj.shape_key_add(name="Collapse")
        for point in key.data:
            point.co = (0., 0., 0.)
        for value in (0., 1., 0.):
            with self.subTest(value=value):
                key.value = value
                row = self.still(obj, collapsed=bool(value))
                self.assertEqual(key.value, value)
                self.assertEqual(row["evaluated"]["triangles"], 2)
                self.assertEqual(row["shape_keys"][0]["quality"]["collapse_candidates"], 2)
                region, = [r for r in row["regions"] if r["source"] == "shape_key"]
                self.assertIn("key_triangle_collapse_candidate", region["flags"])
                self.assertEqual(region["suspect_polygon_sample"], [0])

    def test_empty_modifier_result_blocks_keep(self):
        obj = self.quad()
        group = obj.vertex_groups.new(name="Empty")
        mod = obj.modifiers.new("Hide", "MASK")
        mod.vertex_group = group.name
        row = self.still(obj, collapsed=True)
        self.assertEqual(row["evaluated"]["triangles"], 0)


if __name__ == "__main__":
    if not unittest.main(argv=[__file__], verbosity=2, exit=False).result.wasSuccessful():
        raise RuntimeError("Mesh assessment geometry regression failed")
