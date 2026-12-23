"""Command-line entry for project status, resume, feedback and static review."""
import json
from pathlib import Path

from project_store import root_path, read_state, write_state
from project_tracker import (
    Files, apply_changes, digest, initialize, require, resume_text, summarize, validate_saved,
)


MODES = {
    "init": "从制作计划开始，不覆盖已存在的记录",
    "status": "只读查看当前状态与受影响事项",
    "resume": "显示中文续接摘要",
    "board": "导出 DAPS 离线制作台，查看工序、依赖、验收与返修原话",
    "apply": "按原修订号登记交付、检查、反馈或续接",
}


def capabilities():
    """Discover bundled commands without opening any user project."""
    board_present = Path(__file__).with_name("project_view.py").is_file()
    return {
        "commands": [key for key in MODES if key != "board" or board_present],
        "board": dict(available=board_present, command="project board", format="html",
                      offline=True, writes_project=False),
    }


def register(commands):
    group = commands.add_parser("project", help="项目续接、离线制作台与返修记录")
    modes = group.add_subparsers(dest="mode", required=True)
    for key in capabilities()["commands"]:
        label = MODES[key]
        cmd = modes.add_parser(key, help=label, description=label)
        cmd.add_argument("--root", required=True, type=Path, help="现有项目根目录")
        if key in ("init","apply"):
            cmd.add_argument("--plan" if key=="init" else "--change",
                             dest="document", type=Path, required=True, help="本地 JSON 文件")
            cmd.add_argument("--preview", action="store_true", help="仅预览，不保存")
            cmd.add_argument("--expect", help="只接受与预览时一致的状态和文件版本")
        if key=="apply":
            cmd.add_argument("--confirmation", help="登记明确的创作者确认或范围变更时，另传同一依据")
        if key=="board":
            cmd.add_argument("--out", type=Path, required=True, help="另存为新的 .html 快照，不覆盖旧版或写回项目记录")


def _unique(pairs):
    data = {}
    for k, value in pairs:
        require(k not in data, "JSON 字段重复　" + k)
        data[k] = value
    return data


def _save_board(root, out, snapshot):
    from project_view import render_board
    require(out.suffix.lower()==".html", "画板请指定新的 .html 文件")
    require(not out.is_symlink() and not out.exists(), "画板已存在，请指定新文件名")
    require(not out.resolve().is_relative_to((root/".daps").resolve()), "画板请另存于项目状态目录之外")
    page = render_board(snapshot)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(page)
    return dict(output=str(out), revision=snapshot["revision"], read_only=True,
                captured_at=snapshot["captured_at"], signoff=None)


def run(options, skills, handback):
    mode = options["mode"]
    root = root_path(options["root"])
    files = Files(root)
    original = None
    if mode != "init":
        original = read_state(root)
        validate_saved(original, skills)
    if mode in ("status", "resume", "board"):
        view = summarize(original, files)
        if mode == "resume":
            return resume_text(view)
        if mode == "board":
            return _save_board(root, options["out"], view)
        return view

    payload = json.loads(options["document"].read_text("utf-8-sig"), object_pairs_hook=_unique)
    if mode == "init":
        require(not (root/".daps/project.json").exists(), "项目记录已经存在，请使用 resume 续接")
        state = initialize(payload, files, skills)
        before = {}
    else:
        before = {r["id"]:r for r in summarize(original, files)["items"]}
        state = apply_changes(original, payload, files, skills, handback, options.get("confirmation"))
    view = summarize(state, files)
    changed = [r["id"] for r in view["items"] if before.get(r["id"]) != r]
    check = digest({"base":original and original["checksum"], "request":payload,
                    "files":files.cache, "handoff":state["handoff"]})
    if options.get("expect") is not None:
        require(check == options["expect"], "预览已过期，来源、记录或证据变化，请重新核对")
    receipt = dict(saved=False, revision=state["revision"], preview_sha256=check, changed_items=changed,
                   progress=view["progress"], feedback_count=len(state["feedback"]), warnings=view["warnings"],
                   handoff=view["handoff"], signoff=None)
    if options["preview"]:
        return dict(receipt, snapshot=view)
    files.recheck()
    state["checksum"] = digest(state)
    write_state(root, state, state["revision"] - 1)
    return dict(receipt, saved=True, state=".daps/project.json")
