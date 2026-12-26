"""Read-only checks for travelling actions. Consume evaluated poses in order, never store a vertex track."""
import math


def need(ok, message):
    if not ok:
        raise ValueError(message)


def real(x):
    return type(x) in (int, float) and math.isfinite(x)


def values(v, n):
    t = tuple(v)
    need(len(t) == n and all(real(x) for x in t), "Invalid evaluated transform")
    return t


def normal(q):
    q = values(q, 4)
    norm = math.hypot(*q)
    need(math.isfinite(norm) and norm > 1e-12, "Zero or invalid quaternion")
    return tuple(x / norm for x in q)


def relative(parent, child):
    """World rotations in xyzw order. Use a palm or the preceding weighted phalanx as parent."""
    x, y, z, w = normal(parent)
    a, b, c, d = normal(child)
    return normal((w*a-x*d-y*c+z*b, w*b-y*d-z*a+x*c, w*c-z*d-x*b+y*a, w*d+x*a+y*b+z*c))


def angle(a, b):
    """Shortest distance in degrees, invariant under quaternion sign reversal."""
    dot = abs(sum(x*y for x, y in zip(a, b)))
    return math.degrees(2 * math.acos(min(1.0, dot)))


def update(record, key, x, frame):
    need(real(x), "Invalid measurement")
    if key not in record or x > record[key]["value"]:
        record[key] = dict(frame=frame, value=x)


def hand_motion(frames, parents):
    """Yield-independent summary of (frame, {stable_joint_id: world_xyzw}) observations."""
    need(parents and all(child and parent and child != parent for child, parent in parents.items()),
         "Map weighted joints to their reference joints")
    stats = {k: {} for k in parents}
    previous, first, last = {}, {}, None
    for f, pose in frames:
        need(type(f) is int and (last is None or f == last + 1), "Missing hand frame")
        for joint, parent in parents.items():
            need(parent in pose and joint in pose, "Missing pose for " + str(joint))
            q = relative(pose[parent], pose[joint])
            update(stats[joint], "excursion_deg", angle(first.setdefault(joint, q), q), f)
            if last is not None:
                update(stats[joint], "step_deg", angle(previous[joint], q), f)
            previous[joint] = q
        last = f
    need(all("step_deg" in s for s in stats.values()), "Need at least two hand observations")
    return stats


def support_windows(frames, windows, *, up, floor=0.0, metres_per_unit=1.0):
    """One shoe at a time. frames yields (frame, {point_id: world_xyz}) with stable IDs.
    Windows are inclusive. Only the first observation of the current plant is retained.
    """
    need(up in ("Y", "Z") and real(floor) and real(metres_per_unit) and metres_per_unit > 0,
         "Specify the ground plane and distance scale")
    axis, mm = "XYZ".index(up), 1000 * metres_per_unit
    report = []
    for start, end in windows:
        need(type(start) is int and type(end) is int and start <= end and
             (not report or report[-1]["end"] < start), "Support intervals must be ordered and disjoint")
        report.append(dict(start=start, end=end))
    need(report, "Missing contact intervals")
    last, ids, index, base, swing = None, None, 0, None, {}
    for f, points in frames:
        need(type(f) is int and (last is None or f == last + 1), "Missing sole frame")
        if last is None:
            need(f <= report[0]["start"], "Missing start of first plant")
            ids = set(points)
        need(ids and set(points) == ids, "Sole point IDs changed")
        now = {k: values(v, 3) for k, v in points.items()}
        low = (min(v[axis] for v in now.values()) - floor) * mm
        need(real(low), "Non-finite floor clearance")
        if index == len(report) or f < report[index]["start"]:
            update(swing, "clearance_mm", low, f)
        else:
            row = report[index]
            if f == row["start"]:
                base = now
            drift, slide = 0.0, 0.0
            for k, p in now.items():
                q = base[k]
                drift = max(drift, math.dist(p, q))
                slide = max(slide, math.hypot(*(x-y for i, (x, y) in enumerate(zip(p, q)) if i != axis)))
            update(row, "drift_mm", drift*mm, f)
            update(row, "horizontal_mm", slide*mm, f)
            update(row, "below_floor_mm", max(0.0, -low), f)
            update(row, "above_floor_mm", max(0.0, low), f)
            if f == row["end"]:
                index += 1
                base = None
        last = f
    need(index == len(report), "Incomplete support interval")
    return dict(points=len(ids), support=report, swing=swing or None, signoff=None)


def bend_direction(root, joint, target, pole, *, tolerance):
    """Signed alignment of actual and intended bends in the plane normal to the limb axis."""
    need(real(tolerance) and tolerance > 0, "Provide a positive length tolerance")
    root = values(root, 3)
    def delta(p):
        return tuple(a-b for a, b in zip(values(p, 3), root))
    def dot(a, b):
        return sum(x*y for x, y in zip(a, b))
    axis = delta(target)
    length = math.hypot(*axis)
    if length <= tolerance:
        return None
    unit = [v/length for v in axis]
    def projected(p):
        v = delta(p)
        parallel = dot(v, unit)
        return tuple(x-parallel*y for x, y in zip(v, unit))
    bend, intended = projected(joint), projected(pole)
    a, b = math.hypot(*bend), math.hypot(*intended)
    if min(a, b) <= tolerance:
        return None
    return max(-1.0, min(1.0, dot(bend, intended)/(a*b)))
