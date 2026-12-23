"""Read-only measurements on an ordered quad strip and independent Z sections.

World axes are Z up, X across, Y depth, in mm. Ordinals in measurements are
zero-based. A narrow projection, a short chord and a physical crease differ.
"""
import math
from collections import defaultdict

EPS = 1e-8


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    r, s, t = b
    return y*t-z*s, z*r-x*t, x*s-y*r


def unit(v):
    length = math.hypot(*v)
    require(length > EPS, "undefined tangent or collapsed section")
    return tuple(x/length for x in v)


def project(v, normal):
    return sub(v, (dot(v, normal)*x for x in normal))


def angle(a, b):
    return math.degrees(math.atan2(math.hypot(*cross(a, b)), dot(a, b)))


def twist(t0, t1, d0, d1):
    """Carry d0 along the shortest tangent rotation, then measure residual roll."""
    axis = cross(t0, t1)
    c = dot(t0, t1)
    require(c > -1 + EPS, "opposite tangents, split this run")
    k = cross(axis, d0)
    v = tuple(x + y + z/(1+c) for x, y, z in zip(d0, k, cross(axis, k)))
    return math.degrees(math.atan2(dot(t1, cross(v, d1)), dot(v, d1)))


def edge(a, b):
    return (a, b) if a < b else (b, a)


def edges(face):
    return [edge(a, b) for a, b in zip(face, (*face[1:], face[0]))]


def incidence(faces):
    lookup = defaultdict(list)
    for i, face in enumerate(faces):
        for e in edges(face):
            lookup[e].append(i)
    return lookup


def walk(faces, seed, face, rows, closed=False):
    """Propagate one selected cross-row. A pole, a branch or a missing rail stops the walk."""
    require(type(closed) is bool and type(face) is int and 0 <= face < len(faces), "first face")
    require(isinstance(seed, (tuple, list)) and len(seed) >= (3 if closed else 2) and
            all(type(i) is int and i >= 0 for i in seed) and len(seed) == len(set(seed)), "directed seed")
    require(type(rows) is int and 3 <= rows <= len(faces)+1, "need at least three rows")
    lookup = incidence(faces)
    result = [tuple(seed)]
    used, seen = set(seed), set()
    while len(result) < rows:
        row = result[-1]
        pairs = list(zip(row, row[1:]))
        if closed:
            pairs.append((row[-1], row[0]))
        next_row, following = {}, []
        for col, (a, b) in enumerate(pairs):
            owners = lookup[edge(a, b)]
            require(0 < len(owners) <= 2, "missing or nonmanifold cross edge")
            candidates = [i for i in owners if i not in seen]
            if not seen and col == 0:
                candidates = [i for i in candidates if i == face]
            if col:
                rail = lookup[edge(a, next_row[a])]
                require(len(rail) == 2, "ambiguous or broken longitudinal edge")
                candidates = [i for i in candidates if i in rail and i != following[-1]]
            require(len(candidates) == 1, "row %d ends or branches, inspect the split" % (len(result)-1))
            idx = candidates[0]
            f = faces[idx]
            require(len(f) == len(set(f)) == 4 and idx not in following, "non-quad or folded row")
            for v, w in ((a, b), (b, a)):
                k = f.index(v)
                opposite = f[k-1] if f[k-1] != w else f[(k+1) % 4]
                require(opposite not in used and next_row.get(v, opposite) == opposite,
                        "inconsistent column correspondence")
                require(len(lookup[edge(v, opposite)]) <= 2, "nonmanifold rail")
                next_row[v] = opposite
            following.append(idx)
        new = tuple(next_row[v] for v in row)
        require(len(set(new)) == len(row), "columns merge")
        require(all(len(lookup[e]) <= 2 for e in edges(new)[:len(pairs)]), "nonmanifold exit")
        result.append(new)
        seen.update(following)
        used.update(new)
    return result


def bottleneck(values):
    """Locate the largest relative recovery, without spanning unresolved rows."""
    best, run = None, []
    for j, x in enumerate([*values, None]):
        if x is not None:
            run.append(j)
            continue
        if len(run) >= 3:
            hi, suffix = run[-1], {}
            for i in reversed(run):
                suffix[i] = hi
                if values[i] >= values[hi]:
                    hi = i
            left = run[0]
            for i in run[1:-1]:
                right = suffix[i]
                base = min(values[left], values[right])
                if base > EPS and base - values[i] > EPS:
                    loss = 1-values[i]/base
                    if best is None or loss > best["fraction"]:
                        best = {"indices": [left, i, right], "fraction": loss}
                if values[i] >= values[left]:
                    left = i
        run = []
    if best:
        best["fraction"] = round(best["fraction"], 5)
    return best


def profile(points, rows, closed=False, opposite=None):
    """Rows are root-to-tip and consistently oriented. No endpoint pairing by position."""
    require(len(rows) >= 3 and len({len(row) for row in rows}) == 1 and
            len(rows[0]) >= (3 if closed else 2), "unequal or missing rows")
    width = len(rows[0])
    if closed:
        require(type(opposite) is int and 0 < opposite < width, "mark the across-column of a ring")
    else:
        require(opposite is None, "use the two outer rails of an open strip")
        opposite = width-1
    require(all(type(i) is int and 0 <= i < len(points) for row in rows for i in row), "invalid point")
    sections = [[points[i] for i in row] for row in rows]
    require(all(len(p) == 3 and all(map(math.isfinite, p)) for row in sections for p in row), "invalid XYZ")
    centers = [tuple(sum(v)/width for v in zip(*row)) for row in sections]
    steps = [sub(b, a) for a, b in zip(centers, centers[1:])]
    dirs = [unit(v) for v in steps]
    tangents = [dirs[0]] + [unit(tuple(x+y for x, y in zip(a, b)))
                            for a, b in zip(dirs, dirs[1:])] + [dirs[-1]]
    result, directions, lengths = [], [], []
    for i, (row, t) in enumerate(zip(sections, tangents)):
        chord = project(sub(row[opposite], row[0]), t)
        d = unit(chord)
        heights = [dot(sub(v, row[0]), cross(t, d)) for v in row]
        lengths.append(math.hypot(*chord))
        directions.append(d)
        entry = dict(row=i, chord_mm=round(lengths[-1], 4),
                     rise_mm=round(max(heights)-min(heights), 4),
                     step_mm=None, twist_deg=None, turn_deg=None, rail_turn_deg=None)
        if i:
            entry.update(step_mm=round(math.hypot(*steps[i-1]), 4),
                         twist_deg=round(twist(tangents[i-1], t, directions[i-1], d), 3))
        if 0 < i < len(rows)-1:
            turns = [angle(unit(sub(b, a)), unit(sub(c, b)))
                     for a, b, c in zip(sections[i-1], row, sections[i+1])]
            entry.update(turn_deg=round(angle(dirs[i-1], dirs[i]), 3),
                         rail_turn_deg=[round(turns[j], 3) for j in (0, opposite)],
                         max_turn_deg=round(max(turns), 3), column=turns.index(max(turns)))
        result.append(entry)
    return dict(rows=result, narrow=bottleneck(lengths), closed=closed)


def section(points, triangles, z):
    """Cut triangles by original undirected edge IDs. Never bridge different components."""
    require(type(z) in (int, float) and math.isfinite(z), "invalid cut")
    graph, xy = defaultdict(set), {}
    def unresolved(why):
        return {"z_mm": z, "state": why, "span_y_mm": None, "span_x_mm": None}
    for face in triangles:
        require(len(face) == len(set(face)) == 3 and
                all(type(i) is int and 0 <= i < len(points) for i in face), "triangle indices")
        delta = {i: points[i][2]-z for i in face}
        if min(delta.values()) > EPS or max(delta.values()) < -EPS:
            continue
        hits = set()
        for a, b in edges(face):
            da, db = delta[a], delta[b]
            if abs(da) <= EPS and abs(db) <= EPS:
                return unresolved("coplanar_edge")
            if min(abs(da), abs(db)) <= EPS:
                i = a if abs(da) <= EPS else b
                hits.add((i, i))
                xy[i, i] = points[i][:2]
            elif (da < 0) != (db < 0):
                hits.add((a, b))
                xy[a, b] = tuple(x + da/(da-db)*(y-x) for x, y in zip(points[a][:2], points[b][:2]))
        if len(hits) == 2:
            a, b = hits
            if b in graph[a]:
                return unresolved("duplicate_cut")
            graph[a].add(b)
            graph[b].add(a)
    if not graph:
        return unresolved("missing")
    if any(len(v) > 2 for v in graph.values()):
        return unresolved("branch")
    remaining, count = set(graph), 0
    while remaining:
        stack = [remaining.pop()]
        count += 1
        while stack:
            added = graph[stack.pop()] & remaining
            stack.extend(added)
            remaining.difference_update(added)
    if count != 1:
        return dict(unresolved("multiple"), pieces=count)
    x, y = zip(*(xy[v] for v in graph))
    return dict(z_mm=z, state="single", closed=all(len(s) == 2 for s in graph.values()),
                span_x_mm=round(max(x)-min(x), 4), span_y_mm=round(max(y)-min(y), 4))
