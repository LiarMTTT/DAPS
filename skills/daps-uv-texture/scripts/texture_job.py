"""Local handoff for daps.paint.1. Verify evidence without generating or editing pixels."""
import argparse
import hashlib
import json
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def signature(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False, separators=(",", ":")).encode()).hexdigest()


def png(path, size, mask=False):
    from PIL import Image
    with path.open("rb") as f:
        head = f.read(26)
    require(len(head) == 26 and head[24] == 8, "expected an 8-bit PNG")
    with Image.open(path) as im:
        require(im.format == "PNG" and im.size == (size, size) and im.n_frames == 1,
                "expected one PNG at the current atlas size")
        if mask:
            require(im.mode == "L" and "transparency" not in im.info,
                    "use an opaque grayscale edit mask, white = editable")
            hist = im.histogram()
            require(hist[0] and hist[255] and not sum(hist[1:255]), "mask must have protected and editable pixels only")
        else:
            require(im.mode in ("RGB", "RGBA") and "transparency" not in im.info, "expected RGB or RGBA")
        im.load()
        return im.copy()


def inspect(folder):
    t = read(folder/"template.json")
    a = read(folder/"audit.json")
    require(t["schema"] == "daps.paint.1" and a["status"] == t["status"] == "needs_visual_review",
            "no eligible audit")
    require(t["audit_sha256"] == sha(folder/"audit.json") and not any(a["blocking"].values())
            and t["blocking"] == a["blocking"], "audit changed or blocked")
    require(t["candidate_sha256"] == sha(folder/"candidate.blend"), "candidate changed")
    for key in ("uv_sha256", "geometry", "layer", "size", "padding", "token"):
        require(t[key] == a[key], f"mismatched {key}")
    require(t["reopened"]["layer"] == t["layer"] and t["reopened"]["size"] == t["size"] and
            t["reopened"]["color_space"] == "sRGB" and t["reopened"]["path"] == "//direction.png" and
            t["reopened"]["sha256"] == t["maps"]["direction.png"], "reopen evidence does not match")
    for name in ("direction.png", "wire.png", "islands.png", "mask.png"):
        require(sha(folder/name) == t["maps"][name], f"{name} changed")
        png(folder/name, t["size"])
    faces = [f for group in a["islands"] for f in group["faces"]]
    require(faces and len(a["islands"]) == a["island_count"] == t["islands"] and
            sorted(faces) == list(range(len(faces))), "incomplete or overlapping face ownership")
    pixels = a["island_pixels"]
    coverage = png(folder/"mask.png", t["size"])
    require(len(pixels) == t["islands"] and all(type(v) is int and v > 0 for v in pixels)
            and coverage.mode == "RGBA" and coverage.getchannel("A").histogram()[255] == sum(pixels),
            "island coverage mismatch")
    source = t["source_sha256"] or t["candidate_sha256"]
    mapping = None
    if t["mapping_sha256"]:
        require(t["mapping_sha256"] == sha(folder/"mapping.json"), "mapping changed")
        mapping = read(folder/"mapping.json")
        ids = mapping["faces"]
        require(mapping["base_token"] and len(ids) == len(set(ids)) == len(faces)
                and all(type(k) is int and k >= 0 for k in ids), "bad mapping")
    warnings = {name: len(rows) for name, rows in (
        ("branches", a["cut_graph"]["branches"]), ("slits", a["inner_slits"]),
        ("uncut_marks", a["marked_continuous"]), ("unmarked_cuts", a["unmarked_cuts"]),
        ("single_face_islands", [i for i in a["islands"] if len(i["faces"]) == 1 and len(faces) > 1])
    ) if rows}
    return dict(schema="daps.texture.atlas.1", source=source, part=t["part"], layer=t["layer"],
                size=t["size"], padding=t["padding"], faces=len(faces), islands=t["islands"],
                template=sha(folder/"template.json"), candidate=t["candidate_sha256"],
                uv=t["uv_sha256"], geometry=t["geometry"], mapping=t["mapping_sha256"],
                base=mapping["base_token"] if mapping else None, warnings=warnings,
                scope="patch" if mapping else "atlas", covered_pixels=sum(pixels),
                stretch_p50_p95_max=a["stretch_p50_p95_max"],
                worst_source_faces=[mapping["faces"][f] if mapping else f for f in a["worst_stretch_faces"]],
                status="needs_visual_review")


def prepare(folder, *, reference, brief, review, original=None, mask=None):
    atlas = inspect(folder)
    require(reference.is_file() and reference.stat().st_size > 0 and brief.strip(),
            "supply a reference and painting brief")
    require(review["template"] == atlas["template"] and review["layer"] == atlas["layer"] and
            review.get("scope") == atlas["scope"] and review.get("orientation", "").strip()
            and review.get("seams", "").strip(), "need current scope, orientation and seam observations")
    require(isinstance(review.get("exceptions", {}), dict)
            and set(review.get("exceptions", {})) == set(atlas["warnings"]) and
            all(isinstance(v, str) and v.strip() for v in review.get("exceptions", {}).values()),
            "review each flagged seam or island before painting")
    require((original is None) == (mask is None), "repair needs both original and edit mask")
    require(sha(reference) not in read(folder/"template.json")["maps"].values(),
            "diagnostic map is not a style reference")
    job = dict(schema="daps.texture.job.1", atlas=atlas, mode="repair" if mask else "new",
               channel="base_color", color_space="sRGB", review=review, brief=brief.strip(),
               reference_sha256=sha(reference), original_sha256=None, edit_mask_sha256=None)
    if mask:
        png(original, atlas["size"])
        require(sha(original) not in read(folder/"template.json")["maps"].values(),
                "supply the original base color, not a diagnostic map")
        png(mask, atlas["size"], mask=True)
        job.update(original_sha256=sha(original), edit_mask_sha256=sha(mask))
    job["job_id"] = signature(job)
    return job


def check(folder, job, result, *, reference, original=None, mask=None, bound=None):
    from PIL import ImageChops
    job = dict(job)
    key = job.pop("job_id")
    require(key == signature(job) and job["schema"] == "daps.texture.job.1", "job changed")
    current = prepare(folder, reference=reference, brief=job["brief"], review=job["review"],
                      original=original, mask=mask)
    require(key == current["job_id"], "different source, reference, template, mask or original")
    n = current["atlas"]["size"]
    image = png(result, n)
    digest = sha(result)
    require(digest != current["reference_sha256"], "unchanged reference returned")
    coverage = png(folder/"mask.png", n).getchannel("A")
    require(image.mode == "RGB" or ImageChops.multiply(image.getchannel("A"), coverage).getbbox(),
            "empty atlas on UV islands")
    rgb = image.convert("RGB")
    if not original:
        require(any(ImageChops.multiply(ImageChops.invert(c), coverage).getbbox() for c in rgb.split()),
                "blank white canvas on UV islands")
    for name in ("direction.png", "wire.png", "islands.png", "mask.png"):
        require(ImageChops.difference(rgb, png(folder/name, n).convert("RGB")).getbbox(),
                "diagnostic map returned as base color")
    changed = None
    if original:
        old = png(original, n)
        require(old.mode == image.mode and old.info.get("icc_profile") == image.info.get("icc_profile"),
                "repair changed channels or color profile")
        delta = ImageChops.difference(old, image)
        protected = ImageChops.invert(png(mask, n, mask=True))
        require(any(channel.getbbox() for channel in delta.split()), "repair did not change pixels")
        require(all(not ImageChops.multiply(channel, protected).getbbox() for channel in delta.split()),
                "protected pixels changed (including alpha)")
        any_delta = delta.getchannel(0)
        for plane in delta.split()[1:]:
            any_delta = ImageChops.lighter(any_delta, plane)
        total = n*n - any_delta.histogram()[0]
        inside = n*n - ImageChops.multiply(any_delta, coverage).histogram()[0]
        changed = dict(total=total, on_islands=inside, outside_islands=total-inside)
    evidence = dict(job_id=key, image_sha256=digest, status="needs_reprojection_and_review",
                    changed_pixels=changed, protected_pixels="unchanged" if original else "not_applicable",
                    signoff=None)
    if bound:
        desc = read(bound/"report.json")
        reopened, atlas = desc["reopened"], current["atlas"]
        require(desc["status"] == "needs_visual_review" and desc["template_sha256"] == atlas["template"]
                and desc["uv_sha256"] == atlas["uv"] and desc["mapping_sha256"] == atlas["mapping"]
                and desc["source_sha256"] == read(folder/"template.json")["source_sha256"]
                and desc["paint_blend_sha256"] == sha(bound/"paint.blend")
                and desc["layer"] == reopened["layer"] == atlas["layer"]
                and desc["size"] == reopened["size"] == n and desc["padding"] == atlas["padding"]
                and reopened["color_space"] == "sRGB" and reopened["path"] == "//basecolor.png"
                and reopened["sha256"] == sha(bound/"basecolor.png") == digest,
                "bound copy does not match the verified job")
        if atlas["mapping"]:
            require(sha(bound/"mapping.json") == atlas["mapping"], "bound mapping changed")
        evidence.update(status="needs_visual_review", blend_sha256=desc["paint_blend_sha256"])
    return evidence


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for action in ("inspect", "prepare", "check"):
        q = sub.add_parser(action)
        q.add_argument("folder", type=Path)
        if action != "inspect":
            q.add_argument("--reference", type=Path, required=True)
            q.add_argument("--original", type=Path)
            q.add_argument("--mask", type=Path)
        if action == "prepare":
            q.add_argument("--review", type=Path, required=True)
            q.add_argument("--brief", required=True)
        if action == "check":
            q.add_argument("--job", type=Path, required=True)
            q.add_argument("--result", type=Path, required=True)
            q.add_argument("--bound", type=Path, help="uv_console bind output after Blender reopen")
        q.add_argument("--out", type=Path)
    args = p.parse_args()
    try:
        if args.action == "inspect":
            data = inspect(args.folder)
        elif args.action == "prepare":
            data = prepare(args.folder, reference=args.reference, brief=args.brief,
                           review=read(args.review), original=args.original, mask=args.mask)
        else:
            data = check(args.folder, read(args.job), args.result, reference=args.reference,
                         original=args.original, mask=args.mask, bound=args.bound)
        output = json.dumps(data, ensure_ascii=False, indent=2)
        if args.out:
            with args.out.open("x", encoding="utf8") as fp:
                fp.write(output+"\n")
        else:
            print(output)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, ImportError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
