"""Read-only, one-pose skinning comparison for two copies with identical vertex order.

NumPy is included with Blender. Coordinates must use the same axes, origin and
scale. See references/rebind.en.md for capture and independent-trial rules.
"""
from collections.abc import Mapping
import hashlib
import math

import numpy as np


def _need(ok, message):
    if not ok:
        raise ValueError(message)


def _valid_scale(value, name):
    _need(isinstance(value, (float, int)) and not isinstance(value, bool)
          and math.isfinite(value) and value > 0, name)
    return float(value)


def _ids(values, size):
    ids = np.asarray(values)
    _need(ids.ndim == 1 and ids.dtype.kind in 'iu' and ids.size > 0
          and ids.min() >= 0 and ids.max() < size
          and len(np.unique(ids)) == len(ids), 'invalid or repeated region index')
    return ids.astype(np.intp, copy=False)


def layout_key(vertex_count, corner_vertices, polygon_sizes):
    """Fingerprint ordered polygon corners, including their polygon boundaries."""
    _need(type(vertex_count) is int and vertex_count > 0, 'vertex count')
    c, n = np.asarray(corner_vertices), np.asarray(polygon_sizes)
    _need(c.ndim == n.ndim == 1 and c.dtype.kind in 'iu' and n.dtype.kind in 'iu'
          and n.size > 0 and c.size > 0 and n.min() >= 3 and n.max() <= len(c)
          and sum(map(int, n)) == len(c) and c.min() >= 0 and c.max() < vertex_count,
          'malformed corners or polygon boundaries')
    h = hashlib.sha256()
    for array in ([vertex_count, len(c), len(n)], c, n):
        h.update(np.asarray(array, dtype='<u8').tobytes())
    return h.hexdigest()


def _summary(values):
    if not len(values):
        return None
    median, p95, peak = np.percentile(values, [50, 95, 100])
    return dict(n=len(values), median=float(median), p95=float(p95), maximum=float(peak))


def _points(values):
    x = np.asarray(values)
    _need(x.dtype.kind in 'fiu' and x.ndim == 2 and x.shape[1] == 3 and x.shape[0]
          and np.isfinite(x).all(), 'expected finite N by 3 points')
    return x.astype(np.float64, copy=False)


def surface_point(points, corners, barycentric):
    """Follow an existing surface sample by vertex IDs and barycentric coordinates."""
    v = _points(points)
    ids = _ids(corners, len(v))
    w = np.asarray(barycentric)
    _need(len(ids) == 3 and w.shape == (3,) and w.dtype.kind in 'fiu'
          and np.isfinite(w).all() and w.min() >= 0 and abs(float(w.sum())-1) <= 1e-6,
          'invalid surface sample')
    return (w.astype(np.float64) / float(w.sum())) @ v[ids]


def compare_pose(reference_rest, reference_pose, trial_rest, trial_pose, *,
                 reference_layout, trial_layout, regions, mm_per_unit,
                 rest_tolerance_mm, command, response, reference_kept=None):
    """Compare displacement on shared IDs. Regions may overlap and are never pooled.

    command is the agreed pose ID. response describes the measured original
    and trial drives separately. A saved mask is a filter on original IDs,
    not a camera visibility test and never a reason to discard the full row.
    """
    scale = _valid_scale(mm_per_unit, 'mm_per_unit')
    tolerance = _valid_scale(rest_tolerance_mm, 'rest_tolerance_mm')
    _need(isinstance(reference_layout, str) and len(reference_layout) == 64
          and all(c in '0123456789abcdef' for c in reference_layout)
          and reference_layout == trial_layout, 'point order or topology differs')
    _need(isinstance(command, str) and command.strip(), 'pose ID')
    _need(isinstance(response, Mapping) and set(response) == {'reference', 'trial'}
          and all(isinstance(note, str) and note.strip() for note in response.values()),
          'record actual control response on each side')
    a0, a, b0, b = map(_points, (reference_rest, reference_pose, trial_rest, trial_pose))
    _need(a0.shape == a.shape == b0.shape == b.shape, 'point count differs')
    _need(isinstance(regions, Mapping) and regions, 'empty region set')
    count = len(a0)
    if reference_kept is not None:
        kept = np.asarray(reference_kept)
        _need(kept.dtype.kind == 'b' and kept.shape == (count,), 'invalid source mask')
    with np.errstate(over='raise', invalid='raise'):
        rest = np.linalg.norm(a0-b0, axis=1) * scale
        _need(rest.max() <= tolerance, 'rest mismatch beyond declared tolerance')
        da, db = (a-a0)*scale, (b-b0)*scale
        delta = np.linalg.norm(db-da, axis=1)
        move_a, move_b = (np.linalg.norm(d, axis=1) for d in (da, db))
    data = {}
    for name, region in regions.items():
        _need(isinstance(name, str) and name.strip(), 'empty region name')
        ids = _ids(region, count)
        peak = int(ids[np.argmax(delta[ids])])
        row = dict(error_mm=_summary(delta[ids]), reference_mm=_summary(move_a[ids]),
                   trial_mm=_summary(move_b[ids]), peak_vertex=peak,
                   peak_trial_minus_reference_mm=(db[peak]-da[peak]).tolist())
        if reference_kept is not None:
            subset = ids[kept[ids]]
            row.update(source_kept_count=len(subset), kept_error_mm=_summary(delta[subset]))
        data[name] = row
    return dict(schema='daps.skin.comparison.1', command=command, response=dict(response),
                layout=reference_layout, count=count, rest_mm=_summary(rest),
                rest_tolerance_mm=tolerance, mm_per_unit=scale, regions=data, signoff=None)
