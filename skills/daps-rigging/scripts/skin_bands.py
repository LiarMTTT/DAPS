"""Read-only longitudinal skin sections on a supplied rest surface.

All geometry is in one orthonormal frame. Supply actual rest triangulation
and a normalized scalar per vertex. This tool never changes a mesh or rig.
"""
import math
import numpy as np


def _vector(x, label):
    v = np.asarray(x)
    if v.shape != (3,) or v.dtype.kind not in 'fiu' or not np.isfinite(v).all():
        raise ValueError(label)
    return v.astype(np.float64, copy=False)


def _numbers(xs, label):
    data = np.asarray(xs)
    if (data.ndim != 1 or data.dtype.kind not in 'fiu' or not data.size
            or not np.isfinite(data).all() or len(np.unique(data)) != data.size):
        raise ValueError(label)
    return data.astype(np.float64, copy=False)


def section_crossings(points, triangles, weights, *, center, distal, posterior,
                      mm_per_unit, offsets=(-.05, -.025, 0., .025, .05),
                      levels=(.2, .5, .8), radius=.5, half_length=.32,
                      side_clearance=.015):
    """Find increasing distal-weight crossings nearest the joint on either side.

    center and distal are positions. posterior is a direction. Transverse
    offset is positive along cross(proximal, posterior). All window sizes and
    offsets are fractions of segment length. Level intersections are solved
    on real triangles. An unresolved side is None. Candidate counts include
    triangle ties on shared edges. Multiple candidates need visual checking.
    """
    v, f, w = np.asarray(points), np.asarray(triangles), np.asarray(weights)
    if (v.ndim != 2 or v.shape[1] != 3 or len(v) < 3 or v.dtype.kind not in 'fiu'
            or not np.isfinite(v).all()):
        raise ValueError('expected finite N by 3 rest points')
    if (f.ndim != 2 or f.shape[1] != 3 or not len(f) or f.dtype.kind not in 'iu'
            or f.min() < 0 or f.max() >= len(v) or (f == np.roll(f, 1, axis=1)).any()):
        raise ValueError('invalid or repeated triangle corner')
    if (w.shape != (len(v),) or w.dtype.kind not in 'fiu' or not np.isfinite(w).all()
            or w.min() < -1.e-7 or w.max() > 1.0000001):
        raise ValueError('expected one normalized weight per vertex')
    bounds = (mm_per_unit, radius, half_length, side_clearance)
    if (not all(type(x) in (int, float) and math.isfinite(x) for x in bounds)
            or mm_per_unit <= 0 or half_length <= 0 or not 0 <= side_clearance < radius):
        raise ValueError('invalid scale or search window')
    offsets, levels = _numbers(offsets, 'offsets'), _numbers(levels, 'levels')
    if ((abs(offsets) >= radius).any() or levels.min() <= 0 or levels.max() >= 1):
        raise ValueError('offset outside window or invalid level')
    origin = _vector(center, 'center')
    axis = origin - _vector(distal, 'distal')
    length = math.hypot(*axis)
    rear = _vector(posterior, 'posterior')
    if not math.isfinite(length) or not length:
        raise ValueError('invalid segment')
    axis = axis / length
    transverse = np.cross(axis, rear)
    magnitude = math.hypot(*transverse)
    if magnitude <= 1.e-8 * math.hypot(*rear):
        raise ValueError('posterior direction parallel to segment')
    transverse /= magnitude
    depth = np.cross(transverse, axis)
    relative = (v - origin) / length
    if not np.isfinite(relative).all() or not math.isfinite(length * mm_per_unit):
        raise ValueError('invalid normalized coordinates')
    x, z, y = (relative @ direction for direction in (transverse, axis, depth))
    w = np.clip(w.astype(np.float64, copy=False), 0., 1.)
    samples = []
    for offset in offsets:
        dx = x[f] - offset
        mask = (dx.min(1) <= 0) & (dx.max(1) >= 0)
        ids = np.flatnonzero(mask)
        faces = f[ids]
        cut = dx[mask]
        along = z[faces]
        projected = np.cross(cut, along).sum(1)
        for level in levels:
            # Barycentric weights solve cut = 0, scalar - level = 0, sum = 1.
            c = np.cross(cut, w[faces] - level)
            det = c.sum(1)
            with np.errstate(divide='ignore', invalid='ignore'):
                b = c / det[:, None]
                slope = det / projected
                t = (along * b).sum(1)
                d = (y[faces] * b).sum(1)
            good = ((abs(det) > 1.e-12) & np.isfinite(slope) & (slope < 0.)
                    & (b.min(1) >= -1.e-8) & (b.max(1) <= 1.00000001)
                    & (abs(t) < half_length) & (t*t+d*d+offset*offset < radius*radius))
            row = {'offset': float(offset), 'level': float(level)}
            for side, sign in [('front', -1), ('back', 1)]:
                valid = np.flatnonzero(good & (sign*d > side_clearance))
                if not len(valid):
                    row[side] = None
                    continue
                j = valid[np.argmin(abs(t[valid]))]
                coeff = np.maximum(0., b[j])
                coeff /= coeff.sum()
                row[side] = dict(triangle=int(ids[j]), corners=faces[j].tolist(),
                                 barycentric=coeff.tolist(), candidates=len(valid),
                                 proximal_mm=float(t[j]*length*mm_per_unit),
                                 posterior_mm=float(d[j]*length*mm_per_unit))
            samples.append(row)
    return samples
