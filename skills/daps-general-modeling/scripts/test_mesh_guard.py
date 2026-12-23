"""Run directly with: python -B test_mesh_guard.py"""

from dataclasses import dataclass
import unittest

from mesh_guard import (boundary_loops, check_step, edge_face_counts,
                        snapshot_mesh)


@dataclass
class Vertex:
    co: tuple
    select: bool = False


@dataclass
class Element:
    vertices: tuple


class Mesh:
    def __init__(self, points, faces=(), extra_edges=(), selected=()):
        self.vertices = [Vertex(tuple(p), i in selected)
                         for i, p in enumerate(points)]
        self.polygons = [Element(tuple(f)) for f in faces]
        edges = set()
        for face in faces:
            edges.update(tuple(sorted((a, b))) for a, b in
                         zip(face, face[1:] + face[:1]))
        edges.update(tuple(sorted(e)) for e in extra_edges)
        self.edges = [Element(e) for e in sorted(edges)]


POINTS = ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))
FACES = ((0, 1, 2), (0, 2, 3))
OTHER_FACES = ((0, 1, 3), (1, 2, 3))
BOX = ((0, 1.5), (-0.1, 1.1), (-0.1, 0.1))


def snap(points=POINTS, faces=FACES, extra_edges=(), selected=()):
    return snapshot_mesh(Mesh(points, faces, extra_edges, selected))


class MeshGuardTests(unittest.TestCase):
    def test_good_step_with_explicit_motion_map_and_expectations(self):
        before = snap(selected=(2,))
        moved = list(POINTS)
        moved[2] = (1.2, 1, 0)
        after = snap(moved, selected=(2,))
        report = check_step(
            before, after, allowed_bbox=BOX, max_motion=0.3,
            vertex_map={i: i for i in range(4)},
            expected_selected=((1.2, 1, 0),),
            expected_pairs=(((0, 0, 0), (1.2, 1, 0)),),
            expected_boundary_loops=(((0, 0, 0), (1, 0, 0),
                                      (1.2, 1, 0), (0, 1, 0)),),
        )
        self.assertTrue(report.ok, report.issues)
        self.assertEqual(report.stats["boundary_edges"], 4)

    def test_reordered_indices_match_by_position(self):
        order = (2, 0, 3, 1)
        old_to_new = {old: new for new, old in enumerate(order)}
        points = tuple(POINTS[i] for i in order)
        faces = tuple(tuple(old_to_new[i] for i in f) for f in FACES)
        report = check_step(snap(), snap(points, faces),
                            expected_pairs=((POINTS[0], POINTS[2]),))
        self.assertTrue(report.ok, report.issues)

    def test_zero_tolerance_and_dense_duplicate_positions(self):
        self.assertTrue(check_step(snap(), snap(), tolerance=0).ok)
        points = POINTS + (POINTS[0],) * 3000
        crowded = snap(points)
        report = check_step(crowded, crowded)
        self.assertIn("ambiguous_correspondence", report.issues)
        self.assertFalse(report.ok)

    def test_cyclic_face_start_is_same_but_reversed_winding_is_change(self):
        rotated = snap(faces=((1, 2, 0), (2, 3, 0)))
        reversed_faces = snap(faces=((2, 1, 0), (0, 2, 3)))
        self.assertTrue(check_step(snap(), rotated).ok)
        self.assertIn("connectivity_changed",
                      check_step(snap(), reversed_faces).issues)

    def test_outside_region_and_excess_motion(self):
        moved = list(POINTS)
        moved[2] = (2, 1, 0)
        report = check_step(snap(), snap(moved), allowed_bbox=BOX,
                            max_motion=0.2, vertex_map={i: i for i in range(4)})
        self.assertIn("outside_allowed_bbox", report.issues)
        self.assertIn("motion_limit", report.issues)

    def test_motion_without_map_is_uncertain_not_passed(self):
        moved = list(POINTS)
        moved[2] = (1.2, 1, 0)
        report = check_step(snap(), snap(moved), max_motion=0.3)
        self.assertIn("motion_unmapped", report.issues)
        self.assertFalse(report.ok)

    def test_actual_connectivity_change_detected(self):
        report = check_step(snap(), snap(faces=OTHER_FACES))
        self.assertIn("connectivity_changed", report.issues)
        self.assertFalse(report.ok)

    def test_selection_must_equal_spatial_expectation(self):
        after = snap(selected=(1, 3))
        report = check_step(snap(), after, expected_selected=(POINTS[1],))
        self.assertIn("selection_mismatch", report.issues)
        self.assertTrue(check_step(snap(), snap(selected=(1,)),
                                   expected_selected=(POINTS[1],)).ok)

    def test_boundary_rings_are_exact(self):
        before = snap()
        self.assertEqual(len(boundary_loops(before)), 1)
        good = check_step(before, before,
                          expected_boundary_loops=(POINTS,))
        wrong = check_step(before, before,
                           expected_boundary_loops=((POINTS[0], POINTS[1],
                                                     POINTS[2]),))
        self.assertTrue(good.ok, good.issues)
        self.assertIn("boundary_loops_mismatch", wrong.issues)

    def test_wire_edge_is_not_hidden_by_good_face_counts(self):
        with_wire = snap(extra_edges=((1, 3),))
        self.assertEqual(sum(n == 0 for n in edge_face_counts(with_wire).values()), 1)
        report = check_step(snap(), with_wire, allow_topology=True)
        self.assertIn("wire_edges", report.issues)

    def test_wrong_pairing_fails_even_if_edge_counts_match(self):
        wrong = snap(faces=OTHER_FACES)
        report = check_step(snap(), wrong, allow_topology=True,
                            expected_pairs=((POINTS[0], POINTS[2]),))
        self.assertIn("pair_not_connected", report.issues)
        right = check_step(snap(), snap(),
                           expected_pairs=((POINTS[0], POINTS[2]),))
        self.assertTrue(right.ok, right.issues)

    def test_topology_change_outside_allowed_region(self):
        narrow = ((0, 0.5), (-0.1, 1.1), (-0.1, 0.1))
        changed_faces = check_step(snap(), snap(faces=OTHER_FACES),
                                   allow_topology=True, allowed_bbox=narrow)
        self.assertIn("outside_allowed_bbox", changed_faces.issues)
        changed_edges = check_step(snap(), snap(extra_edges=((1, 3),)),
                                   allow_topology=True, allowed_bbox=narrow,
                                   reject_wire_edges=False)
        self.assertIn("outside_allowed_bbox", changed_edges.issues)

    def test_deleting_local_vertex_checks_full_old_edges_and_faces(self):
        local = ((-0.1, 0.1), (-0.1, 0.1), (-0.1, 0.1))
        # Point 0 is inside the edit region; its old edges and faces reach
        # outside. Removing it must not hide those elements from the check.
        after = snap(POINTS[1:], faces=((0, 1, 2),))
        report = check_step(snap(), after, allow_topology=True,
                            allowed_bbox=local)
        self.assertIn("outside_allowed_bbox", report.issues)
        old_wire = snap(faces=(), extra_edges=((0, 1),))
        new_wire = snap(POINTS[1:], faces=())
        edge_report = check_step(old_wire, new_wire, allow_topology=True,
                                 allowed_bbox=local, reject_wire_edges=False)
        self.assertIn("outside_allowed_bbox", edge_report.issues)

    def test_nonfinite_check_parameters_are_rejected(self):
        for kwargs in ({"tolerance": float("nan")},
                       {"tolerance": float("inf")},
                       {"max_motion": float("inf")},
                       {"max_motion": float("nan")},
                       {"allowed_bbox": ((0, 1), (0, float("nan")), (0, 1))},
                       {"allowed_bbox": ((0, 1), (0, 1), (0, float("inf")))}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                check_step(snap(), snap(), **kwargs)

    def test_ambiguous_anchor_fails_closed(self):
        points = POINTS + (POINTS[0],)
        mesh = snap(points, faces=FACES)
        report = check_step(mesh, mesh, expected_selected=(POINTS[0],))
        self.assertIn("anchor_or_boundary_ambiguous", report.issues)

    def test_invalid_face_edge_rejected(self):
        mesh = Mesh(POINTS, FACES)
        mesh.edges.pop()
        with self.assertRaisesRegex(ValueError, "face edge"):
            snapshot_mesh(mesh)


if __name__ == "__main__":
    unittest.main()
