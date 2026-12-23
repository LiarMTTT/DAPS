"""Read-only dynamic UV checks. NumPy only. Indices belong to one frozen mesh.

All coordinates are Blender UVs (bottom-left). Pixel arrays are top-left RGB.
No nearest-neighbour matching, island merging, texture edits or mesh writes.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import numpy as np


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def indices(a, name):
    a = np.asarray(a)
    require(a.dtype.kind in "iu" and a.ndim == 1 and len(a) > 0 and a.min() >= 0, name)
    return a.astype(np.int64)


@dataclass(frozen=True)
class Cut:
    vertices: tuple
    faces: tuple
    materials: tuple
    sides: tuple
    kind: str

    def paired(self, t):
        """Same physical direction along both sides, even with reversed face winding."""
        t = np.asarray(t, dtype=float)
        require(t.ndim == 1 and len(t) and np.all((t >= 0) & (t <= 1)), "edge parameter")
        a = np.asarray(self.sides)
        return a[:, :1] + t[None, :, None] * (a[:, 1:] - a[:, :1])


def cuts(vertices, starts, uv, materials, eps=1e-7):
    """Classify polygon edges by actual UV continuity. Exclude internal tessellation edges."""
    v = indices(vertices, "corner vertices")
    start = indices(starts, "polygon starts")
    mat = indices(materials, "material slots")
    require(start[0] == 0 and len(start) == len(mat) and np.min(np.diff(np.r_[start, len(v)])) >= 3,
            "invalid polygon boundaries")
    uv = np.asarray(uv, dtype=float)
    require(uv.shape == (len(v), 2) and np.isfinite(uv).all() and 0 <= eps < 1, "invalid UV")
    sides = defaultdict(list)
    for face, (lo, hi) in enumerate(zip(start, np.r_[start[1:], len(v)])):
        ring = v[lo:hi].tolist()
        require(len(set(ring)) == len(ring), "repeated polygon vertex")
        for j, b in enumerate(ring):
            a = ring[j - 1]
            ia, ib = lo + (j - 1) % len(ring), lo + j
            key, corners = ((a, b), (ia, ib)) if a < b else ((b, a), (ib, ia))
            sides[key].append((face, a < b, corners))
    counts, out = Counter(), []
    for edge, pair in sorted(sides.items()):
        if len(pair) != 2:
            counts["open" if len(pair) == 1 else "nonmanifold"] += 1
            continue
        (a, forward, i), (b, other, j) = pair
        if forward == other:
            counts["winding"] += 1
            continue
        offset = max(abs(uv[i[0]] - uv[j[0]]).max(), abs(uv[i[1]] - uv[j[1]]).max())
        kind = "material" if mat[a] != mat[b] else "split" if offset > eps else "continuous"
        counts[kind] += 1
        if kind != "continuous":
            out.append(Cut(edge, (a, b), (int(mat[a]), int(mat[b])),
                           tuple(tuple(tuple(uv[k]) for k in side) for side in (i, j)), kind))
    return dict(counts), out


class Strain:
    """Principal length ratios on fixed triangles. Invariant to translation and rotation.

    The reference parameterization is the first surface, not unit UV space.
    The two singular values bound the change of length of a painted line.
    """
    def __init__(self, reference, triangles, uv=None):
        self.rest = np.asarray(reference, dtype=float)
        t = np.asarray(triangles)
        require(self.rest.ndim == 2 and self.rest.shape[1] == 3 and np.isfinite(self.rest).all(),
                "bad reference points")
        require(t.dtype.kind in "iu" and t.ndim == 2 and len(t) and t.shape[1] == 3 and
                t.min() >= 0 and t.max() < len(self.rest), "bad triangles")
        self.triangles = t.copy()
        x, y = self._basis(self.rest)
        xx = self._dot(x, x)
        xy = self._dot(x, y)
        n = np.cross(x, y)
        area2 = np.sqrt(self._dot(n, n))
        require((xx > 0).all() and (area2 > 0).all(), "zero-area reference triangle")
        self.area = area2 / 2
        self.r00 = (1 / np.sqrt(xx))[:, None]
        self.r11 = (np.sqrt(xx) / area2)[:, None]
        self.shear = (xy / xx)[:, None]
        self.uv_area = None
        if uv is not None:
            uv = np.asarray(uv, float)
            require(uv.shape == (len(t), 3, 2) and np.isfinite(uv).all(), "bad corner UVs")
            a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
            self.uv_area = .5 * (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])

    def _basis(self, points):
        a, b, c = self.triangles.T
        p = points[a]
        return points[b] - p, points[c] - p

    @staticmethod
    def _dot(x, y):
        return np.einsum("ij,ij->i", x, y)

    def measure(self, points):
        p = np.asarray(points, float)
        require(p.shape == self.rest.shape and np.isfinite(p).all(), "point count or coordinates changed")
        u, v = self._basis(p)
        a, b = u * self.r00, (v - u * self.shear) * self.r11
        aa, bb, ab = self._dot(a, a), self._dot(b, b), self._dot(a, b)
        hi = np.sqrt(.5 * (aa + bb + np.hypot(aa - bb, 2 * ab)))
        # A cross product avoids cancellation in trace minus discriminant near a fold.
        n = np.cross(a, b)
        area = np.sqrt(self._dot(n, n))
        lo = np.divide(area, hi, out=np.zeros_like(area), where=hi > 0)
        require(np.isfinite(hi + lo + area).all(), "unstable length ratios")
        return hi, lo, area


def linear_samples(pixels, uv, level=0, srgb=True, filtering="linear"):
    """Fixed mip level, clamp-to-edge, RGB8. Decode colour before filtering.

    Exactly average a power-of-two box for each touched texel. This is a diagnostic
    of the sampling footprint. Hardware derivatives and compression are separate.
    """
    p = np.asarray(pixels)
    require(p.ndim == 3 and p.shape[2] == 3 and p.dtype == np.uint8, "expected HxWx3 uint8")
    h, w = p.shape[:2]
    require(type(level) is int and 0 <= level <= 8 and min(w, h) >= 2**level and
            h % (2**level) == 0 and w % (2**level) == 0, "unsupported mip size")
    require(filtering in ("linear", "point"), "filter mode")
    q = np.asarray(uv, dtype=float)
    require(q.ndim == 2 and q.shape[1] == 2 and np.isfinite(q).all() and
            np.all((0 <= q) & (q <= 1)), "single 0-1 tile required")
    lut = np.arange(256) / 255.
    if srgb:
        lut = np.where(lut <= .04045, lut / 12.92, ((lut + .055) / 1.055) ** 2.4)
    scale = 2**level
    width, height = w // scale, h // scale
    coord = q * [width, -height] + [0, height]
    if filtering == "linear":
        coord -= .5
    xy = np.floor(coord).astype(np.int64)
    frac = coord - xy
    result = np.zeros((len(q), 3), float)
    for dx, dy in ([(0, 0)] if filtering == "point" else [(0, 0), (0, 1), (1, 0), (1, 1)]):
        x = (xy[:, 0] + dx).clip(0, width - 1)
        y = (xy[:, 1] + dy).clip(0, height - 1)
        ids, rev = np.unique(y * width + x, return_inverse=True)
        values = np.empty((len(ids), 3))
        offset = np.arange(scale)
        step = max(1, 131072 // (scale * scale))
        for start in range(0, len(ids), step):
            group = ids[start:start + step]
            rows = (group // width)[:, None] * scale + offset
            cols = (group % width)[:, None] * scale + offset
            values[start:start + step] = lut[p[rows[:, :, None], cols[:, None, :]]].mean(axis=(1, 2))
        weight = (1 - np.abs(frac - [dx, dy])).prod(axis=1) if filtering == "linear" else np.ones(len(q))
        result += values[rev.reshape(-1)] * weight[:, None]
    if srgb:
        result = np.where(result <= .0031308, 12.92 * result, 1.055 * result ** (1 / 2.4) - .055)
    return result * 255.


def seam_table(pairs, images, levels=(0, 2, 4), steps=5, srgb=True, filtering="linear"):
    """Return per-sample max channel differences. Never blend distinct materials."""
    require(type(steps) is int and steps > 0 and pairs and levels, "missing seam probes")
    require(all(p.kind == "split" and p.materials[0] == p.materials[1] for p in pairs),
            "material boundary is protected")
    q = np.asarray([p.paired((np.arange(steps) + .5) / steps) for p in pairs])
    slots = np.asarray([p.materials[0] for p in pairs])
    scores = np.empty((len(pairs), steps, len(levels)))
    for slot in np.unique(slots):
        mask = slots == slot
        pixels = images[int(slot)]
        for i, level in enumerate(levels):
            rgb = linear_samples(pixels, q[mask].reshape(-1, 2), level, srgb, filtering)
            rgb = rgb.reshape(-1, 2, steps, 3)
            scores[mask, :, i] = np.abs(rgb[:, 0] - rgb[:, 1]).max(axis=-1)
    return scores
