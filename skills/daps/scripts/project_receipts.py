"""Collect project-local fingerprints for an existing, checked DAPS handback."""

from __future__ import annotations

import json
from pathlib import Path, PureWindowsPath

from project_store import evidence_path, fingerprint


SCHEMA_CHILD = {
    "daps.identity-fit.1": "daps-base-mesh-fitting",
    "daps.stature-fit.1": "daps-base-mesh-fitting",
    "daps.base-fit.1": "daps-base-mesh-fitting",
    "daps.assessment.1": "daps-mesh-assessment",
    "daps.topology.1": "daps-topology-optimization",
    "daps.keys.1": "daps-topology-optimization",
    "daps.pose-pair.1": "daps-topology-optimization",
    "daps.rig.1": "daps-rigging",
    "daps.motion.1": "daps-animation",
    "daps.follow.1": "daps-physics-tuning",
    "daps.physics.1": "daps-physics-tuning",
    "daps.live2d.runtime.1": "daps-live2d",
    "daps.uv.build.1": "daps-uv-texture",
    "daps.uv.verify.1": "daps-uv-texture",
    "daps.uv.dynamic.1": "daps-uv-texture",
    "daps.mesh.result.1": "daps-mesh-repair",
}


def _parts(rel: str) -> list[str]:
    """Reject traversal before joining a report-relative attachment path."""
    if not isinstance(rel, str) or not rel or rel != rel.strip():
        raise ValueError("附件路径必须是非空的相对文件路径")
    win = PureWindowsPath(rel)
    parts = rel.replace("\\", "/").split("/")
    if win.drive or win.root or any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"附件路径包含盘符、绝对路径或目录穿越：{rel}")
    return parts


def _relative(root: Path, base: Path, rel: str) -> str:
    target = base.joinpath(*_parts(rel))
    try:
        return target.relative_to(root).as_posix()
    except ValueError as exc:
        raise ValueError(f"附件位于项目目录之外：{rel}") from exc


def collect_receipt(root: Path, spec: dict, skill: str, handback: callable) -> dict:
    """Call the DAPS bus, then return only its status and checked file hashes.

    A failing or blocked status remains a check result, never an acceptance.
    """
    if not isinstance(spec, dict) or not {"report", "source"} <= spec.keys() or not spec.keys() <= {"report", "source", "candidate"}:
        raise ValueError("回执声明必须恰好包含 report、source，且只能再含可选 candidate")
    if not callable(handback):
        raise ValueError("handback 必须是可调用的既有总线函数")
    root = Path(root).resolve(strict=True)
    paths = {name: evidence_path(root, value) for name, value in spec.items()}
    report, source = paths["report"], paths["source"]
    candidate = paths.get("candidate")
    try:
        data = json.loads(report.read_text(encoding="utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("DAPS 报告不是有效 JSON") from exc
    owner = SCHEMA_CHILD.get(data.get("schema")) if isinstance(data, dict) else None
    if isinstance(data, dict) and data.get("schema") == "daps.pcme.edit.1":
        from daps_pcme import EDITS, EVIDENCE, RECHECK, can_edit
        owner = EDITS.get(data.get("task"))
        if not owner or owner != data.get("child") or candidate is None:
            raise ValueError("PCME 编辑需要匹配的专项、原件和候选副本")
    if not owner or owner != skill:
        raise ValueError("报告 schema 与声明的专项技能不符")
    if data.get("signoff", "missing") is not None:
        raise ValueError("报告 signoff 必须为空；适配器不能代签收")

    expected: dict[str, str | None] = {path.relative_to(root).as_posix(): None for path in paths.values()}

    def add(base: Path, rel: str, digest: str | None) -> None:
        name = _relative(root, base, rel)
        evidence_path(root, name)
        if digest is not None and (not isinstance(digest, str) or len(digest) != 64):
            raise ValueError(f"附件 SHA-256 不合法：{rel}")
        if name in expected and expected[name] not in (None, digest) and digest is not None:
            raise ValueError(f"同一附件存在冲突的 SHA-256：{rel}")
        expected[name] = digest or expected.get(name)

    schema = data["schema"]
    if schema == "daps.live2d.runtime.1":
        if "baseline" in data or "reopened" in data:
            raise ValueError("运行包对照报告还包含基线或重开模型；当前回执只支持单个当前模型")
        model = data.get("model")
        rows = model.get("files") if isinstance(model, dict) else None
        if not isinstance(rows, list) or not rows:
            raise ValueError("Live2D 运行报告缺少 files 清单")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Live2D 运行包的 files 条目不合法")
            add(source.parent, row.get("path"), row.get("sha256"))
    else:
        files = data.get("files")
        if not isinstance(files, dict) or (not files and schema != "daps.uv.verify.1"):
            raise ValueError("报告缺少附件清单")
        for rel, digest in files.items():
            add(report.parent, rel, digest)
        if schema == "daps.base-fit.1":
            scope = data.get("fit_scope")
            if not isinstance(scope, dict) or scope.get("mode") != "body_study" or not scope.get("build_sha256"):
                raise ValueError("无头身体建样缺少保存前的保护记录")
            add(report.parent, "scope.build.json", scope["build_sha256"])
        if schema == "daps.uv.dynamic.1":
            if candidate is None:
                raise ValueError("动态材质对照必须提供 candidate")
            delivery = data.get("delivery")
            if delivery is not None and not isinstance(delivery, dict):
                raise ValueError("导出回读清单格式不正确")
            for entries in (data.get("external_images"), delivery.get("files") if delivery is not None else {}):
                if not isinstance(entries, dict):
                    raise ValueError("动态材质报告缺少附件清单")
                for rel, digest in entries.items():
                    add(candidate.parent, rel, digest)
        if schema == "daps.uv.verify.1":
            images = data.get("external_images")
            if not isinstance(images, dict):
                raise ValueError("UV 核对报告缺少 external_images 清单")
            for rel, digest in images.items():
                add(source.parent, rel, digest)

    if candidate is not None:
        declared = (data.get("candidate_sha256") if schema in ("daps.pcme.edit.1", "daps.keys.1", "daps.base-fit.1", "daps.identity-fit.1", "daps.stature-fit.1", "daps.pose-pair.1", "daps.rig.1",
                                                            "daps.motion.1", "daps.follow.1", "daps.physics.1", "daps.uv.dynamic.1") else
                    data.get("files", {}).get("candidate.blend") if schema in ("daps.topology.1", "daps.mesh.result.1") else
                    data.get("files", {}).get("model.blend") if schema == "daps.uv.build.1" else None)
        candidate_rel = candidate.relative_to(root).as_posix()
        if declared is None or fingerprint(root, candidate_rel) != declared:
            raise ValueError("候选文件与报告声明不符")
        expected[candidate_rel] = declared
    elif schema in ("daps.base-fit.1","daps.identity-fit.1","daps.stature-fit.1"):
        raise ValueError("素体拟合必须提供 candidate")
    elif schema == "daps.keys.1":
        raise ValueError("形态键对照必须提供 candidate")
    elif schema in ("daps.pose-pair.1", "daps.rig.1", "daps.motion.1", "daps.follow.1", "daps.physics.1", "daps.uv.dynamic.1"):
        raise ValueError("动作、物理、绑定和动态 UV 检查必须提供 candidate")

    before = {rel: fingerprint(root, rel) for rel in expected}
    for rel, digest in expected.items():
        if digest is not None and before[rel] != digest:
            raise ValueError(f"报告附件缺失或已变化：{rel}")
    receipt = handback(report, source, candidate)
    if not isinstance(receipt, dict) or receipt.get("child") != skill or receipt.get("signoff", "missing") is not None:
        raise ValueError("总线交回的专项技能或 signoff 与声明不符")
    status = receipt.get("status", receipt.get("state"))
    if not isinstance(status, str) or not status:
        raise ValueError("总线交回结果缺少非空状态")
    after = {rel: fingerprint(root, rel) for rel in sorted(expected)}
    if after != before:
        raise ValueError("总线核对期间证据文件发生变化")
    result = {"files": after, "status": status, "child": skill}
    if schema == "daps.pcme.edit.1":
        if (receipt.get("schema") != schema or receipt.get("task") != data.get("task")
                or receipt.get("stage") != data.get("stage")
                or receipt.get("stage_verified") is not ("stage" in data)
                or ("stage" in data and not can_edit(data["task"], data["stage"]))
                or receipt.get("host") != "pcme" or not receipt.get("replayed")
                or receipt.get("input_sha256") != after[source.relative_to(root).as_posix()]
                or receipt.get("candidate_sha256") != after[candidate.relative_to(root).as_posix()]
                or receipt.get("checked_report_sha256") != after[report.relative_to(root).as_posix()]):
            raise ValueError("PCME 交回与本事项的原件、候选或回执不符")
        # Keep the verified specialist outcome in the work item. Do not trust project-supplied verdicts.
        mode = RECHECK[receipt["task"]]
        check = receipt.get("recheck")
        if (not isinstance(check, dict) or check.get("task") != mode or check.get("scope") != "verified_history"
                or check.get("signoff", False) is not None or check.get("writes_mesh") is not False
                or not isinstance(check.get("state"), str) or not check["state"]):
            raise ValueError("PCME 专项复查与已重放工序不符")
        result.update(host="pcme", task=receipt["task"], stage=receipt.get("stage"),
                      stage_verified=receipt["stage_verified"],
                      recheck=dict(task=mode, state=check["state"],
                                   remaining=receipt.get("remaining", EVIDENCE[mode][1])))
    if skill == "daps-base-mesh-fitting":
        from daps_names import FIT_REPORTS
        if not receipt.get("fit_target") or receipt["fit_target"] != FIT_REPORTS.get(schema):
            raise ValueError("拟合交回没有核实本轮目标")
        result["fit_target"] = receipt["fit_target"]
    return result
