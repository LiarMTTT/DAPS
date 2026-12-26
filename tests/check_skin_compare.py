"""Check the optional, read-only pose comparison helpers without loading a user's scene."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/daps-rigging/scripts'))
from skin_compare import compare_pose, layout_key, surface_point
from skin_bands import section_crossings


class TestComparison(unittest.TestCase):
    def setUp(self):
        self.rest = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1.]], dtype=float)
        self.a = self.rest.copy()
        self.a[[1, 2], 1] = .01
        self.shift = [1e-6, 0, 0]
        self.b = self.a + self.shift
        self.b[2, 2] += .003
        self.layout = layout_key(4, [0, 1, 2, 3], [4])

    def compare(self, **options):
        cfg = dict(reference_layout=self.layout, trial_layout=self.layout,
                   regions={'all': [0, 1, 2, 3], 'patch': [2]}, mm_per_unit=1000,
                   rest_tolerance_mm=.01, command='arm',
                   response={'reference': 'observed 10', 'trial': 'observed 10'})
        cfg.update(options)
        return compare_pose(self.rest, self.a, self.rest+self.shift, self.b, **cfg)

    def test_different_origins_and_mask(self):
        prior = self.b.copy()
        result = self.compare(reference_kept=[True, True, False, True])
        row = result['regions']['all']
        self.assertAlmostEqual(row['error_mm']['maximum'], 3)
        self.assertEqual(row['peak_vertex'], 2)
        self.assertAlmostEqual(row['peak_trial_minus_reference_mm'][2], 3)
        self.assertAlmostEqual(row['kept_error_mm']['maximum'], 0)
        self.assertIsNone(result['regions']['patch']['kept_error_mm'])
        self.assertIsNone(result['signoff'])
        np.testing.assert_array_equal(prior, self.b)

    def test_shared_drift(self):
        self.b = self.a+self.shift
        row = self.compare()['regions']['all']
        self.assertAlmostEqual(row['error_mm']['maximum'], 0)
        self.assertAlmostEqual(row['reference_mm']['maximum'], 10)
        self.assertAlmostEqual(row['trial_mm']['maximum'], 10)
        self.assertNotIn('kept_error_mm', row)

    def test_reject_mismatch(self):
        changed = layout_key(4, [0, 2, 1, 3], [4])
        for kwargs in (dict(trial_layout=changed), dict(regions={'x': [2, 2]}),
                       dict(regions={'x': [-1]}), dict(response={}), dict(mm_per_unit=0),
                       dict(reference_kept=[1, 1, 1, 0]), dict(rest_tolerance_mm=.00001)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.compare(**kwargs)
        self.b[0, 1] = np.nan
        self.assertRaises(ValueError, self.compare)
        self.assertRaises(ValueError, layout_key, 4, [1, 2, 3, 1], [3])

    def test_barycentric_landmark(self):
        p = surface_point(self.a, [0, 1, 2], [.5, .25, .25])
        np.testing.assert_allclose(p, [.5, .005, .25])
        self.assertRaises(ValueError, surface_point, self.a, [0, 1, 2], [2, -1, 0])
        self.assertRaises(ValueError, surface_point, self.a, [0, 1, 2], [.1, .2, .4])


class TestSection(unittest.TestCase):
    def setUp(self):
        self.data = dict(
            points=np.array([[x, y, z] for y in (-.1, .1)
                                    for x, z in [(-.2, .1), (.2, .1), (0., -.1)]]),
            triangles=[[0, 1, 2], [3, 4, 5]], weights=[0, 0, 1, .1, .1, .9],
            center=[0, 0, 0], distal=[0, 0, -1], posterior=[0, 1, 0],
            mm_per_unit=1000, offsets=[0.], levels=[.3, .5])

    def test_physical_units_and_front_back(self):
        a, b = section_crossings(**self.data)
        self.assertAlmostEqual(a['front']['proximal_mm'], 40.)
        self.assertAlmostEqual(a['back']['proximal_mm'], 50.)
        self.assertAlmostEqual(b['front']['posterior_mm'], -100.)
        hit = b['back']
        p = surface_point(self.data['points'], hit['corners'], hit['barycentric'])
        np.testing.assert_allclose(p, [0, .1, 0], atol=1.e-9)
        scaled = dict(self.data, points=self.data['points']*1000,
                      distal=[0, 0, -1000], mm_per_unit=1)
        self.assertEqual(section_crossings(**scaled), [a, b])

    def test_missing_or_reversed_crossing(self):
        for w in ([0.]*6, [1, 1, 0, 1, 1, 0]):
            for row in section_crossings(**dict(self.data, weights=w)):
                self.assertIsNone(row['front'])
                self.assertIsNone(row['back'])
        for row in section_crossings(**dict(self.data, triangles=[[0, 1, 2]])):
            self.assertIsNotNone(row['front'])
            self.assertIsNone(row['back'])

    def test_section_rejects_uncertain_inputs(self):
        for bad in (dict(triangles=[[1, 2, 6]]), dict(triangles=[[0, 0, 2]]),
                    dict(distal=[0, 0, 0]), dict(posterior=[0, 0, 2]),
                    dict(offsets=[0, 0]), dict(levels=[-1]), dict(weights=[0.]*5),
                    dict(weights=[float('nan')]*6), dict(radius=0), dict(mm_per_unit=0)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                section_crossings(**dict(self.data, **bad))


if __name__ == '__main__':
    unittest.main()
