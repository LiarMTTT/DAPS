"""Resolve a constant gravity reference or audit an existing live-bone trace. No scene writes."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

PRESET = Path(__file__).resolve().parents[1] / "references" / "natural-gravity.json"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def vector(up, metres_per_unit=1.0):
    """Positive up axis, expressed in host distance units per square second."""
    spec = json.loads(PRESET.read_text(encoding="utf-8"))
    need(spec == dict(schema="daps.gravity.1", id="natural", space="world", unit="m/s^2",
                      magnitude=9.81, direction="negative_up", time_varying=False,
                      reference_only=True, replace_existing=False), "Invalid natural gravity reference")
    need(up in ("Y", "Z"), "Specify the host's positive up axis Y or Z")
    need(finite(metres_per_unit) and metres_per_unit > 0, "Invalid solver unit")
    g = spec["magnitude"] / metres_per_unit
    need(math.isfinite(g), "Invalid gravity scale")
    return [-g if axis == up else 0.0 for axis in "XYZ"]


def names(values, what, unique=True):
    need(isinstance(values, (list, tuple)) and all(isinstance(k, str) and k.strip() for k in values),
         "Expected a list of stable IDs for " + what)
    if unique:
        need(len(values) == len(set(values)), "Duplicate ID in " + what)
    return set(values)


def audit(data):
    """Compare independent source, solver participation and evaluated output IDs at each observation."""
    need(data["schema"] == "daps.live-bones.1", "Unknown observation format")
    expected = names(data["expected"], "original manifest")
    need(expected, "Empty original dynamic bone manifest")
    primary = names(data["primary"], "primary action")
    unweighted = names(data["unweighted"], "no visible influence")
    need(unweighted <= expected, "Unknown unweighted ID")
    up = data["up"]
    scale = data["metres_per_unit"]
    target = vector(up, scale)
    first, last = data["range"]
    need(type(first) is int and type(last) is int and first < last, "Expected a continuous interval")
    rows = data["samples"]
    need(isinstance(rows, list) and len(rows) == last - first + 1, "Incomplete interval")
    issues = {}

    def flag(key, f, ids=()):
        item = issues.setdefault(key, dict(first=f, last=f, frames=0, ids=set()))
        item["last"] = f
        item["frames"] += 1
        item["ids"].update(ids)

    previous = None
    peak_g_error = 0.0
    for f, row in enumerate(rows, first):
        need(type(row["frame"]) is int and row["frame"] == f, "Missing, repeated or out-of-order observation")
        step = row["solver_step"]
        need(type(step) is int and step >= 0, "Expected a nonnegative solver step counter")
        if previous is not None and step <= previous:
            flag("solver_not_advancing", f)
        previous = step
        g = row["gravity"]
        need(isinstance(g, (list, tuple)) and len(g) == 3 and all(finite(v) for v in g), "Invalid gravity")
        error = math.dist(g, target) * scale
        need(math.isfinite(error), "Invalid gravity error")
        peak_g_error = max(peak_g_error, error)
        if error > 1e-5:  # allow float32 transport of 9.81, never retune the host
            flag("gravity_mismatch", f)
        for field in ("solving", "written"):
            ids = names(row[field], field, unique=False)
            repeats = {k for k, n in Counter(row[field]).items() if n > 1}
            for reason, subset in (("missing", expected - ids), ("extra", ids - expected), ("duplicate", repeats)):
                if subset:
                    flag(field + "_" + reason, f, subset)
        overridden = names(row["overridden"], "overrides")
        if overridden:
            flag("overridden", f, overridden)
    for item in issues.values():
        item["ids"] = sorted(item["ids"])
    overlap = sorted(primary & expected)
    return dict(status="needs_review" if issues or overlap else "coverage_observed",
                signoff=None, samples=len(rows), expected=len(expected), unweighted=sorted(unweighted),
                primary_overlap=overlap, peak_gravity_error_m_s2=peak_g_error, issues=issues,
                response="inspect_relative_motion_and_settling", visual="unrated")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--up", choices=["Y", "Z"], help="Output a reference vector only")
    mode.add_argument("--audit", type=Path, help="Read a daps.live-bones.1 JSON observation")
    parser.add_argument("--metres-per-unit", type=float)
    args = parser.parse_args()
    try:
        if args.audit is not None:
            if args.metres_per_unit is not None:
                parser.error("Audit reads units from the observation")
            result = audit(json.loads(args.audit.read_text(encoding="utf-8")))
        else:
            unit = 1.0 if args.metres_per_unit is None else args.metres_per_unit
            result = dict(preset="natural", space="world", up=args.up, metres_per_unit=unit,
                          gravity=vector(args.up, unit), reference_only=True)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
