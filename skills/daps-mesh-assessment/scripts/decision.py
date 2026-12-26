"""Intake recommendations for one declared use and one immutable input snapshot."""
from math import isfinite

ROUTES = {
    "inspect":"补齐依据再判断", "pilot":"先做一次局部对照", "keep":"保留现状继续使用",
    "repair":"修复已定位的问题", "binding":"先修绑定与驱动", "local":"局部重拓扑",
    "part":"重建受影响部件", "retopo":"保留造型，按范围重铺网格",
    "rebuild":"停止修补，建议重新起模", "pause":"暂停投入，先调整目标或预算",
    "split":"分部件保留和处理",
}
TASKS = {
    "inspect":"先核实用途、目标镜头和缺失的动作证据。",
    "pilot":"选最影响交付的一处。在同一镜头和动作下试一小块，记录实际耗时、误差和下游损失。",
    "keep":"保留本版。只按本次覆盖的用途继续，导出和目标端另验。",
    "repair":"按问题所在层局部修正。网格缺陷交给 daps-mesh-repair，材质与贴图交给 daps-uv-texture。",
    "binding":"先关掉叠加驱动，单独验证权重、关节轴、形态键和蒙版，定位后再考虑动网格。",
    "local":"保留两侧接口和已认可的外形。用 daps-topology-optimization 规划局部试样，变形区手工重布并复测。",
    "part":"保留其余部件与外形参考，由 daps-general-modeling 在副本重建该部件，核对接合处。",
    "retopo":"按委托范围在高模表面重铺底模并保留细节。全身先统筹主环和密度，连续皮面的留片焊接共边，重排两侧过渡带，复测全身与动作。局部返修锁定外界并接回原接口。",
    "rebuild":"暂停原网格的修补，保留可用素材。由创作者决定是否重启。重启时先核对设定与可复用的素材，再用低密灰模验证轮廓和最难的动作。",
    "pause":"保留当前工程与证据。不再重复生成，先缩小交付范围或重新核算可承受的投入。",
    "split":"按下面的部件建议分别处理。只复查改动处和与它相接的区域。",
}
RESULTS = {"ok":"可用", "repair":"局部缺陷", "binding":"绑定或驱动问题",
           "flow":"走线妨碍动作或维护", "shape":"造型不符", "unknown":"待核实"}
COSTS = {"repair":"继续修补", "retopo":"保形重铺", "rebuild":"重新起模"}
PURPOSES = {"unknown":"用途待定", "still":"静帧展示", "realtime":"实时运行",
            "animation":"变形动画", "editable":"可编辑交付"}
def need(ok, message):
    if not ok:
        raise ValueError(message)

def nonempty(s):
    return isinstance(s,str) and bool(s.strip())

def strings(x):
    return isinstance(x,list) and all(nonempty(s) for s in x) and len(set(x))==len(x)

def number(x):
    return type(x) in (int,float) and isfinite(x) and x >= 0

def estimate(brief):
    """Only compare forward time for the very same scope, including validation."""
    raw=brief.get("hours",{})
    need(isinstance(raw,dict) and set(raw)<=COSTS.keys(), "hours 只能包含 repair、retopo、rebuild")
    result={}
    for route,row in raw.items():
        need(isinstance(row,dict) and set(row)=={"geometry","downstream","verification","basis"}
             and nonempty(row["basis"]), "估时需说明同一目标下的几何、下游、复测与依据")
        cols=[row[k] for k in ("geometry","downstream","verification")]
        for v in cols:
            need(isinstance(v,list) and len(v)==2 and all(number(x) for x in v)
                 and v[0]<=v[1], "工时范围应为有限非负的 [下限, 上限]")
        total=[sum(p) for p in zip(*cols)]
        need(all(number(x) for x in total) and total[1]>0,"估时合计无效")
        result[route]={"range":total,"basis":row["basis"]}
    return result

def decide(metrics,brief):
    """Never grants permission to edit. Measurements alone only prioritize inspection."""
    need(isinstance(brief,dict),"需要 JSON 工单")
    fields={"input_sha256","purpose","target","motions","motion_targets","regions","scope","exclude",
            "checks","preserve","hours","hour_limit","triangle_budget","motion_areas","topology_scope"}
    need(not set(brief)-fields, "工单字段无法识别 "+str(sorted(set(brief)-fields)))
    need(brief.get('input_sha256')==metrics['input_sha256'],"工单与工程版本不一致")
    purpose=brief.get("purpose","unknown")
    target=brief.get("target","")
    motions=brief.get("motions",[])
    need(purpose in PURPOSES and isinstance(target,str) and strings(motions),"核对用途、目标与动作清单")
    rows=metrics['objects']
    names={r["object"] for r in rows}
    need(len(names)==len(rows)>0,"必须选择明确的网格")
    motion_targets=brief.get("motion_targets",{})
    need(isinstance(motion_targets,dict) and set(motion_targets)<=set(motions)
         and all(targets and strings(targets) and set(targets)<=names for targets in motion_targets.values()),
         "动作范围必须指向已登记的动作和所选对象")
    scope=brief.get("scope","selection")
    topo=brief.get("topology_scope")
    need(topo in (None,"local","full"),"topology_scope 只接受 local 或 full")
    areas=brief.get("motion_areas",{})
    need(isinstance(areas,dict) and set(areas)<=set(motions) and all(
        isinstance(mapping,dict) and mapping and set(mapping)<=set(motion_targets.get(m,names))
        and all(strings(v) and v for v in mapping.values()) for m,mapping in areas.items()),
        "motion_areas 按动作、对象、必查部位列表填写")
    excluded=brief.get("exclude",{})
    need(scope in ("selection","asset") and isinstance(excluded,dict)
         and all(nonempty(s) for s in excluded.values()),"资产范围和排除理由无效")
    hidden=set(metrics["scene_meshes"])-names
    need(set(excluded)<=hidden,"排除项与当前未选对象不符")
    if scope=="asset":
        need(hidden==set(excluded),"整件建议需要逐一说明场景中未纳入的网格")
    preserve=brief.get("preserve",[])
    need(strings(preserve),"保留项请用不重复的文字列表")
    estimates=estimate(brief)
    limit=brief.get("hour_limit")
    budget=brief.get("triangle_budget")
    need(limit is None or number(limit),"工时上限无效")
    need(budget is None or type(budget) is int and budget>0,"三角预算需要正整数")
    checks=brief.get("checks",[])
    need(isinstance(checks,list),"checks 要用列表")
    known=set()
    for c in checks:
        need(isinstance(c,dict) and set(c)=={"object","area","test","result","extent","note"}
             and all(nonempty(v) for v in c.values()) and c["object"] in names and
             c["result"] in RESULTS and c["extent"] in ("zone","object"),"核验记录需有真实对象、区域、测试、结论、范围与依据")
        key=(c["object"],c["area"],c["test"])
        need(key not in known,"同部位同测试存在冲突或重复记录")
        known.add(key)
    evaluated=[r.get("evaluated") for r in rows]
    total=sum(e["triangles"] for e in evaluated) if all(evaluated) else None
    budget_state="unspecified" if budget is None else ("unknown" if total is None else
        "above" if total>budget else "within")
    pending=[]
    notes=[]
    if purpose=="unknown" or not target.strip():
        pending.append("明确用途、镜头距离或目标软件，再判断密度是否值得保留。")
    if purpose=="animation" and not motions:
        pending.append("列出必需的表情、关节或其他变形动作。")
    if budget_state=="above":
        notes.append("当前求值三角数超出所选对象的预算，先查修改器、隐藏件和导出结果。")
    if budget_state=="unknown":
        pending.append("缺少当前求值结果，不能判定是否符合预算。")
    components=[]
    conflicts=[]
    unresolved=[]
    for r in rows:
        name=r["object"]
        samples=[c for c in checks if c["object"]==name]
        critical=[c for c in samples if c["extent"]=="object"]
        broad={c["result"] for c in critical}
        results={c["result"] for c in samples}
        assigned=[m for m in motions if name in motion_targets.get(m,names)]
        missing=[]
        for m in assigned:
            observed=[c for c in samples if c["test"]==m and c["result"]!="unknown"]
            required=areas.get(m,{}).get(name,[])
            if required:
                missing.extend(m+" / "+area for area in required
                               if not any(c["area"]==area for c in observed))
            elif not any(c["extent"]=="object" for c in observed):
                missing.append(m)
        # Contradictory verdicts for the same whole-object test and
        # localized failures cannot support a final keep/rebuild verdict.
        positive={c["test"] for c in critical if c["result"]=="ok"}
        conflict=sorted(positive & {c["test"] for c in samples if c["result"] not in ("unknown","ok")})
        if conflict:
            conflicts.append(name)
        if missing or "unknown" in results:
            unresolved.append(name)
        concerns=[q for q in r["regions"] if q.get("flags") or q.get("intersections") or (q.get("density_ratio") or 0)>=3]
        concerns.sort(key=lambda q:(not any("key_" in f for f in q.get("flags",[])),
                                    q.get("source")=="hotspot",-(q.get("density_ratio") or 0)))
        issues=r.get("defects",{})
        flagged=sum(issues.values())>0
        reasons=[]
        if concerns:reasons.append(f"有 {len(concerns)} 个局部复核提示，可能重叠。先看 "+concerns[0]["name"]+"。")
        if flagged:reasons.append("发现需要排查的基础几何异常，不能仅按数量判定重做。")
        if r.get("warnings"):reasons.append("采集存在限制，详见原始读数。")
        if missing:reasons.append("还需复核动作　"+"、".join(missing))
        if conflict:reasons.append("整件可用记录与同一测试的局部异常冲突，先复查　"+"、".join(conflict))
        for c in samples:
            reasons.append("工单观察　"+c["area"]+" / "+c["test"]+" · "+RESULTS[c["result"]]+"。"+c["note"])
        if conflict:
            action="inspect"
        elif "flow" in results and "shape" in results and "shape" not in broad:
            action="inspect"
            reasons.append("先定位造型问题，明确需修正的高模区域，再评估其余布线。")
        elif "shape" in broad:
            action="part"
        elif "flow" in broad and topo=="local":
            action="inspect"
            reasons.append("问题超出局部委托，说明接口冲突和影响范围，不自行扩面。")
        elif "flow" in broad or ("flow" in results and topo=="full"):
            action="retopo"
        elif "shape" in results:
            action="part"
        elif "flow" in results:
            action="local"
        elif "binding" in results:
            action="binding"
        elif "repair" in results:
            action="repair"
        elif "unknown" in results or missing or flagged or r.get("warnings") or not r.get("evaluated"):
            action="pilot" if concerns or flagged else "inspect"
        elif "ok" in broad:
            action="keep"
        else:
            action="pilot" if concerns else "inspect"
        if action=="retopo" and (missing or "unknown" in results):
            reasons.append("保留重铺范围，动作证据有缺口，先核实再判断。")
            action="inspect"
        if topo=="full" and action=="pilot":
            action="inspect"
        if action=="keep":
            reasons.append("该对象的用途复核已有明确可用记录，密度与三角占比只作复查提示。")
        if not reasons:
            reasons.append("缺少覆盖该对象的使用证据，先对照实际镜头、线框与目标动作。")
        components.append(dict(object=name,action=action,reasons=reasons,
             whole_shape="shape" in broad and not conflict,whole_flow="flow" in broad and not conflict,
             required_motions=assigned,missing=missing,focus=[q["name"] for q in concerns[:5]],next=TASKS[action]))

    actions={p["action"] for p in components}
    all_shape=all(p["whole_shape"] for p in components)
    systemic=all(p["whole_flow"] or p["whole_shape"] for p in components)
    comparable=set(estimates)==set(COSTS)
    money= {k:x["range"] for k,x in estimates.items()}
    if estimates and not comparable:
        notes.append("三条路线的未来工时尚不齐全，不据此判断重做更省时。")
    if comparable:
        notes.append("只计算从当前版本到同一交付目标的剩余人时，已消耗的时间和 token 不参与。")
    next_action=next(iter(actions)) if len(actions)==1 else "split"
    if scope=="asset" and systemic and "inspect" not in actions:
        if all_shape:
            next_action="rebuild"
            notes.append("本次资产范围内每个对象的主要造型均被实测判为不适用，单纯改走线无法纠正。")
        elif comparable and money["rebuild"][1]<min(money["repair"][0],money["retopo"][0]):
            next_action="rebuild"
            notes.append("问题覆盖全件，且从头做的工时上限仍低于修补和保形重铺的下限。")
        elif all(p["whole_flow"] and not p["whole_shape"] for p in components):
            next_action="retopo"
            notes.append("问题覆盖主要变形结构，按委托范围统筹主环、分区与动作。")
        if comparable and not all_shape and next_action!="rebuild" and topo!="full":
            notes.append("缺少重做一定更省时的证据。先用最难的变形区校准估时，勿扩大试修。")
    if topo:
        notes.append("全身重铺。逐处登记原问题、相邻带、留片接口与动作，局部试样只代表该处。" if topo=="full"
                     else "局部返修。保护选区外和邻层，核实接回边界。")
    if next_action=="keep" and budget_state=="above":
        next_action="inspect" if topo=="full" else "pilot"
    if next_action=="rebuild" and unresolved:
        next_action="inspect" if topo=="full" else "pilot"
        notes.append("仍有动作未核对或原因未查明，先复核决定去留的关键区域。")
    if limit is not None and comparable and min(x[0] for x in money.values())>limit and actions-{"inspect","pilot","keep"}:
        next_action="pause"
        notes.append("三条路线的最低剩余工时均超过当前上限。")
    elif limit is not None and next_action in ("retopo","rebuild") and next_action in money and money[next_action][0]>limit:
        next_action="pause"
        notes.append("建议路线的最低工时已超过预算，需重新约定范围。")
    if conflicts:
        pending.append("先核对以下对象的矛盾证据，再决定是否继续　"+"、".join(conflicts))
    if pending:
        next_action="inspect"
    if next_action in ("rebuild","pause"):
        notes.append("建议停止继续堆叠修改。原件不变，不删除资产，不自动开工。")
    if scope=="selection":
        notes.append("仅针对所选对象，不能推断整件资产应当放弃。")
    return dict(action=next_action,label=ROUTES[next_action],scope=scope,purpose=purpose,
        target=target,components=components,reasons=pending+notes,estimates=estimates,
        hour_limit=limit,triangle_budget=budget,triangles=total,budget_state=budget_state,
        preserve=preserve,next=("逐区复核原问题、相邻过渡带、全身接口和必测动作。保留未核实项，不能以局部结果代表全身。"
                                if topo=="full" and next_action=="inspect" else TASKS[next_action]),signoff=None)

def report_text(metrics,brief,result):
    def plain(x):
        return str(x).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('|',' / ').replace('\n',' ').replace('\r',' ').replace('[','［').replace(']','］')
    def val(x):
        return str(x) if x is not None else "未测"
    intro="整件资产" if result["scope"]=="asset" else "所选对象"
    lines=["# Mesh Assessment · 网格体评估 · "+result["label"],"",
           f"{intro}　/　{PURPOSES[result['purpose']]}　/　{plain(result['target']) or '目标待定'}",
           "",result["next"],""]
    lines.extend("- "+plain(s) for s in result["reasons"])
    if result["preserve"]:lines+=["","**保留项**　"+"、".join(map(plain,result["preserve"]))]
    if result['action'] in ('rebuild','pause','inspect','pilot'):
        lines+=["","## 部件诊断","",
                "下表与工单说明问题在哪里。是否投入按页首总建议判断，逐件记录不代表已经决定开工。",""]
    else:
        lines+=["","## 逐件去留",""]
    lines+=[f"自动读数来自 {plain(metrics['scene'])} 场景第 {metrics['frame']} 帧。动作表现和人时依据来自工单，未自动回放整段动画。",""]
    for c,row in zip(result["components"],metrics["objects"]):
        title="### "+plain(c["object"])
        if result["action"] in ("rebuild","pause","inspect","pilot"):
            if c["whole_shape"]:
                title+=" · 整体造型不符"
            elif c["whole_flow"]:
                title+=" · 主体走线妨碍使用"
        else:
            title+=" · "+ROUTES[c["action"]]
        base=row["base"]
        keys=row["shape_keys"]
        empty=[k["name"] for k in keys if k["empty"]]
        lines += [title,"",
            f"基础网格 {base['vertices']} 点，{base['faces']} 面，其中原生三角面 {base['original_triangle_faces']} 个。"
            f"折算 {base['triangles']} 个三角面，当前求值后 {val((row['evaluated'] or {}).get('triangles'))} 个。",""]
        if c["required_motions"]:
            lines+=["必测动作　"+"、".join(map(plain,c["required_motions"])),""]
        if keys:
            lines+=[f"检查了 {len(keys)} 个非基准形态键，去重后影响 {row['coverage']['shape_key_vertices']} 个顶点。",""]
        if empty:
            lines+=["未检测到有效位移的键　"+"、".join(map(plain,empty)),""]
        if row["defects"]:
            labels={"duplicate_faces":"重复面","degenerate_faces":"退化面","multi_face_edges":"多面共边",
                    "winding_conflicts":"绕向冲突"}
            lines+=["基础网格疑点　"+"、".join(f"{labels.get(k,k)} {v}" for k,v in row["defects"].items()),""]
        lines+=["依赖保护　"+("、".join(protection_name(x) for x in row['protection']) or "未列出，动网前仍需复核"),""]
        lines+=["- "+plain(reason) for reason in c["reasons"]]+[""]
        if result['action']=="split":
            lines+=[c["next"],""]
        if row.get("flow"):
            flow=row["flow"]
            lines+=["**控制网分区**　"+("保存姿态" if flow["saved_shape"] else "基形")+
                    f"。四边面角偏差超过 {flow['angle_deviation']:g}°、邻面面积比达到 {flow['area_ratio']:g} 时列为复核样本。","",
                    "| 位置 | 面 | 偏斜面 / 四边面 | 长短边比 P95 | 邻面面积比 P95 | 面积跳变 / 邻对 | 偏斜面号举例 |",
                    "|---|---:|---:|---:|---:|---:|---|"]
            def ratio(v):
                return "未测" if v is None else f"{v:.2f}"
            for zone in flow["regions"]:
                s=zone["stats"]
                ids="、".join(map(str,s["locations"]["skew_faces"][:4])) or "无"
                lines.append(f"| {plain(zone['name'])} | {s['faces']} | {s['angle_faces']} / {s['quads']} | "+
                             f"{ratio(s['edge_p95'])} | {ratio(s['jump_p95'])} | {s['jumps']} / {s['pairs']} | {ids} |")
            lines+=["","分区可重叠，勿累加。分区统计不验证接缝或动作。需与原问题、相邻带和重铺后的同口径结果对照。",""]
        if row["regions"]:
            lines+=["| 最先复查的区域 | 影响点 | 区内折算三角 | 接触的原生三角面 / 所有接触面 | 相对其余表面的密度 | 提示 | 原面号举例 |",
                    "|---|---:|---:|---:|---:|---|---|"]
            order=sorted(row["regions"],key=lambda x:c["focus"].index(x["name"]) if x["name"] in c["focus"] else 99)
            for q in order[:10]:
                density=q.get('density_ratio')
                description="、".join(flag_name(x) for x in q.get('flags',[]))
                if q.get("intersections"):
                    flags={flag_name(f) for x in q["intersections"] for f in x["flags"]}
                    description+=("，" if description else "")+"与"+"、".join(sorted(flags))+"区域相交"
                if q.get("motion_regions"):
                    names=[v["name"] for v in q["motion_regions"]]
                    description+="，涉及"+"、".join(names[:3])+("等" if len(names)>3 else "")
                if not description and density is not None and density>=3:
                    description='密度对比明显，复查用途'
                ids=q.get("suspect_polygon_sample") or q["polygon_sample"] or q.get("incident_polygon_sample",[])
                sample="、".join(str(i) for i in ids[:5]) or "无"
                source={"shape_key":"键","hotspot":"几何","future_action":"计划"}[q['source']]
                native=f"{q['incident_native_triangles']} / {q['incident_faces']}"
                lines+=["| "+" | ".join(map(plain,[source+" · "+q['name'],q['vertices'],q['triangles'],native,
                     '无参照' if density is None else f"{density:.2f} 倍",description or '按动作复测',sample]))+" |"]
            lines+=["",f"显示前 {min(len(order),10)} 项，共 {len(order)} 项。区域可重叠，不累加。区内三角需至少两个顶点在区内，单点仍可牵动相邻面。面号仅供定位。逐键采样和覆盖范围见 [原始读数](metrics.json)。",""]
    lines+=["## 剩余投入与边界","",
        "所选网格当前求值合计 "+val(result["triangles"])+" 个三角面。"+
        ("未给定三角预算。" if result["triangle_budget"] is None else f"目标预算 {result['triangle_budget']}。")+
        "导出后和目标设备的实际开销需另测。",""]
    for route,rec in result["estimates"].items():
        lo,hi=rec["range"]
        lines.append(f"- {COSTS[route]}　{lo:g}–{hi:g} 人时。"+plain(rec["basis"]))
    if not result["estimates"]:lines.append("未提供可比工时，不填虚构数字。")
    if result["hour_limit"] is not None:lines.append(f"- 可投入上限　{result['hour_limit']} 人时。")
    lines+=["","问题数量、三角占比或密度都不单独决定去留。技术读数只覆盖本版，动作表现、外观和目标端由创作者核定。","",
            "输入版本　"+metrics['input_sha256'],""]
    return "\n".join(lines)

def flag_name(code):
    return {"local_density_transition":"密度突变","key_triangle_collapse_candidate":"形变压扁候选",
            "key_normal_flip_candidate":"法线反向候选","slender_triangles":"细长三角",
            "edge_flow_discontinuity":"连接度突变","high_valence_review":"高连接点","empty_or_masked_key":"空键或受蒙版限制"}.get(code,code)


def protection_name(code):
    return {"shape_keys":"形态键","modifiers":"修改器","shape_key_animation":"形态键动画或驱动",
            "vertex_groups":"顶点组或权重","uv_layers":"UV","color_attributes":"颜色属性",
            "shared":"共享网格","linked":"外部链接","rig":"骨架","animation":"动画或驱动",
            "custom_normals":"自定义法线","constraints":"约束","materials":"材质",
            "seams":"接缝或锐边","hierarchy":"父子关系"}.get(code,code)
