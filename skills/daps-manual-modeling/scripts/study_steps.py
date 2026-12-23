"""Extract a small, provenance-labelled passage from an existing local caseStudy.
Read only. Does not fetch a video or infer operations from frames."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def select(payload, selectors):
    data = payload["caseStudy"]
    steps = data["steps"]
    index = {s["id"]: i for i, s in enumerate(steps)}
    if not steps or len(index) != len(steps):
        raise ValueError("empty or ambiguous step index")
    if not selectors:
        return {"chapters": [{k: x[k] for k in ("id", "title", "time")} for x in data["chapters"]]}
    wanted = set()
    for value in selectors:
        if re.fullmatch(r"C\d+", value):
            indices = {i for i, s in enumerate(steps) if s["chapter"] == value}
        elif re.fullmatch(r"V\d+(?:-V\d+)?", value):
            endpoints = value.split("-")
            if not all(k in index for k in endpoints):
                raise ValueError("unavailable id: " + value)
            indices = set(range(index[endpoints[0]], index[endpoints[-1]]+1))
        else:
            raise ValueError("expected a chapter, step or inclusive step range")
        if not indices:
            raise ValueError("missing chapter or inverted step range: " + value)
        wanted.update(indices)
    result = []
    for i in sorted(wanted):
        step = steps[i]
        if not step["observed"].strip() or step["start"] >= step["end"]:
            raise ValueError("missing observation or reversed time")
        result.append({"id": step["id"], "time": step["time"], "title": step["title"],
                       "recorded_visual": step["observed"], "suggested_operation": step["operation"],
                       "inspect": step["check"], "recover": step["repair"], "link": step.get("url")})
    return {"steps": result}


def main():
    # Redirected Windows pipes can default to a local code page. Keep the
    # source captions and punctuation intact in PowerShell and saved output.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("selectors", nargs="*", help="C04 V048 V051-V054")
    args = parser.parse_args()
    raw = args.index.read_bytes()
    src = json.loads(raw.decode("utf-8-sig"))
    out = {"sha256": sha256(raw).hexdigest(), "video": src["caseStudy"].get("videoId"),
           "evidence": "已有画面记录。建议操作是复做方法，不能据此断言作者的按键或所有中间步骤。",
           **select(src, args.selectors)}
    print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
