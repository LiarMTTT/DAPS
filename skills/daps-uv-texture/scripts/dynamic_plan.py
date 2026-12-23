"""Prepare a read-only dynamic UV comparison using independent PNG decoding."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from dynamic_contract import need, validate_plan
from dynamic_delivery import digest, load


def rgb_index(paths):
    from PIL import Image

    atlas = {}
    for path in paths:
        code = digest(path)
        with Image.open(path) as image:
            need(image.format == "PNG" and image.mode in ("RGB", "RGBA") and image.n_frames == 1,
                 "supply the original RGB/RGBA PNGs")
            if image.mode == "RGBA":
                need(image.getchannel("A").getextrema() == (255, 255), "transparency requires another workflow")
            atlas[code] = hashlib.sha256(image.convert("RGB").tobytes()).hexdigest()
        need(digest(path) == code, "texture changed during decoding")
    return atlas


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("source", "candidate", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--images", nargs="+", type=Path, required=True)
    parser.add_argument("--object", required=True)
    parser.add_argument("--range", type=int, nargs=2, required=True, metavar=("START", "END"))
    parser.add_argument("--regions", type=Path, help="Optional object of region names to frozen triangle indices")
    parser.add_argument("--weight-vertices", type=Path, help="Explicit list of permitted vertex indices (default none)")
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--mip-levels", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    opt = parser.parse_args()
    source, candidate = opt.source.resolve(strict=True), opt.candidate.resolve(strict=True)
    need(not source.samefile(candidate) and source.suffix.lower() == candidate.suffix.lower() == ".blend",
         "independent Blender files required")
    dest = opt.out.absolute()
    need(not dest.exists() and dest.resolve() == dest and dest.parent.is_dir(), "choose a new local file")
    plan = dict(schema="daps.uv.dynamic.plan.1", input_sha256=digest(source), candidate_sha256=digest(candidate),
                object=opt.object, range=opt.range, steps=opt.steps, mip_levels=opt.mip_levels,
                regions=load(opt.regions) if opt.regions else {},
                weight_vertices=load(opt.weight_vertices) if opt.weight_vertices else [],
                rgb_sha256=rgb_index(opt.images), signoff=None)
    validate_plan(plan)
    with dest.open("x", encoding="utf8", newline="\n") as f:
        json.dump(plan, f, ensure_ascii=False, allow_nan=False, indent=2)
        f.write("\n")
    print(f"Review plan: {len(plan['rgb_sha256'])} PNGs, {len(plan['weight_vertices'])} permitted weight vertices")


if __name__ == "__main__":
    main()
