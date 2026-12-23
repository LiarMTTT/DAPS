"""Read-only validation of a same-project, single-factor DAPS TA comparison."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import zlib


FIXED = ("geometry", "pose", "camera", "render", "color")
FACTORS = ("material", "shader", "light", "tracing", "backdrop", "composite")
OPTIONS = ("TA01", "TA02", "TA03", "TA04")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact(item, fields, label):
    require(isinstance(item, dict), f"{label} 应为对象")
    diff = set(item) ^ set(fields)
    require(not diff, f"{label} 缺失或多余字段 {sorted(diff)}")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"字段重复 {key}")
        result[key] = value
    return result


def recorded(value):
    if isinstance(value, list):
        return bool(value) and all(recorded(v) for v in value)
    if isinstance(value, dict):
        return bool(value) and all(k.strip() and recorded(v) for k, v in value.items())
    if isinstance(value, str):
        return bool(value.strip())
    return isinstance(value, int) or (isinstance(value, float) and math.isfinite(value))


def file_info(root, descriptor, *, png=False):
    exact(descriptor, ("file", "sha256"), "文件记录")
    name, digest = descriptor["file"], descriptor["sha256"]
    require(isinstance(name, str) and name.strip() and not re.search(r'[:\\\x00]', name)
            and all(part not in ("", ".", "..") for part in name.split("/")),
            "文件名应为根目录内的相对路径，使用正斜线")
    require(isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest), f"{name} 缺少 SHA-256")
    path = root / name
    require(path.resolve(strict=True) == path and root in path.parents and path.is_file(),
            f"{name} 应为根目录内的普通文件，不允许路径重定向")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        header = stream.read(33)
        require(header, f"{name} 是空文件")
        h.update(header)
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    require(h.hexdigest() == digest, f"{name} 摘要不符")
    if not png:
        return path, None
    require(len(header) == 33 and header[:16] == b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
            and zlib.crc32(header[12:29]) == int.from_bytes(header[29:], "big"),
            f"{name} 无有效 PNG 头")
    size = struct.unpack(">II", header[16:24])
    require(all(0 < n < 2**31 for n in size), f"{name} 图像尺寸异常")
    return path, size


def check(manifest, root=None):
    path = Path(manifest)
    base = (Path(root) if root is not None else path.parent).resolve(strict=True)
    require(base.is_dir(), "根目录无效")
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    exact(data, ("schema", "option", "factor", "project", "inputs", "before", "after"), "清单")
    require(data["schema"] == "daps.ta.pair.1" and data["option"] in OPTIONS, "方案或清单版本无效")
    factor = data["factor"]
    require(factor in FACTORS, "不支持的单项对照")
    require(isinstance(data["inputs"], list), "inputs 应为数组")
    a, b = data["before"], data["after"]
    for name, side in (("before", a), ("after", b)):
        exact(side, ("image", "settings"), name)
        exact(side["settings"], FIXED + FACTORS, name + ".settings")
        for key, value in side["settings"].items():
            require(recorded(value), f"{name}.{key} 缺少实际值")
    changes = [key for key in FIXED + FACTORS if
               json.dumps(a["settings"][key], sort_keys=True) != json.dumps(b["settings"][key], sort_keys=True)]
    require(changes == [factor], f"预期仅改变 {factor}，清单记录的变化为 {changes}")

    def identity(file):
        st = file.stat()
        return st.st_dev, st.st_ino

    files = set()
    for descriptor in [data["project"], *data["inputs"]]:
        file, _ = file_info(base, descriptor)
        key = identity(file)
        require(key not in files, f"文件重复 {file.name}")
        files.add(key)
    left, size = file_info(base, a["image"], png=True)
    right, other_size = file_info(base, b["image"], png=True)
    outputs = {identity(left), identity(right)}
    require(len(outputs) == 2 and files.isdisjoint(outputs), "对照图须独立于彼此和输入文件")
    require(size == other_size, f"PNG 尺寸不同 {size} / {other_size}")
    same = a["image"]["sha256"] == b["image"]["sha256"]
    return dict(schema="daps.ta.check.1", option=data["option"], factor=factor, size=size,
                checked_files=len(files) + 2, project_sha256=data["project"]["sha256"],
                status="identical_bytes" if same else "records_consistent",
                scope="清单所列文件、PNG 头与声明的参数。未回读场景、解码像素或验证运行端。",
                visual=None, signoff=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="同源对照清单 JSON")
    parser.add_argument("--root", type=Path, help="文件根目录，默认使用清单所在目录")
    args = parser.parse_args()
    try:
        result = check(args.manifest, args.root)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps(dict(status="invalid", error=str(exc), visual=None, signoff=None),
                         ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
