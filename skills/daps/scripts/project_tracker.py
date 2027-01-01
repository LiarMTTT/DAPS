"""DAPS project tracking. Local evidence only, independent of TW and art applications.

Adapted from TavernWeave's progress-math and project-board-core.
The smallest useful unit here is one action on one part. Production depends on
deliverables, review depends on evidence. A changed screenshot is not a mesh edit.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from graphlib import TopologicalSorter, CycleError
from hashlib import sha256
import json
from math import floor, isfinite
import re

from daps_names import FIT_TASKS, owner as canonical_skill
from project_store import fingerprint, relative_name

SCHEMA = "daps.project.1"
GATES = {"technical": "技术检查", "visual": "外观", "motion": "动作",
         "reopen": "重开", "target": "目标端", "creator": "创作者确认"}
STATES = {"new": "新反馈", "confirmed": "已确认", "fixing": "返修中",
          "retest": "待复测", "closed": "已复测关闭", "wont-fix": "暂不处理",
          "recorded": "已记录", "adopted": "采纳意向", "parked": "暂存", "rejected": "不采纳"}
BUG_STEPS = {"new": {"confirmed", "wont-fix"},
             "confirmed": {"fixing", "retest", "wont-fix"},
             "fixing": {"retest", "wont-fix"}, "retest": {"closed", "fixing", "wont-fix"},
             "wont-fix": {"confirmed", "fixing"}, "closed": {"confirmed", "retest"}}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True,
                      allow_nan=False, separators=(",", ":")).encode("utf8")
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=""):
    require(isinstance(obj, dict), "预期 JSON 对象")
    needed = set(required.split())
    missing, extra = needed - obj.keys(), obj.keys() - needed - set(optional.split())
    require(not missing, "缺少字段 " + ", ".join(sorted(missing)))
    require(not extra, "无法识别的字段 " + ", ".join(sorted(extra)))


def text(value, name, empty=False):
    require(isinstance(value, str) and (empty or value.strip()), f"{name} 需要文字")
    require(not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", value),
            f"{name} 包含无效字符")
    return value


def identifier(value):
    require(re.fullmatch(r"[\w][\w.-]*", text(value, "编号")), "编号仅用文字、数字、下划线、点和连字符")
    return value


def strings(values, name):
    require(isinstance(values, list), f"{name} 应是列表")
    for value in values:
        text(value, name)
    require(len(set(values)) == len(values), f"{name} 不可重复")
    return values


def names(values):
    paths = [relative_name(v) for v in strings(values, "项目相对路径")]
    require(len(paths) == len({s.casefold() for s in paths}), "同一文件不能重复登记")
    return paths


class Files:
    """One read per distinct asset per snapshot, even when many actions share it."""
    def __init__(self, root):
        self.root, self.cache = root, {}

    def read(self, path):
        if path not in self.cache:
            try:
                self.cache[path] = fingerprint(self.root, path)
            except (ValueError, OSError):
                self.cache[path] = None
        return self.cache[path]

    def bind(self, paths):
        hashes = {p: self.read(p) for p in names(paths)}
        for path, value in hashes.items():
            require(value, "文件缺失、越界或读取失败　" + path)
        return hashes

    def changed(self, saved):
        return [p for p, value in saved.items() if not value or self.read(p) != value]

    def recheck(self):
        check = Files(self.root)
        for path, value in self.cache.items():
            require(check.read(path) == value, "操作期间文件发生变化，请重新查看　" + path)


def item_spec(row, skills):
    fields(row, "id track part action skill gates", "weight inputs depends_on scope fit_target")
    identifier(row["id"])
    for key in ("track", "part", "action", "skill"):
        text(row[key], key)
    row = dict(row,skill=canonical_skill(row["skill"]))
    require(row["skill"] in skills, "未知专项　" + row["skill"])
    if "fit_target" in row:
        require(row["skill"] == "daps-base-mesh-fitting" and row["fit_target"] in ("head", "body")
                and row["action"] not in ("base-register", "base-check")
                and FIT_TASKS.get(row["action"]) in (None, row["fit_target"]), "拟合事项只能指定一个相符的部位")
    gates = strings(row["gates"], "验收要求")
    require(set(gates) <= GATES.keys(), "验收项可选 " + "、".join(GATES))
    if "creator" not in gates:
        gates = gates + ["creator"]
    weight = row.get("weight", 1)
    require(type(weight) in (int, float) and 0 < weight <= 1_000_000 and isfinite(weight),
            "相对权重须为不超过 1000000 的正数")
    scope = row.get("scope", "current")
    require(scope in ("current", "parked"), "范围必须为 current 或 parked")
    return dict(row, scope=scope, weight=weight, gates=gates,
                inputs=names(row.get("inputs", [])),
                depends_on=strings(row.get("depends_on", []), "上游事项"))


def ordered(rows):
    table = {row["id"]: row for row in rows}
    require(len(table) == len(rows) > 0, "事项必须存在，编号不可重复")
    graph = {}
    for key, row in table.items():
        graph[key] = row["depends_on"]
        for dep in graph[key]:
            require(dep in table, f"{key} 的上游不存在　{dep}")
            require(row["scope"] != "current" or table[dep]["scope"] == "current",
                    f"{key} 依赖尚未纳入范围的项目　{dep}")
    try:
        return [table[key] for key in TopologicalSorter(graph).static_order()]
    except CycleError as exc:
        raise ValueError("事项存在循环依赖　" + " → ".join(exc.args[1])) from exc


def handoff(value, files):
    fields(value, "current next_step", "notes source rollback")
    result = {k: text(value.get(k, ""), k, k not in ("current", "next_step"))
              for k in ("current", "next_step", "notes", "source", "rollback")}
    if not result["source"] and (files.root/"NEXT.md").is_file():
        result["source"] = "NEXT.md"
    if result["source"]:
        result["source"] = relative_name(result["source"])
        result["source_sha256"] = files.bind([result["source"]])[result["source"]]
    return result


def initialize(plan, files, skills):
    fields(plan, "schema project items handoff", "scope_basis")
    require(plan["schema"] == "daps.project.plan.1", "需要 daps.project.plan.1 项目计划")
    project = plan["project"]
    fields(project, "id title version")
    identifier(project["id"])
    for key in ("title", "version"):
        text(project[key], key)
    require(isinstance(plan["items"], list), "事项应为列表")
    specs = [item_spec(row, skills) for row in plan["items"]]
    ordered(specs)
    return dict(schema=SCHEMA, project=project, revision=1, items=specs,
                scope_basis=text(plan.get("scope_basis", ""), "范围依据", True).strip(),
                handoff=handoff(plan["handoff"], files), work={}, reviews={},
                feedback=[], history=[dict(revision=1, at=now(), op="init", plan_sha256=digest(plan))])


def validate_saved(state, skills):
    require(state.get("schema") == SCHEMA, "项目记录格式不符")
    checksum = state.get("checksum")
    require(checksum and checksum == digest({k:v for k,v in state.items() if k != "checksum"}),
            "项目记录与保存时不一致，请核对原始记录或恢复已有副本")
    require(state["history"][-1]["revision"] == state["revision"], "项目修订号与历史不一致")
    ordered([item_spec(row, skills) for row in state["items"]])


def _percent(part, total):
    if part >= total:
        return 100
    return min(99.9, floor(1000 * part / total + 1e-9) / 10)


def aggregate(rows, confirmed):
    current = [r for r in rows if r["scope"] == "current"]
    total = sum(r["weight"] for r in current)
    counts = {key:sum(bool(r[key]) for r in current) for key in ("made", "accepted", "stale", "blocked")}
    for key in ("made", "accepted"):
        done = sum(r["weight"] for r in current if r[key])
        counts[key+"_percent"] = _percent(done, total) if confirmed and total else None
    return dict(counts, total=len(current), parked=len(rows)-len(current))


def feedback_view(state, files):
    reports, blockers = [], {}
    for r in state["feedback"]:
        display = deepcopy(r)
        last = display["history"][-1]
        state_key = display["state"]
        previously_confirmed = any(step["state"] == "confirmed" for step in display["history"])
        if state_key == "closed" and (files.changed(last["proof"]) or any(
                state["work"].get(k, {}).get("stamp") != stamp
                for k, stamp in last.get("tested", {}).items())):
            state_key = "retest"
            display["label"] = "复测所用版本已变，需重新核对"
            display["state"] = state_key
        else:
            display["label"] = STATES[state_key]
        display["blocking_requested"] = r["blocking"]
        display["blocking"] = bool(r["blocking"] and previously_confirmed and state_key != "closed")
        if display["blocking"]:
            for key in r["item_ids"]:
                blockers.setdefault(key, []).append(r["id"])
        reports.append(display)
    return reports, blockers


def summarize(state, files):
    reports, blockers = feedback_view(state, files)
    rows, warnings = {}, []
    info = dict(state["handoff"])
    source_hash = info.pop("source_sha256", None)
    if not source_hash and (files.root/"NEXT.md").is_file():
        warnings.append("出现新的 NEXT.md，请先核对续接来源。")
        info.update(current="上次续接记录待核对", next_step="先重读 NEXT.md", notes="", rollback="")
    if source_hash and files.read(info["source"]) != source_hash:
        warnings.append("续接来源已改变或缺失，先重读 " + info["source"] + "，旧摘要暂缓采用。")
        info.update(current="上次续接记录待核对", next_step="先重读 " + info["source"], notes="", rollback="")
    confirmed = bool(state["scope_basis"])
    if not confirmed:
        warnings.append("本轮范围尚未确认，仅展示事项与证据，暂不计算百分比。")
    for spec in ordered(state["items"]):
        key = spec["id"]
        work = state["work"].get(key)
        issues = []
        deps = {}
        for parent in spec["depends_on"]:
            if not rows[parent]["made"]:
                issues.append("上游制作待核对　" + parent)
            else:
                deps[parent] = state["work"][parent]["stamp"]
                if work and work["upstream"].get(parent) != deps[parent]:
                    issues.append("上游交付版本变化　" + parent)
        if work:
            for label, records in [("输入", work["inputs"]), ("制作证据", work["files"])]:
                issues.extend(f"{label}已变更或缺失　{p}" for p in files.changed(records))
        else:
            issues.extend("缺少输入　"+p for p in spec["inputs"] if not files.read(p))
        made = bool(work and not issues)
        stale = bool(work and not made)
        needs = blockers.get(key, [])
        gates = []
        for kind in spec["gates"]:
            saved = state["reviews"].get(key, {}).get(kind)
            gate = dict(kind=kind, label=GATES[kind], status="pending", evidence=[], note="", by="")
            if saved:
                changed = files.changed(saved["proof"])
                invalid = bool(changed or not made or saved["stamp"] != work["stamp"])
                gate.update(status="stale" if invalid else saved["status"], note=saved["note"],
                            by=saved["by"], evidence=list(saved["proof"]))
                issues.extend(GATES[kind]+"证据已变更或缺失　"+p for p in changed)
                stale |= invalid
            gates.append(gate)
        # The creator decision was given against a particular set of checks.
        if needs or any(g["kind"] != "creator" and g["status"] != "passed" for g in gates):
            for g in gates:
                if g["kind"] == "creator" and g["status"] == "passed":
                    g["status"] = "stale"
        failed = any(g["status"] == "failed" for g in gates)
        blocked = bool(needs or failed)
        if needs:
            issues.append("尚有阻断返修　" + "、".join(needs))
        for g in gates:
            if g["status"]=="failed":
                issues.append(g["label"]+"未通过　"+g["note"])
        accepted = made and not blocked and all(g["status"] == "passed" for g in gates)
        # Old project files have no specialist result. Preserve their status and never infer approval.
        receipt = work.get("receipt", {}) if work else {}
        recheck = receipt.get("recheck") if receipt.get("host") == "pcme" else None
        if recheck and made and not accepted and recheck["state"] != "review":
            follow = {
                "reselect_or_review": "截面不完整或包含多片，复选目标并核对截面",
                "inspect_before_continuing": "仍有网格异常，对照源件和候选定位",
                "scope_required": "重新指定目标与保护区",
                "target_unchanged": "目标未检出位移，核对预期操作",
                "protected_motion": "保护区检出位移，复查范围与候选",
                "mapping_required": "补充改网前后的点号映射",
                "scale_unknown": "核实原件比例后复测",
                "no_complete_triangle": "选区没有完整三角面，复查测量范围",
            }.get(recheck["state"], "核对专项复查结果")
            issues.append("PCME " + recheck["task"] + "　" + follow)
        if recheck and receipt.get("stage_verified") is False:
            issues.append("PCME 旧回执没有阶段信息，阶段未经核实")
        label = ("暂存" if spec["scope"] == "parked" else "需复测" if stale else
                 "返修中" if blocked else "已验收" if accepted else "待验收" if made else
                 "待上游" if issues else "待制作")
        rows[key] = dict(spec, made=made, accepted=accepted, stale=stale, blocked=blocked,
                         state=label, blockers=needs, evidence=list(work["files"]) if work else [],
                         issues=issues, gates=gates, work_note=work["note"] if work else "",
                         receipt_status=receipt.get("status"))
        if recheck:
            rows[key]["pcme_recheck"] = dict(recheck)
            if "stage_verified" in receipt:
                rows[key]["pcme_recheck"].update(stage=receipt.get("stage"), stage_verified=receipt["stage_verified"])
    display = [rows[x["id"]] for x in state["items"]]
    groups = dict.fromkeys(r["track"] for r in display)
    tracks = [dict(track=t, **aggregate([r for r in display if r["track"] == t], confirmed)) for t in groups]
    return dict(schema="daps.project.snapshot.1", project=state["project"], revision=state["revision"],
                captured_at=now(), scope_basis=state["scope_basis"], handoff=info, warnings=warnings,
                progress=aggregate(display, confirmed), tracks=tracks, items=display,
                feedback=reports, signoff=None)


def _delivery(state, row, rows, event, files, handback, skills=None):
    fields(event, "op item", "evidence receipt note")
    previous = state["work"].get(row["id"])
    is_fit = canonical_skill(row["skill"]) == "daps-base-mesh-fitting"
    if is_fit:
        if row["action"] in ("base-register", "base-check"):
            require("receipt" not in event, "登记和只读检查不能接收拟合候选")
        else:
            require("receipt" in event, "拟合交付必须附带保护区实测回执，不能只交截图")
    inputs = files.bind(row["inputs"])
    proof = files.bind(event.get("evidence", []))
    receipt = {}
    if "receipt" in event:
        from project_receipts import collect_receipt
        receipt = collect_receipt(files.root, event["receipt"], canonical_skill(row["skill"]), handback)
        if receipt.get("host") == "pcme":
            declared = [k for k in inputs if k.lower().endswith(".pcme")]
            require(not declared or relative_name(event["receipt"]["source"]) in declared, "交回原工程不属于本事项输入")
            if not isinstance(skills, dict) or any(row["action"] in tasks for tasks in skills.values()):
                require(row["action"] == receipt["task"], "PCME 编辑工序与事项不一致")
        if is_fit:
            target = receipt["fit_target"]
            last = (previous or {}).get("receipt", {}).get("fit_target")
            require(target == row.get("fit_target", FIT_TASKS.get(row["action"]) or target)
                    and last in (None, target), "新回执与原拟合部位不符，换部位请另列事项")
        require(receipt["status"] in ("needs_visual_review", "needs_playback_review",
                                      "recommendation_only", "pass"),
                "本次交回仅为待查计划、证据不足或失败记录，不能登记为已制作。请登记意见或返修")
        require(files.bind(list(receipt["files"])) == receipt["files"], "交回附件已变更")
        proof.update(receipt["files"])
    require(proof, "登记制作需要交付物或已核实的专项交回")
    deps = {}
    for key in row["depends_on"]:
        require(rows[key]["made"], "先核对上游交付　"+key)
        deps[key] = state["work"][key]["stamp"]
    work = dict(inputs=inputs, files=proof, upstream=deps)
    work["stamp"] = digest(work)
    require(not previous or previous["stamp"] != work["stamp"], "该版本已登记，无需重复提交")
    if receipt:
        work["receipt"] = dict(event["receipt"], status=receipt["status"])
        if receipt.get("host") == "pcme":
            work["receipt"].update(host="pcme", task=receipt["task"], stage=receipt["stage"],
                                   stage_verified=receipt["stage_verified"], recheck=receipt["recheck"])
        if is_fit:
            work["receipt"]["fit_target"] = receipt["fit_target"]
    work["note"] = text(event.get("note", ""), "制作说明", True)
    state["work"][row["id"]] = work
    state["reviews"].pop(row["id"], None)
    return work


def _review(state, item, event, files, confirmation):
    fields(event, "op item kind status note by evidence", "confirmation")
    key, kind = item["id"], event["kind"]
    require(item["made"], "交付物未登记或已变更，请先核对制作版本")
    require(kind in [g["kind"] for g in item["gates"]], "此事项未声明该验收要求")
    require(event["status"] in ("passed", "failed"), "检查结果应为 passed 或 failed")
    evidence = files.bind(event["evidence"])
    require(evidence, "检查必须有可复核的项目内文件")
    review = dict(proof=evidence, stamp=state["work"][key]["stamp"],
                  note=text(event["note"], "检查结论"), by=text(event["by"], "核验人或工具"),
                  status=event["status"])
    records = state["reviews"].setdefault(key, {})
    if kind == "creator" and review["status"] == "passed":
        require(state["scope_basis"], "先确认本次制作范围")
        require(confirmation and confirmation == text(event.get("confirmation"), "创作者确认依据"),
                "创作者通过需要独立传入与本次明确确认一致的 --confirmation")
        require(not item["blockers"], "仍有阻断返修，不能登记创作者通过")
        require(all(g["status"] == "passed" for g in item["gates"] if g["kind"] != "creator"),
                "尚有未核对或未通过的验收项")
        review["confirmation"] = confirmation
    elif kind != "creator":
        # A changed review cannot silently reuse an earlier creator decision.
        records.pop("creator", None)
    records[kind] = review
    return review


def _feedback(state, event, rows, files):
    key = identifier(event["id"])
    by_id = {r["id"]:r for r in state["feedback"]}
    proof = {}
    if event["op"] == "feedback":
        fields(event, "op id type text", "item_ids blocking state note")
        require(key not in by_id, "反馈编号已存在")
        kind = event["type"]
        require(kind in ("idea", "bug", "review"), "反馈类型为 idea、bug 或 review")
        ids = strings(event.get("item_ids", []), "反馈涉及的事项")
        require(set(ids) <= rows.keys(), "反馈包含未知事项")
        blocking = event.get("blocking", False)
        require(type(blocking) is bool and (not blocking or (kind=="bug" and ids)),
                "阻断问题须为明确关联事项的 bug")
        status = event.get("state", "recorded" if kind == "review" else "new")
        valid = {"bug":("new", "confirmed"), "idea":("new",), "review":("recorded",)}
        require(status in valid[kind], "新反馈状态不符")
        note = text(event.get("note",""), "反馈说明", True)
        record = dict(id=key, item_ids=ids, type=kind, text=text(event["text"], "反馈原话"),
                      blocking=blocking, history=[])
        state["feedback"].append(record)
    else:
        fields(event, "op id state note", "evidence item_ids blocking")
        require(key in by_id, "找不到反馈编号")
        record, status = by_id[key], event["state"]
        note = text(event["note"], "处理理由")
        old = record["state"]
        if "blocking" in event or "item_ids" in event:
            require(record["type"]=="bug" and old=="new" and status=="confirmed",
                    "首次核实问题时才可补充受影响事项和阻断范围")
            ids = strings(event.get("item_ids", record["item_ids"]), "反馈涉及的事项")
            blocking = event.get("blocking", record["blocking"])
            require(set(ids) <= rows.keys() and type(blocking) is bool and (not blocking or ids),
                    "请核对问题涉及的事项和阻断范围")
            record.update(item_ids=ids, blocking=blocking)
        if record["type"] == "bug":
            require(status in BUG_STEPS[old], "返修状态顺序不符。关闭前须先进入待复测")
            if status=="fixing":
                require(any(s["state"]=="confirmed" for s in record["history"]), "请先核实问题")
        else:
            require(record["type"] == "idea" and status in ("parked", "adopted", "rejected")
                    and status != old, "评审原话只记录，想法可暂存、采纳或拒绝")
        proof = files.bind(event.get("evidence", []))
        if status == "closed":
            require(proof, "关闭返修需要本版复测证据")
            require(all(rows[x]["made"] for x in record["item_ids"]), "先复核关联事项的最新交付版本")
    if record["blocking"] and status in ("confirmed", "fixing", "retest"):
        for item in record["item_ids"]:
            state["reviews"].get(item, {}).pop("creator", None)
    record["state"] = status
    step = dict(at=now(), state=status, label=STATES[status], note=note, evidence=list(proof), proof=proof)
    step.update(item_ids=record["item_ids"][:], blocking=record["blocking"])
    if status == "closed":
        step["tested"] = {k:state["work"][k]["stamp"] for k in record["item_ids"]}
    record["history"].append(step)
    return dict(id=key, state=status)


def _scope(state, event, confirmation, skills):
    fields(event, "op current basis", "add")
    basis = text(event["basis"], "调整范围的依据")
    require(confirmation == basis, "确认或调整范围须独立传入一致的 --confirmation")
    extra = event.get("add", [])
    require(isinstance(extra, list), "新增事项应是列表")
    state["items"].extend(item_spec(row, skills) for row in extra)
    include = strings(event["current"], "本次范围")
    require(set(include) <= {r["id"] for r in state["items"]}, "本次范围含未登记事项")
    for r in state["items"]:
        r["scope"] = "current" if r["id"] in include else "parked"
    ordered(state["items"])
    state["scope_basis"] = basis
    return dict(current=include, basis=basis)


def apply_changes(original, change, files, skills, handback, confirmation=None):
    """Validate the entire operation list in memory. Only the CLI commits it."""
    fields(change, "schema project_id revision operations")
    require(change["schema"]=="daps.project.change.1" and change["project_id"]==original["project"]["id"],
            "变更单与当前项目不符")
    require(type(change["revision"]) is int and change["revision"] == original["revision"],
            "项目版本冲突，请重新查看本轮状态再登记")
    require(isinstance(change["operations"], list) and change["operations"], "变更单为空")
    state = deepcopy(original)
    state.pop("checksum", None)
    state["revision"] += 1
    for event in change["operations"]:
        require(isinstance(event, dict), "单项变更必须是 JSON 对象")
        op = event.get("op")
        rows = {r["id"]:r for r in summarize(state, files)["items"]}
        if op in ("work", "check"):
            key = event.get("item")
            require(key in rows, "事项编号无效")
            require(rows[key]["scope"] == "current", "暂存项尚未纳入本轮范围")
            if op == "work":
                result = _delivery(state, rows[key], rows, event, files, handback, skills)
            else:
                result = _review(state, rows[key], event, files, confirmation)
        elif op in ("feedback", "transition"):
            result = _feedback(state, event, rows, files)
        elif op == "handoff":
            fields(event, "op handoff")
            update = event["handoff"]
            require(isinstance(update, dict), "续接记录应为 JSON 对象")
            result = state["handoff"] = handoff(
                {"source":state["handoff"]["source"], **update}, files)
        elif op == "scope":
            result = _scope(state, event, confirmation, skills)
        else:
            raise ValueError("未知操作，请选择 work、check、feedback、transition、handoff 或 scope")
        state["history"].append(dict(revision=state["revision"], at=now(), op=op,
                                     request=deepcopy(event), result=deepcopy(result)))
    return state


def resume_text(view):
    p, info = view["progress"], view["handoff"]
    def percent(v):
        return "暂不计算" if v is None else f"{v:g}%"
    lines = [f"{view['project']['title']} · {view['project']['version']} · 第 {view['revision']} 次记录",
             f"制作 {p['made']}/{p['total']} 项（{percent(p['made_percent'])}）　"
             f"验收 {p['accepted']}/{p['total']} 项（{percent(p['accepted_percent'])}）　暂存 {p['parked']} 项"]
    lines += ["注意　"+s for s in view["warnings"]]
    if any(i["weight"]!=1 and i["scope"]=="current" for i in view["items"]):
        lines.append("百分比按已定权重计算，分数列出实际项数。")
    for key, name in [("source","续接来源"), ("current","当前"), ("next_step","下一步"),
                      ("rollback","可退回"), ("notes","补充")]:
        if info[key]:
            lines.append(name+"　"+info[key])
    current = [r for r in view["items"] if r["scope"]=="current" and not r["accepted"]]
    for r in sorted(current, key=lambda x: (not x["blocked"], not x["stale"])):
        pending = [g["label"] for g in r["gates"] if g["status"]!="passed"]
        reasons = r["issues"] or (["待核对 "+"、".join(pending)] if r["made"] else ["尚无有效交付记录"])
        lines.append(f"- [{r['id']}] {r['part']} / {r['action']} · {r['state']}　"+"。".join(reasons))
    for r in view["feedback"]:
        if r["type"]=="bug" and (r["blocking"] or r["state"] not in ("closed","wont-fix")):
            lines.append(f"反馈 {r['id']} · {r['label']}　{r['text']}")
    if not current and p["total"]:
        lines.append("本轮登记项均满足各自要求。整件交付仍由创作者决定。")
    return "\n".join(lines)
