"""DAPS parent. Plan operations, validate saved observations and read a child handoff. Live I/O only via explicit pcme commands."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
sys.path.insert(0, str(HERE))
if not (HERE/'daps_blender').is_dir():
    sys.path.insert(1, str(SKILLS.parent))
import daps_names as names
import daps_pcme as pcme
from daps_blender import dispatch, seams, selection
from daps_blender.dispatch import require, route

library = None
if (HERE/'daps_library.py').is_file():
    import daps_library as library

UV = 'daps-uv-texture'
REPAIR = 'daps-mesh-repair'
LIVE2D = 'daps-live2d'
ASSESS = 'daps-mesh-assessment'
TOPO = 'daps-topology-optimization'
RIG = 'daps-rigging'
CONTROLS = 'daps-character-controls'
ANIM = 'daps-animation'
PHYSICS = 'daps-physics-tuning'
FIT = 'daps-base-mesh-fitting'
TA = 'daps-technical-art'
CHARACTER = 'character-modeling'
CHILDREN = {
    'character-reference': ('reference',),
    CHARACTER: ('model','character-start','character-review','hair-study','hair-model','hair-review'),
    ASSESS: ('assess',),
    FIT: ('base-register','base-fit','base-identity','base-stature','base-check'),
    'daps-general-modeling': ('mesh','shape-review'),
    TOPO: ('topology-check','topology-plan','topology-trial','key-compare','pose-compare'),
    REPAIR: ('mesh-check','mesh-fix'),
    UV: ('diagnose','trial','unwrap','paint','repair','verify','preview','dynamic-uv','material-readback'),
    TA: ('ta','ta-check'),
    RIG: ('rig','rig-check','rig-presets'),
    CONTROLS: ('controls','controls-check','controls-route'),
    ANIM: ('animate','retarget','motion-check'),
    PHYSICS: ('physics','physics-check'),
    LIVE2D: ('live2d','live2d-layers','live2d-rig','live2d-motion','live2d-check'),
}
PARENT_TASKS = ('project-scope','delivery-review','face-study','pick')
OWNERS = {**{t: name for name, tasks in CHILDREN.items() for t in tasks},
          **dict.fromkeys(PARENT_TASKS,'daps')}
TASKS = list(OWNERS)
TOOLS = ('pcme','relay','research','workbench','omni')
FULL_DYNAMICS_POLICY = {
    'zh': '进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。',
    'en': 'Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.',
}
MOTION_POLICY = {
    'zh': '除非用户明确允许本次任务使用顶点动画，否则严禁提出、试做、制作、烘焙或交付顶点动画。禁止用逐帧改点、形态键序列、VAT 或网格缓存驱动表演和摆动。保留正常骨骼蒙皮。',
    'en': 'Never propose, prototype, create, bake or deliver vertex animation unless the user explicitly authorizes it for this task. This covers animated vertex edits, morph sequences, VAT and mesh caches. Normal skeletal skinning is allowed.',
}
LIVE_BONE_POLICY = {
    'zh': '实时动骨须逐骨比对原清单、实际解算与回写。只提供恒定自然重力参考，保留原配置。利用动作自身的加减速和定姿续算观察滞后与回稳，记录实际步频与帧率。跟随、预制骨姿、缓存和视频不能证明实时模拟。',
    'en': 'Check original bone IDs against solver participation and evaluated feedback. Use only the constant natural gravity reference. Preserve existing settings. Observe lag and settling during motion and holds. Report solver and display rates. Following, cached poses and video cannot prove live simulation.',
}
RIG_STEPS = {
    'rig': {
        'zh': '在同版独立副本上分开控制骨与变形骨，按关节布骨和配权，复核锁区、骨轴与回退路径。做独立重绑对照时先封存首版和姿势清单，再读作者绑定。',
        'en': 'Separate control and deform bones on a matching work copy. Place and weight each joint. Check protected areas, axes and rollback. For independent comparisons, save the first rig and pose list before inspecting the author’s rig.',
    },
    'rig-check': {
        'zh': '核对同版输入、候选和区域，逐关节试动后查组合动作、跨区权重、足底、衣身接触、回零与目标端。腿根和膝盖分开看，屈肘先看中段。肩部轮廓与肩带联动分开验。位移差只量复现程度。',
        'en': 'Match the input, candidate and regions. Test single joints, combinations, weight leaks, foot and garment contact, reset and target import. Review hip and knee separately, check the elbow at mid-flexion and distinguish shoulder shape from girdle motion. Displacement differences measure reproduction only.',
    },
    'rig-presets': {
        'zh': '在绑定副本选 animation、ue 或 vrc。三个预设都保留手脚 IK 与肘膝方向控件。逐一试拖并核对导出层级和目标端。',
        'en': 'Select animation, ue or vrc on a copy. All presets retain hand and foot IK and elbow and knee pole controls. Test each control, then verify the exported hierarchy and target import.',
    },
    'export': {
        'zh': '将源件、空工程重导和目标端的骨架层级、轴向、单位、蒙皮与同帧姿势分开比较。先定位丢失或错位环节，保留原绑定。',
        'en': 'Compare hierarchy, axes, units, skinning and poses at matching frames across the source, a clean reimport and the target. Keep the original rig and identify the first stage with missing or misaligned data.',
    },
}
MOTION_STEPS = {
    'animate': {
        'zh': '动骨全开。分脚标出支撑窗，排重心、制动、掌面和指节时序。主动作只写原生主控，定姿后保留回稳时间。',
        'en': 'Keep all dynamic bones active. Mark separate foot plants, weight shifts, braking and hand timing. Key primary controls only. Allow time for settling.',
    },
    'retarget': {
        'zh': '先对齐朝向、单位与参考姿态，按目标臂长和锚点换算手脚与方向目标。超出范围就改姿势或停下，逐帧检查接触和漂移。',
        'en': 'Align units, axes and the rest pose. Transfer end and pole targets by limb length. Verify reach, contact anchors, elbow and knee directions.',
    },
    'motion-check': {
        'zh': '用 motion_windows.py 分段核对实际鞋底、腕指相对转角和肘膝弯曲方向。区分移动收势和约定回零，另查迁移与目标端。',
        'en': 'Use motion_windows.py for foot plants, relative finger angles and bend direction. Check the intended end pose, transfer and destination separately.',
    },
    'physics': {
        'zh': '保留完整配置，逐骨核对锚点、参与解算与回写。唯一参考为 references/natural-gravity.json。确认配置缺失且用户授权后，才在副本中补全。',
        'en': 'Preserve the full setup. Check anchors, solver participation and feedback. The sole reference is references/natural-gravity.json. Only fill confirmed gaps on a copy with explicit authorization.',
    },
    'physics-check': {
        'zh': '用 natural_gravity.py 对照原清单与运行记录。动骨全开，连续播放转身与急停，检查碰撞和定姿后的回稳。',
        'en': 'Use natural_gravity.py to compare the original inventory with live observations. Keep all dynamic bones running and inspect collisions and settling after turns and stops.',
    },
}
ART_RULE = ('美术资产只用 DAPS 或用户已安装且已核实可靠的 Skill、插件、扩展制作。'
            '禁止偷懒用脚本构造网格或绕过拟合。缺工具就停在可验证的步骤。'
            '记录实际入口和版本、改动部位、同机位前后对照与回退点。计划不证明执行。'
            + FULL_DYNAMICS_POLICY['zh'])
QUADS = ('编辑源网格以四边面为主。不进游戏引擎时，非必要不用三角面。必要例外标明位置、理由和变形复查结果。'
         '不强改已有资产，求值和导出副本的三角化分开统计。')
STARTS = {
    'idea': (('reference',), '先把想法整理成角色轮廓、辨识特征和用途。先看设计草案，未定的结构留作备选。'),
    'image': (('reference','model','character-review'), '从现有图提取比例、剪影和可见特征。缺失的侧背用可比较的小样表达推定，保留原图。'),
    'views': (('model','character-review'), '已有设定集直接使用，不重复出图。在同一尺度叠图。先试头颈和主轮廓，左右与斜侧对照通过后再细化。'),
    'partial': (('assess','model','character-review'), '分件判断能保留什么。锁住可用部位，只对缺口实作小样，回装复核接口。'),
    'base': (('base-register','base-fit','character-review'), '核实可编辑性、许可与接口。拟合前单选头部或身体，未选择时只读登记。'),
    'model': (('assess','character-review'), '从现有工程和原反馈接手。先核对目标部件和保护区，再选局修、拟合或重铺。'),
}


# One asset or part per call. Labels, time pressure and project size never set quality.
DEPTHS = {
    'direct': ('直接制作', '用已核实的制作工具完成当前部件并看图对照。', '额外建档和整套生产流程'),
    'light': ('轻量制作', '只补本次缺少的检查或单项能力，沿用已核实的制作工具。', '未受影响部件的重做和整套生产流程'),
    'detailed': ('精细制作', '围绕指定细节或动作试做、对照，再按实际缺口选择专项。', '无关部件和未要求的交付版本'),
    'full': ('完整制作', '串联本次交付涉及的制作、依赖复查、回读与验收。', '范围外的工序和同版证据仍有效的重复制作'),
}
# Each requirement contributes its own check, even when a different one sets the depth.
SCOPE = {
    'view': {
        'blockout': ('direct', '只看白模', '核对布局、尺度与主要轮廓'),
        'background': ('direct', '远景', '按实际取景检查轮廓和遮挡'),
        'normal': ('direct', '普通观察', '按正常距离检查外形和可见细节'),
        'closeup': ('detailed', '近景或特写', '按最近镜头检查轮廓、转折和材质细节'),
    },
    'detail': {
        'simple': ('direct', '基础细节', '对照约定的主要形状与用途'),
        'fine': ('detailed', '局部精细', '对照指定部位和相邻边界'),
        'precision': ('detailed', '尺寸或装配精度', '按指定单位实测尺寸、公差和装配间隙'),
    },
    'fidelity': {
        'free': (None, '自由设计', '保留创作者指定特征'),
        'style': ('light', '统一风格', '同场对比比例、色彩和材质语言'),
        'exact': ('detailed', '严格还原', '按参考逐项核对比例、结构和非对称细节'),
    },
    'motion': {
        'static': (None, '静态', '在指定姿态复看'),
        'rigid': ('light', '刚体开合或旋转', '核对分件、转轴、行程和碰撞'),
        'deform': ('detailed', '局部变形', '对比中性、半程、极值与回零，检查穿插'),
        'coupled': ('full', '多工序联动交付', '同版复测绑定、组合动作、外观、回零和目标端'),
    },
    'target': {
        'image': (None, '静帧', '按最终机位和分辨率看片'),
        'animation': (None, '动画', '原速播放并检查动作衔接'),
        'game': (None, '游戏', '按约定在目标端核对导入、比例、碰撞与性能预算'),
        'vr': (None, 'VR', '在目标设备核对尺度、近距表现和帧耗时'),
    },
    'edit': {
        'once': (None, '一次使用', '核对本次约定的输出'),
        'editable': (None, '可编辑', '复开源件，确认指定部位仍能编辑'),
        'ongoing': ('light', '持续迭代', '保留可编辑结构、依赖与回退点'),
    },
    'reuse': {
        'single': (None, '单件', '检查本件实际用途'),
        'series': ('light', '系列复用', '核对系列尺度与共用接口'),
        'batch': ('light', '批量复用', '先试代表件，再抽查替换、共享数据和异常件'),
    },
}


# Consequence, not effort, determines what to show the driver first.
IMPACT = {
    'blocking': '影响当前使用或交付，建议先验证阻断点，外观细化可以另排。',
    'focal': '影响关键镜头或辨识度，建议先看代表部位的效果。',
    'support': '只作陪衬，建议先核对基本用途，额外细节可后排。',
}


class _ScopeValue(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f'{option_string} 重复。每次只评估一个部位，每项只填一次。')
        setattr(namespace, self.dest, values)


def scope(*, item=None, impact=None, driver_depth=None, driver_priority=None,
          tight_budget=False, **needs):
    """Advise on one item. Never populate driver choices from recommendations."""
    for text in (item, driver_priority):
        require(text is None or isinstance(text, str) and text.strip(), '资产名或驾驶员顺序不能为空')
    require(driver_depth is None or isinstance(driver_depth, str) and driver_depth in DEPTHS, '未知制作深度')
    require(impact is None or isinstance(impact, str) and impact in IMPACT, '未知影响范围')
    require(type(tight_budget) is bool, '预算限制必须为布尔值')
    require(set(needs) <= SCOPE.keys(), '未知制作条件')
    rules = []
    for key, options in SCOPE.items():
        value = needs.get(key)
        if value is not None:
            require(isinstance(value, str) and value in options, '未知制作条件 ' + key)
            rules.append(options[value])
    levels = list(DEPTHS)
    recommended = max((d for d, _, _ in rules if d), key=levels.index, default=None)
    label, approach, skip = DEPTHS[recommended] if recommended else (None, None, None)
    notes = []
    state = 'advisory'
    if not recommended:
        state = 'needs_context'
        notes.append('还不足以独立推荐深度。只补影响判断的要求，如最近可见的细节或必须完成的动作。')
    elif driver_depth and driver_depth != recommended:
        skip = None
        notes.append('保留驾驶员指定的制作深度。不同建议不改变原选择。')
        if levels.index(driver_depth) < levels.index(recommended):
            state = 'review_tradeoff'
            notes.append('逐项核对下列要求，列出无法保证的效果，交驾驶员取舍。')
    if tight_budget:
        notes.append('建议先试代表件或缩小本轮范围，范围和标准是否改变由驾驶员决定。')
    return dict(schema='daps.scope.1', parent='daps', item=item, state=state, art_rule=ART_RULE,
                recommendation=dict(depth=recommended, label=label, priority=IMPACT.get(impact),
                                    reasons=[reason for _, reason, _ in rules],
                                    approach=approach, can_skip=skip),
                driver=dict(depth=driver_depth, priority=driver_priority),
                checks=[check for _, _, check in rules], notes=notes,
                execution='plan_only', live_requests=0, signoff=None)


def _project_module():
    # Older and partial sets can still use the independent art routes.
    if all((HERE / name).is_file() for name in ('project_cli.py', 'project_store.py', 'project_tracker.py')):
        import project_cli
        return project_cli
    return None


def skill_version(name):
    if library and library.methods:
        return library.methods.version(SKILLS,name)
    path=SKILLS/name/'SKILL.md'
    if not path.is_file():
        return None
    header=path.read_text(encoding='utf8').partition('---')[2].partition('---')[0]
    version = re.search(r'^  version: "(\d+\.\d+\.\d+)"$', header, re.MULTILINE)
    return version[1] if version else None


def inventory():
    project = _project_module()
    version = skill_version('daps')
    require(version is not None, 'missing DAPS version in SKILL.md')
    return dict(parent='daps', display_name=names.LABELS['daps'], version=version, parent_tasks=PARENT_TASKS, children=[
        dict(skill=name, display_name=names.LABELS[name], default_task=names.DEFAULT[name],
             version=skill_version(name), tasks=tasks, sibling=(SKILLS/name/'SKILL.md').is_file(),
             pcme=pcme.specialist(name,tasks))
        for name,tasks in CHILDREN.items()], auxiliary=list(TOOLS),
        operations=sorted(dispatch.ROUTES), live_probe=False, pcme=pcme.capabilities(),
        selection=dict(task='pick',schema='daps.pick.request.1',two_views=True,cut_authorized=False),
        project=project.capabilities() if project else None,
        knowledge=library.capabilities() if library else None)


def host_choice(item, available=()):
    """Annotate each requested specialist with its own stage, without scheduling a second writer."""
    if item and pcme.choose(item.get('task'), available):
        state = 'refer_child' if item.get('installed') else 'unavailable'
        resolved = pcme.route(item['task'], state, stage=item.get('stage'))
        item.update(host='pcme', native=resolved['native'])
    return item


def plan(task, *, available=(), live=False, annotation=False, surface=False, busy=False,
         start=None, stage=None, fit_target=None, topology_scope=None):
    task = names.task_name(task)
    require(task in TASKS and set(available) <= set(TOOLS), "unknown task or tool")
    fit = names.fit_selection(task, fit_target)
    topology = names.topology_selection(task, topology_scope)
    if task == 'base-fit' and fit_target is not None:
        if fit_target == 'head':
            task = 'base-identity'
        elif stage not in ('P02', 'P05', 'P07'):
            task = 'base-stature'
    require(start is None or (task == 'character-start' and start in STARTS),
            '--start 只用于 character-start')
    if stage is not None:
        require(library and stage in library.route_map()['tasks'][task], '所选阶段与工序不匹配')
    skill = OWNERS[task] if OWNERS[task] != 'daps' else None
    native = pcme.choose(task, available)
    native_flags = dict(busy=busy, annotation=annotation, surface=surface)
    if native:
        # Preserve the child-specific policy and workflow. Do not request a Blender operation.
        live = annotation = surface = busy = False
    steps, issues = [], []
    def step(name, **kw):
        steps.append(route(name, **kw))
    step('brief')
    def result(state):
        knowledge=library.for_plan(task,start,stage) if library else None
        method=None
        selected=stage or (knowledge or {}).get('stage')
        if library and (not skill or (SKILLS/skill/'SKILL.md').is_file()):
            if selected or skill==LIVE2D:
                method=library.practice(skill or 'daps',task,selected)
        host = {}
        sequence = steps
        if native:
            host = pcme.route(task, state, stage=selected, **native_flags)
            state = host.pop('state')
            sequence = steps[:1] + host.pop('steps')
            if task in pcme.SUPPLEMENT:
                # Optional observations preserve the specialist's independent checks.
                sequence += steps[1:]
                host['native'].update(specialist_required=True, optional=True, requires_existing_3d_project=True)
            if state == 'unavailable':
                issues.append('请核对本机 PCME 适配版及专项，未连接时不自动换宿主。')
            elif state in ('reread_before_write','reselect'):
                issues.append('先按 PCME 当前版本重读或复选。不能复用其他宿主的面号、批注或候选。')
            elif host['native']['access'] in ('candidate_only','selection_only'):
                sequence.append(route('visual_accept'))
        return dict(schema='daps.plan.1', parent='daps', task=task, child=skill,
                    display_name=names.LABELS[skill or 'daps'],
                    child_present=(SKILLS/skill/'SKILL.md').is_file() if skill else None,
                    state=state, steps=sequence, notes=issues, execution='plan_only', **host,
                    knowledge=knowledge, method=method, art_rule=ART_RULE, **fit, **topology,
                    reported_available=sorted(set(available)), live_requests=0, signoff=None)
    if task in ('project-scope','delivery-review'):
        require(not (annotation or surface or live or busy), '项目统筹只读，不连接现场')
        if task == 'project-scope':
            issues.append('先按交付用途、最近镜头、运动与成本分件。scope 只建议制作深度，预算、优先次序与采用范围由驾驶员决定。')
        else:
            issues.append('从现有版本与证据逐件核对复开、造型、动作、回读和目标环境。按首个异常分派局部复测，缺项不签收。已有项目用 project status 只读查看。')
        return result('review_plan')
    if task == 'pick':
        if busy:
            issues.append('人工接管或事务未结束。暂停旧计划，重读现场后另建选区。')
            return result('reread_before_write')
        if live or annotation:
            if 'relay' in available:
                step('capture_intent')
            if 'research' in available:
                step('read_preview')
                step('map_hits')
            issues.append('现场批注先核对捕获、实例与意图。未验证的历史点不能直接转为选边。')
        if surface and 'workbench' in available:
            step('sample_surface')
        step('precision_pick')
        step('review_seam')
        step('visual_accept')
        issues.append('在同版独立副本逐边点选，检查深度、遮挡、方向、共边与锁区。换角复核，保留原笔画。只交候选，不切缝。')
        return result('review_plan')
    if task == 'face-study':
        require(not (live or annotation or surface), "research is isolated from the production scene")
        if 'omni' not in available:
            issues.append('OmniFaceRig 研究能力未确认。不得将样本或推理结果写入生产工程。')
            return result('unavailable')
        step('face_reference', research_only=True)
        return result('isolated_research')
    if not (SKILLS/skill/'SKILL.md').is_file():
        issues.append('缺少该专项。只可核实用户已安装的可靠替代工具，禁止临时写脚本补造资产。')
        return result('unavailable')
    if (task in ('mesh','hair-model','mesh-fix') or skill == TOPO or
            task in ('character-start','model') and stage in (None,'P02','P03','P04','P05','P06','P07','P08')):
        issues.append(QUADS)
    if task == 'reference':
        issues.append('有整套设定集则按部件、视角和版本整理，直接交接。只有原画时生成整套设定集。缺图只补所需部分。')
    if task == 'mesh':
        issues.append('通用建模可独立完成物件，也可为其他专项补充操作。按实际尺寸、截面和接口施工，不要求角色工程。')
    if task == 'model':
        if busy:
            issues.append('现场事务未结束，先重读版本和意图。')
            return result('reread_before_write')
        issues.append('按部件调用角色建模或通用建模。复用素体须转 base-fit，先选头或身体，禁止同时拟合。')
        if not stage:
            issues.append('从当前设定、素体或模型继续，大形变化后用 character-review 复核。')
        else:
            issues.append('从 references/建模执行规范.md 的 '+stage+' 继续。沿用同版锁定成果，只复查本次变更及受影响的下游。')
            if stage=='P14':
                issues.append('对照源件、导出副本、空工程重导和目标端，定位首次丢失的位置。衣片或材质用 material-readback，骨架与权重用 rig-check，表情先核导出选项与同名键，再回 P12。')
            elif stage=='P12':
                issues.append('用中性脸逐项检查左右键、组合和回零。若改网后失效，先用 key-compare 对照点序与键映射。仅导出后失效转 P14。')
    if task == 'character-start':
        require(not (annotation or surface or live or busy), '起步建议只读，不连接现场')
        if not (SKILLS/skill/'SKILL.md').is_file():
            return result('unavailable')
        follow, advice = STARTS.get(start, ((), '沿用当前资料。按想法、单图、多视图、局部件、可用素体或已有模型选择起点。'))
        issues.append(advice)
        if start in (None,'idea','image','views'):
            issues.append('没有成熟资产时先用 assets/first-review.html 学会分层看差异。仅作示范。用角色自身设计建立小样，无需购买模型或启用外部服务。')
        issues.append('详见 references/character-start.md。先看最能暴露错误的角度，尚未确认的部分保留可撤回小样。')
        return dict(result('refer_child'), starting_point=start, suggested_tasks=list(follow))
    if skill in (ASSESS,FIT,TOPO,RIG,CONTROLS,ANIM,PHYSICS,TA) or task in ('character-review','dynamic-uv','material-readback','hair-study','hair-review','shape-review'):
        require(not (annotation or surface or live or busy),'使用保存过的独立版本，现场参数不适用')
        if task == 'base-fit' and fit_target is None:
            issues.append('先选本轮只拟合头部 head 或身体 body。未选、全身或两者都要时，只登记测量，不交给写入工具。')
            return dict(result('needs_fit_target'), method=None, knowledge=None)
        if fit:
            issues.append('只改目标副本。锁住另一侧及其形态键、绑定和颈口。重开检查保护区与眼口、下颌，异常就丢弃候选，回到上次可用版本。')
        issues.append({
            'character-review':'按 references/character-review.md 看同尺整体和失误视角。先核对目标部件与保护区，scripts/check_targets.py 可发现漏改和越界。确认目标发生变化后，还要核对造型、拓扑与受影响的动作。',
            'topology-check':('只读检查。按 references/flow-check.md 用 scripts/flow_check.py 分区核对静态连接、共点共边和线距，'
                              '按 references/joint-check.md 用 scripts/joint_check.py 对照同姿态关节的弯曲棱角。'
                              '重建对照用 scripts/rebuild_check.py 核对高模与新底模的面量和表面偏差。普通编辑用 scripts/edit_check.py 比较前后基础网格，分列新增三角、坏面、开边候选与依赖。坏面走 mesh-check。'),
            'ta':'按 references/workflow.md 选择 TA01 基础试光、TA02 轻度、TA03 标准或 TA04 特调。锁定源材质、视角与姿态，保留已认可部分。渲染、动作与目标端分别验证。',
            'ta-check':'按 references/comparison.md 用 scripts/ta_check.py 只读核对同源对照与单项变化，不代替看图、连续动作或引擎验收。',
            'hair-study':'按 references/hair.md 只读检查原件。逐层核对发底、发束截面、UV、材质与绑定。用 scripts/hair_flow.py 区分共点、共边、分岛和重合候选。禁止将参考资产或脚本生成的网格移入角色。',
            'hair-review':'只读已保存的副本。按 references/hair-review.md 单显投诉的发束，用 scripts/hair_review.py 追实际纵边、截面变化和扭转，左右分别核验。对照同一束修前修后，漏测与分叉记未决，禁止自动修形或签收。',
            'shape-review':'只读已保存的独立工程。在 references/shape-review.md 核对原稿、标尺、姿态和分组，用 scripts/shape_review.py 定位转折与缝宽偏差。该结果不能代替看图或用户决定。',
            'assess':('只读评估自建、生成、扫描或外来网格。用 scripts/assess.py 按用途检查结构、密度、布线与形变。'
                      '有重拓扑前后两版时，用 scripts/review.py 对照两份评估与分区、动作证据，复查原问题、邻区、接口及受保护的 UV、形态键和权重。'
                      '全身底模先独立复查。形态键未迁移时保留依赖提示，缺证据的项目列为未测。仅评估时到建议为止，不改网、不自动转制作或签收。'),
            'base-register':'在同版素体上登记网格、形态键、关节、朝向、颈口和原始单位。按各自拓扑核对有向边环，禁止跨模板套点号。',
            'base-fit':'只拟合身体。以同姿、同尺和同机位核对骨段、截面和接触。无头输入登记缺失，不补造头。接颈和焊接另开任务。',
            'base-identity':'按指定角色的母图与已选多视图，在同一分件头比较控制笼、关键点插值、局部保形和多视角联合拟合。原表情、权重、颈口和 UV 随副本重开复查。单人结果只算一位。',
            'base-stature':'根据已选平足多视图拟合体型。分开量骨段和截面，原绑定、头形、UV 与贴图保留。参考图中的服装只作测量，投影和读数共用原身体。重开核对左右、足底和动态接颈。',
            'base-check':'从原件重算并重开候选，核对实测接地、颈口、关节、锁区、UV、原权重和表情。分件接头另查同位点与动态法线，焊接另查共边和面角 UV。交回后由驾驶员看图决定，另验动作。',
            'topology-plan':('按 references/rebuild.md 保留原高模，贴着高模表面重铺低面数底模，保留细节。'
                             + ('只处理指定局部，锁定边界和邻层。参考 references/body-flow.md 复查该处与周边的衔接。' if topology_scope=='local' else
                                '角色默认全身，按 references/body-flow.md 优先检查臀部、会阴、胸腋与周边及关节弯曲棱角。其他对象以所给目标为限。')
                             + '同一连续皮面上保留片与重铺片须焊接共点共边，衔接流向、间距和密度，保留设计开口及分件。按密度和变形需要给关节增线。'
                             '按 references/flow-check.md 分区查连接，按 references/joint-check.md 同姿态查弯曲棱角。'
                             + ('局部返修须保留原有键和驱动，复查改动区的依赖与动作。' if topology_scope=='local' else
                                '全身重铺先看未细分底模、细分预览和骨骼试弯。底模确认后再还原形态键与驱动，复查 UV、权重和实际动作。')
                             + '禁止只凭减面或折面总数验收。'),
            'topology-trial':'仅在独立副本试做已复核的局部操作，重开后复查保护区与下游依赖。局部试片只证明该处的变化。',
            'pose-compare':'按显式点面映射、同骨架和同动作逐帧对照局部走线，核对折角、伸缩与回零。换网后关节棱角用 topology-check 同姿态复查。接缝外观、穿插与导出另验。',
            'rig':RIG_STEPS['rig']['zh'],
            'rig-check':RIG_STEPS['rig-check']['zh'],
            'rig-presets':RIG_STEPS['rig-presets']['zh'],
            'controls':'在角色副本上核对现有控制链、约束与驱动，再按操作者需要布置控件。保护变形骨、权重和已有动作，试动并核对回零。',
            'controls-route':'只读选型。从内容、宿主与交付目标选择控件和工具，列操作路径、验收动作与未验证的接口。可打开角色控件专项的 references/routes.html，或用 scripts/route.py 查询。',
            'controls-check':'只读检查。仅限离线分析时不启动宿主或调用许可证。HumanIK 的 Maya ASCII 文件用角色控件专项 scripts/inspect_maya_ascii.py 只读连线。允许试动时再比较末端姿势、肘膝方向与复位。记录异常与未测项，不插帧、不保存改动。',
            'animate':MOTION_STEPS['animate']['zh'],
            'retarget':MOTION_STEPS['retarget']['zh'],
            'motion-check':MOTION_STEPS['motion-check']['zh'],
            'dynamic-uv':'锁定原件、动作和三角划分，逐帧量拉伸与压缩。同材质断边沿物理方向配对，材质边界保护。贴图差异先定位，禁止自动抹平。',
            'material-readback':'重开导出文件，核对贴图、色彩空间、骨权重与整段蒙皮。衣片消失时，先区分几何缺失、背面剔除和透明排序。固定镜头比较底色、中性光和指定目标端，无实机记录则留待验。',
            'physics':MOTION_STEPS['physics']['zh'],
            'physics-check':MOTION_STEPS['physics-check']['zh'],
            'key-compare':'分别重读原件与候选，按明确的映射核对任意形态键与权重，缺少证据不代签。'
        }[task])
        if task in CHILDREN[ANIM] + CHILDREN[PHYSICS]:
            issues.insert(0, FULL_DYNAMICS_POLICY['zh'])
            issues.append(MOTION_POLICY['zh'])
        if task in CHILDREN[PHYSICS]:
            issues.append(LIVE_BONE_POLICY['zh'])
        if task=='rig-check' and stage=='P14':
            issues.append(RIG_STEPS['export']['zh'])
        if task in ('assess','topology-check','controls-check','controls-route','rig-check'):
            return dict(result('refer_child'), access='read_only')
        if task=='topology-plan':
            issues.append(('局部复查限指定区域、邻层及受影响的接口。' if topology_scope=='local' else '角色全身重铺须做前后网格体评估。')
                          + '用 plan assess --stage P08 只读评估原件与重开候选。以同一对象口径和分区分别运行 assess.py，'
                          '再用 review.py 核对两份评估、flow 静态检查和 joint 同姿态动态检查。'
                          '分开记录原问题、邻区、接口、动作和受保护的 UV、形态键、权重与绑定。缺证据列为未测。')
            if library and topology_scope in names.TOPOLOGY_SCOPES:
                partner = library.topology_assessment(OWNERS, topology_scope)
                return dict(result('refer_child'), assessment=host_choice(partner, available))
        return result('refer_child')
    if skill == LIVE2D:
        require(not (annotation or surface or live or busy), 'Blender 场景选项不适用于 Live2D')
        if not (SKILLS/skill/'SKILL.md').is_file():
            return result('unavailable')
        issues.append({
            'live2d': '新制素材交接已确认标准和 L01–L05。已有工程直接复现指定姿势，冻结版本只读。',
            'live2d-layers': 'pack-layers.mjs 组装透明件和合成预览，核对原位与遮挡。',
            'live2d-rig': 'rig.mjs 检查关键形与局部位移，试装和重读要在实际编辑器副本进行。',
            'live2d-motion': 'motion.mjs 编排试播动作，按同一时间对照实播参数与画面。',
            'live2d-check': 'check-assets.mjs 按件检查。check-live2d.mjs --json 的运行文件报告可交回总线。'
        }[task])
        return result('refer_child')
    if task in ('mesh','hair-model'):
        if busy:
            issues.append('暂停写入，重新核对实例、当前部件、事务与意图。')
            return result('reread_before_write')
        issues.append('按 references/form.md 核对实际尺度、原稿配准、负形和反证角度。指定教程时先取对应片段，区分观察、复做与本作取舍。')
        if task == 'hair-model':
            issues.append('先按角色工单核对左右主束和要保留的剪影，改形后用 character-review 复核实际改动。改网后用 topology-check 检查编辑源网格。')
            issues.append('先读 references/hair-modeling.md。实尺叠图后，单束走完主弧，沿前缘、中线、后缘分别核两侧的控制网和转面。先定宽厚与朝向再拆梢。返修按 references/hair-review.md 复查目标本身，再验邻层、发饰、UV、材质与随动。禁止脚本生成发束。')
    if live or annotation:
        if 'relay' in available:
            step('capture_intent')
        if 'research' in available:
            step('read_preview')
        if busy:
            issues.append('现场有未结束事务、意图变化或人工接管。只读重查，不提交、保存或强制回退。')
            return result('reread_before_write')
    if annotation:
        if not {'relay','research'} <= set(available):
            issues.append('缺少同版批注与重投影能力。改在原生副本复选，不能继承候选面号。')
            return result('reselect')
        step('map_hits')
        step('inspect_topology')
        issues.append('批注命中只给候选。先复核范围、遮挡、真实共边与方向。')
    if native and skill == UV:
        return result('review_plan')
    if surface:
        if 'workbench' in available:
            step('sample_surface')
        else:
            issues.append('没有可确认的表面缓存。在独立副本核对射线、遮挡与截面。')
    if skill == REPAIR:
        step('mesh_diagnose')
        step('mesh_highlight')
        issues.append('按当前基础网格标记点、边、面。重叠部件可能为设计意图，需复核。')
        if task=='mesh-fix':
            step('mesh_correct')
            step('mesh_recheck')
            issues.append('只在独立副本试修指定范围。保留原件，复核外观并重验 UV 与贴图。')
        step('visual_accept')
        return result('review_plan')
    if skill != UV:
        if task in ('model','mesh','hair-model') and surface and 'workbench' in available:
            step('fit_candidate')
        if task in ('model','hair-model','mesh'):
            step('visual_accept')
        return result('refer_child')
    online = live and 'research' in available
    if live and not online:
        issues.append('未确认 Research 写入能力。现有窗口只观察，制作与验证在独立工程完成。')
    if task in ('trial','unwrap'):
        step('review_seam')
    if task == 'trial':
        step('uv_preview' if online else 'uv_patch')
        if online:
            issues.append('预览后核对网格、UV、选择与回退。保存或接管后重新读取。')
        else:
            step('uv_audit')
    elif task in ('unwrap','paint','repair'):
        step('uv_plan')
        step('uv_layout')
        step('uv_audit')
        issues.append('重新展开，逐图集检查边界及面覆盖。' if task=='unwrap'
                      else '保留实际取样层。图集、原图和授权范围分别核对。')
        if task != 'unwrap':
            for op in ('texture_set','paint','check_set','build_copy','verify_copy'):
                step(op)
            if task == 'repair':
                issues.append('保护原件。复查遮罩外 RGB、Alpha、颜色配置及未改单元的散列。')
    else:
        step('verify_copy')
    if online and task in ('paint','repair','preview'):
        step('stage_preview')
        step('read_preview')
        issues.append('仅在有现场预览授权且已核对实例、事务及副本身份时追加预览集合。')
    if task != 'diagnose':
        step('visual_accept')
    return result('review_plan')


def observations(packet):
    """Evaluate actual records. No synthetic live success, no implicit selection expansion."""
    kind = packet['kind']
    p = packet['input']
    if kind == 'selection':
        return selection.review(p['report'],p.get('current'))
    if kind == 'relay':
        dispatch.relay_session(p['sessions'],p['path'],p['instance'],p['reply'])
        return dict(state='instance_confirmed')
    if kind == 'stroke':
        stroke = dispatch.match_stroke(p['samples'], p['capture'], p['hits'], p['mesh'], tolerance=p['tolerance'])
        scope = dispatch.check_scope(stroke,p['mesh'],p['capture'],reviewed_faces=p['reviewed_faces'],
                                     locked=p.get('locked',[]))
        return dict(state=scope['state'], stroke=stroke, scope=scope, cut_authorized=False)
    if kind == 'surface':
        return dispatch.workbench_sample(p['camera'],p['sample'],revision=p['revision'],name=p['name'])
    if kind == 'edge_order':
        edges={row['index']:row['vertices'] for row in p['edges']}
        require(len(edges)==len(p['edges']) and edges, "empty or duplicate edges")
        graph,_=seams.graph(edges)
        if graph['kind']=='ambiguous':
            return dict(state='reselect', graph=graph, cut_authorized=False)
        if 'start' not in p or graph['kind']=='closed' and 'toward' not in p:
            return dict(state='needs_direction', graph=graph, cut_authorized=False)
        chain=seams.order(edges,p['start'],toward=p.get('toward'))
        return dict(state='topology_only', chain=chain, cut_authorized=False)
    raise ValueError("unsupported observation")


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def mesh_handback(data,report,folder):
    files=data['files']
    fixed=data['operation']=='fix'
    require(data['operation'] in ('scan','fix') and data['requires_uv_recheck'] is fixed,
            'unknown mesh phase')
    plan_name='next-plan.json' if fixed else 'plan.json'
    require({'scan.json',plan_name}<=set(files),'missing scan or plan')
    record=read(folder/'scan.json')
    plan=read(folder/plan_name)
    require(record['schema']=='daps.mesh.scan.1' and plan['schema']=='daps.mesh.plan.1'
            and record['status']=='needs_visual_review' and record['signoff'] is None,
            'not a mesh review')
    for key in ('object','token'):
        require(record[key]==data[key]==plan[key], 'stale mesh '+key)
    require(record['file_sha256']==data['target_sha256']==plan['file_sha256']
            and record['options']==plan['options'] and plan['blocked']==data['protected'],
            'candidate or protection state changed')
    counts={k:len(v) for k,v in record['issues'].items()}
    require(counts==data['counts']==record['counts'] and len(counts)==13 and
            record['size']==data['size'] and record['size']['vertices']>0 and
            record['coverage']==data['coverage'] and set(record['coverage'])=={'near','crossing'},
            'incomplete mesh scan')
    regions=record['crossing_groups']
    require(len(regions)==data['crossing_regions'] and
            sorted(i for group in regions for i in group['pairs'])==list(range(counts['crossing'])),
            'unaccounted crossing pairs')
    if data['display']:
        require('review.blend' in files and {row['category']:row['count'] for row in data['display']}
                =={k:v for k,v in counts.items() if v}, 'marker coverage changed')
    if fixed:
        require('changes.json' in files and files.get('candidate.blend')==data['target_sha256'],
                'missing repair evidence')
        change=read(folder/'changes.json')
        require(change['source_token']==data['source_token'] and change['result_token']==data['token']
                and change['after']==counts and change['requires_uv_recheck'] is True
                and change['status']=='needs_visual_review' and change['signoff'] is None
                and bool(change['actions'])!=bool(change['moves']),'stale correction')
    else:
        require(data['target_sha256']==data['input_sha256'] and data['token']==data['source_token'],
                'diagnosis changed its target')
    partial={k:v for k,v in data['coverage'].items() if v!='complete'}
    return dict(parent='daps',child=REPAIR,stage='P08',status='needs_visual_review',
                checked_report_sha256=sha(report),input_sha256=data['input_sha256'],
                object=data['object'],counts=counts,crossing_regions=len(regions),
                incomplete_checks=partial,verified_files=len(files),protected=data['protected'],
                requires_uv_recheck=fixed,has_markers='review.blend' in files,
                next='review_candidate_then_recheck_uv' if fixed else 'inspect_locations',signoff=None)


def runtime_handback(report, data, source):
    # Recompute from the descriptor, never from an untrusted list of paths in the receipt.
    require(data.get('ok') is True and data['signoff'] is None, 'failed check or unexpected signoff')
    checker = SKILLS/LIVE2D/'scripts/check-live2d.mjs'
    require(checker.is_file(), 'daps-live2d unavailable')
    proc = subprocess.run(['node', str(checker), '--model', str(source.absolute()), '--json'],
                          capture_output=True, encoding='utf8', timeout=120)
    require(proc.returncode == 0, 'current runtime files cannot be verified')
    fresh = json.loads(proc.stdout)
    require(fresh['model'] == data['model'], 'Live2D runtime changed or incomplete')
    return dict(parent='daps', child=LIVE2D, state='needs_playback_review',
                report_sha256=sha(report), verified_files=len(fresh['model']['files']),
                entry=fresh['model']['entry'], scope='current_model_references_only',
                next='verify_editor_playback_and_target', signoff=None)


def intake_handback(report, data, source, candidate):
    require(data['signoff'] is None and sha(source)==data['input_sha256'], 'source changed or unexpected signoff')
    folder=report.parent.resolve()
    files=data['files']
    require(isinstance(files,dict) and files,'missing intake evidence')
    for rel,expected in files.items():
        path=(folder/rel).resolve()
        require(not Path(rel).is_absolute() and folder in path.parents and path.is_file() and sha(path)==expected,
                'missing or changed evidence: '+rel)
    receipt=dict(parent='daps', checked_report_sha256=sha(report), input_sha256=data['input_sha256'],
                 verified_files=len(files), signoff=None, execution='review_only')
    if data['schema']=='daps.assessment.1':
        require(data['status']=='recommendation_only' and
                set(files)=={'brief.json','metrics.json','decision.json','评估报告.md'},'incomplete assessment')
        metrics=read(folder/'metrics.json')
        brief=read(folder/'brief.json')
        decision=read(folder/'decision.json')
        require(brief['input_sha256']==metrics['input_sha256']==data['input_sha256'] and
                [o['object'] for o in metrics['objects']]==data['objects'] and
                data['action']==decision['action'] and decision['signoff'] is None,'assessment mismatch')
        # The child may be absent in a Blender-only bundle. Do not silently assume it was loaded.
        script=SKILLS/ASSESS/'scripts'/'decision.py'
        require(script.is_file(), 'daps-mesh-assessment unavailable')
        import runpy
        rules=runpy.run_path(str(script))
        require(rules['decide'](metrics,brief)==decision and
                rules['report_text'](metrics,brief,decision)==(folder/'评估报告.md').read_text(encoding='utf8'),
                'decision or report no longer matches the evidence')
        return dict(receipt,child=ASSESS,objects=data['objects'],action=data['action'],
                    status=data['status'],next=decision['next'])
    require(data['object'],'object required')
    if data['schema'] in ('daps.motion.1','daps.follow.1','daps.physics.1'):
        child,rule,next_check={
            'daps.motion.1':(ANIM,'motion_contract','review_timing_transfer_and_export'),
            'daps.follow.1':(PHYSICS,'follow_contract','review_contacts_and_settling'),
            'daps.physics.1':(PHYSICS,'physics_tune','replay_physics_and_compare_collisions')
        }[data['schema']]
        require(candidate and sha(candidate)==data['candidate_sha256'] and
                set(files)=={'profile.json','samples.json'},'need matching candidate, plan and observations')
        samples=read(folder/'samples.json')
        profile=read(folder/'profile.json')
        require(all(samples[k]==data[k] for k in ('input_sha256','candidate_sha256','object')),
                'source or object mismatch')
        contract=SKILLS/child/'scripts'/(rule+'.py')
        require(contract.is_file(),child+' unavailable')
        import runpy
        summary=runpy.run_path(str(contract))['summarize'](samples,profile)
        require(summary==data['summary'] and data['status']==summary['status'],'summary changed')
        return dict(receipt,child=child,object=data['object'],candidate_sha256=data['candidate_sha256'],
                    status=summary['status'],summary=summary,
                    next='review_and_correct' if summary['issues'] else next_check)
    if data['schema']=='daps.rig.1':
        require(candidate and sha(candidate)==data['candidate_sha256'] and set(files)=={'profile.json','samples.json'},
                'need matching rigged file, profile and probe samples')
        profile=read(folder/'profile.json')
        samples=read(folder/'samples.json')
        require(all(profile[k]==data[k] for k in ('input_sha256','candidate_sha256','object')),
                'rig source or object mismatch')
        contract=SKILLS/RIG/'scripts/rig_contract.py'
        require(contract.is_file(),'daps-rigging unavailable')
        import runpy
        summary=runpy.run_path(str(contract))['summarize'](samples,profile)
        require(summary==data['summary'] and data['status']==summary['status'],'rig summary changed')
        return dict(receipt,child=RIG,object=data['object'],candidate_sha256=data['candidate_sha256'],
                    status=summary['status'],summary=summary,
                    next='correct_rig' if summary['issues'] else 'review_contacts_and_target_playback')
    if data['schema']=='daps.pose-pair.1':
        require(candidate and sha(candidate)==data['candidate_sha256'] and set(files)=={'samples.json'},
                'need matching candidate and complete motion samples')
        values=read(folder/'samples.json')
        require(all(values[k]==data[k] for k in ('input_sha256','candidate_sha256','object')),
                'motion comparison source mismatch')
        script=SKILLS/TOPO/'scripts/pose_contract.py'
        require(script.is_file(),'daps-topology-optimization pose contract unavailable')
        import runpy
        summary=runpy.run_path(str(script))['summarize'](values)
        require(summary==data['summary'] and summary['status']==data['status'],'motion summary changed')
        return dict(receipt,child=TOPO,object=data['object'],candidate_sha256=data['candidate_sha256'],
                    status=data['status'],summary=summary,next='check_visuals_collisions_and_reimport')
    if data['schema']=='daps.keys.1':
        require(candidate and sha(candidate)==data['candidate_sha256'],'candidate missing or changed, supply --candidate')
        require(set(files)=={'comparison.json'} and read(folder/'comparison.json')==
                {k:data[k] for k in ('issues','evidence_gaps','anchors','samples','coverage')},'comparison mismatch')
        expected='fail' if data['issues'] else ('insufficient_evidence' if data['evidence_gaps'] else 'pass')
        require(data['status']==expected and (expected!='pass' or data['coverage']['mapped_anchors']>0),
                'key result mismatch')
        return dict(receipt,child=TOPO,object=data['object'],status=expected,
                    differences=len(data['issues']),gaps=len(data['evidence_gaps']),
                    candidate_sha256=data['candidate_sha256'],
                    next='resolve_changes' if expected=='fail' else 'review_mapping_and_playback')
    if data['operation']=='plan':
        require(set(files)=={'plan.json'},'missing or unexpected topology plan files')
        plan=read(folder/'plan.json')
        expected='blocked' if plan['blocked'] else ('needs_review' if plan['actions'] else 'no_safe_candidate')
        require(plan['schema']==data['schema'] and plan['operation']=='plan' and
                plan.get('method')==data.get('method') and plan['blocked']==data['blocked'] and
                plan['object']==data['object'] and plan['input_sha256']==data['input_sha256']
                and expected==data['status'] and len(plan['actions'])==data['candidate_actions']
                and plan['region_faces']==data['region_faces'],'stale plan')
        return dict(receipt,child=TOPO,object=data['object'],status=expected,
                    sample_only=bool(data.get('sample_only')),blocked=plan['blocked'],
                    next='review_actions' if expected=='needs_review' else 'manual_retopology_review')
    require(data['operation']=='trial' and data['status']=='candidate_ready' and
            {'candidate.blend','changes.json'}<=files.keys(),'no verified candidate')
    changes=read(folder/'changes.json')
    require(changes['candidate_sha256']==files['candidate.blend'] and
            changes.get('sample_only',False)==data.get('sample_only',False) and
            set(changes['changed_faces']) <= set(changes['region_faces']) and
            changes['reopened_object']==data['object'] and changes['changed_faces']
            and all(changes[k]==data[k] for k in ('changed_faces','triangle_budget_before',
                    'triangle_budget_after','downstream_recheck')),'candidate evidence mismatch')
    return dict(receipt,child=TOPO,object=data['object'],candidate_sha256=files['candidate.blend'],
                status='needs_visual_review',sample_only=bool(changes.get('sample_only')),
                next='check_surface_deformation_uv_and_target',
                downstream_recheck=changes['downstream_recheck'])


def handback(report, source, candidate=None, fit_target=None):
    data=read(report)
    expected = names.FIT_REPORTS.get(data['schema'])
    if fit_target is not None:
        require(fit_target == expected, '拟合目标与报告类型不符')
    if data['schema'] == pcme.SCHEMA:
        return pcme.handback(report, source, candidate)
    if expected:
        require(isinstance(data.get('fit_scope'), dict) and data['fit_scope'].get('fit_target') == expected
                and data.get('fit_target', expected) == expected,
                '缺少同侧拟合保护记录或目标冲突，请从原件重新核对')
        receipt = fit_handback(data, report, source, candidate)
        require(receipt.get('fit_target') == expected and receipt.get('child') == FIT
                and receipt.get('signoff', 'missing') is None, '专项交回的拟合目标或签收状态不符')
        return dict(receipt, operation=data['fit_scope']['operation'],
                    active_object=data['fit_scope']['active_object'],
                    protected_object=data['fit_scope']['protected_object'])
    return other_handback(data, report, source, candidate)


def fit_handback(data, report, source, candidate):
    if data['schema']=='daps.stature-fit.1':
        folder=SKILLS/FIT/'scripts'
        require((folder/'stature_report.py').is_file(), 'missing stature checker')
        sys.path.insert(0,str(folder))
        try:
            from stature_report import handback as stature_handback
            return stature_handback(report,source,candidate)
        finally:
            sys.path.pop(0)
    if data['schema']=='daps.identity-fit.1':
        folder=SKILLS/FIT/'scripts'
        require((folder/'identity_report.py').is_file(), 'missing identity checker')
        sys.path.insert(0,str(folder))
        try:
            from identity_report import handback as identity_handback
            return identity_handback(report,source,candidate)
        finally:
            sys.path.pop(0)
    if data['schema']=='daps.base-fit.1':
        folder = SKILLS/FIT/'scripts'
        require((folder/'fit_contract.py').is_file(), 'missing base mesh fitting checker')
        sys.path.insert(0,str(folder))
        try:
            from fit_contract import handback as body_handback
            return body_handback(report,source,candidate)
        finally:
            sys.path.pop(0)


def other_handback(data, report, source, candidate):
    if data['schema']=='daps.uv.dynamic.1':
        folder = SKILLS/UV/'scripts'
        require((folder/'dynamic_delivery.py').is_file(), 'missing dynamic UV checker')
        sys.path.insert(0, str(folder))
        try:
            from dynamic_delivery import handback as dynamic_handback
            return dynamic_handback(report, source, candidate)
        finally:
            sys.path.pop(0)
    if data['schema']=='daps.pick.review.1':
        require(candidate is None and source.suffix.lower()=='.blend' and sha(source)==data['source_sha256'],
                'source blend changed or wrong input')
        require(data['object'] and data['report']['binding']['object'].rsplit('#',1)[0]==data['object'],
                'selection object mismatch')
        require(selection.digest([data['source_sha256'],data['object'],data['report']])==data['digest'],
                'selection envelope changed')
        return dict(selection.review(data['report']),object=data['object'],source_checked=True)
    if data['schema'] in ('daps.assessment.1','daps.topology.1','daps.keys.1','daps.pose-pair.1','daps.rig.1',
                          'daps.motion.1','daps.follow.1','daps.physics.1'):
        return intake_handback(report, data, source, candidate)
    if data['schema']=='daps.live2d.runtime.1':
        return runtime_handback(report,data,source)
    require(data['schema'] in ('daps.uv.build.1','daps.uv.verify.1','daps.mesh.result.1'), 'expected child report')
    require(data['status']=='needs_visual_review' and data['signoff'] is None,
            'incomplete check or unexpected signoff')
    require(sha(source)==data['input_sha256'], 'source blend changed')
    files=data['files']
    folder=report.parent.resolve()
    for rel,digest in files.items():
        file=(folder/rel).resolve()
        require(folder in file.parents and file.is_file() and sha(file)==digest, 'missing or changed output: '+rel)
    if data['schema']=='daps.mesh.result.1':
        return mesh_handback(data,report,folder)
    facts=data['model']
    require(facts['faces']>0 and sum(x['faces'] for x in facts['materials'])==facts['faces']
            and facts['uv_sha256'] and facts['appearance_sha256'], 'incomplete coverage')
    if data['schema']=='daps.uv.build.1':
        require('model.blend' in files and data['reopened'] is True, 'missing reopened model')
        images={v for k,v in files.items() if k.startswith('Textures/')}
    else:
        images=set()
        for rel,digest in data['external_images'].items():
            require(sha(source.parent/rel)==digest,'external image changed since verify')
            images.add(digest)
    for mat in facts['materials']:
        for image in (mat['base'],mat['orm']):
            if image and image['stored']!='packed':
                require(image['sha256'] in images,'missing verified texture')
    if 'compared' in data:
        require(data['compared']['equal'] is True, 'unresolved comparison')
    return dict(parent='daps', child=UV, stage='P09', status='needs_visual_review',
                checked_report_sha256=sha(report), input_sha256=data['input_sha256'],
                object=facts['object'], faces=facts['faces'], verified_files=len(files),
                uv_sha256=facts['uv_sha256'], appearance_sha256=facts['appearance_sha256'],
                warnings=facts['warnings'], next='review_images_and_materials', signoff=None)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf8')
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd', required=True)
    project_cli = _project_module()
    if project_cli:
        project_cli.register(sub)
    pcme.register(sub)
    sub.add_parser('list', help='列出总线内置项目功能、专项技能和可选工具')
    if library:
        library.register(sub, OWNERS)
    q=sub.add_parser('scope', help='按资产或部位建议制作深度，不分派任务', allow_abbrev=False)
    q.add_argument('--item', action=_ScopeValue, help='资产或部位名，只用于标识')
    q.add_argument('--impact', action=_ScopeValue, choices=IMPACT, help='阻断使用或交付 / 关键表现 / 陪衬，只影响优先建议')
    q.add_argument('--driver-depth', action=_ScopeValue, choices=DEPTHS, help='仅转述驾驶员明确指定的制作深度')
    q.add_argument('--driver-priority', action=_ScopeValue, help='仅转述驾驶员明确指定的顺序，未指定留空')
    q.add_argument('--tight-budget', action='store_true', help='时间或成本受限，提示可选取舍')
    for name, options in SCOPE.items():
        q.add_argument('--'+name, action=_ScopeValue, choices=options, help=' / '.join(row[1] for row in options.values()))
    q=sub.add_parser('plan', allow_abbrev=False)
    q.add_argument('--fit-target', action=_ScopeValue, choices=('head','body'), help='一次只拟合头或身体')
    q.add_argument('--topology-scope', action=_ScopeValue, choices=names.TOPOLOGY_SCOPES,
                   help='仅用于 topology-plan，默认整个目标。角色全身用 full-body，明确局部用 local')
    q.add_argument('--lang', choices=('zh', 'en'), default='zh', help='Language for the practical method')
    q.add_argument('task', type=names.task_name, choices=TASKS)
    if library:
        q.add_argument('--stage', type=str.upper, choices=library.STAGES, help='关联当前阶段的方法和 PCME 可用操作')
    q.add_argument('--start', choices=STARTS, help='character-start 的现有输入，未指定时先核对已有资料')
    q.add_argument('--available', nargs='+', choices=TOOLS, default=[])
    for opt in ('live','annotation','surface','busy'):
        q.add_argument('--'+opt,action='store_true')
    q=sub.add_parser('observe')
    q.add_argument('packet',type=Path)
    q=sub.add_parser('handback', allow_abbrev=False)
    q.add_argument('--fit-target', action=_ScopeValue, choices=('head','body'), help='校验本轮拟合目标')
    q.add_argument('report',type=Path)
    q.add_argument('--source',type=Path, required=True)
    q.add_argument('--candidate',type=Path,help='required for PCME edits, base fit, shape key, rig, motion, physics, dynamic UV or deformation comparison')
    opts=vars(p.parse_args())
    cmd=opts.pop('cmd')
    lang=opts.pop('lang', 'zh') if cmd in ('kb', 'route', 'plan') else 'zh'
    try:
        if cmd=='list':
            answer=inventory()
        elif cmd=='pcme' and opts['action']=='workflows':
            require(library is not None, '缺少 DAPS 本地工序表')
            answer=pcme.workflows(OWNERS, library.route_map()['tasks'], skill_version,
                                  task=names.task_name(opts['task']) if opts['task'] else None,
                                  skill=names.owner(opts['skill']) if opts['skill'] else None,
                                  stage=opts['stage'].upper() if opts['stage'] else None, show_all=opts['show_all'])
        elif cmd=='pcme':
            answer=pcme.run(**opts)
        elif cmd=='kb-check':
            answer=library.validate(OWNERS)
        elif cmd in ('kb','route'):
            answer=library.query(OWNERS,**opts)
            for item in (answer.get('primary'), answer.get('assessment'), *answer.get('collaboration', ()),
                         *answer.get('alternatives', ()), *answer.get('inspect_separately', ())):
                host_choice(item)
        elif cmd=='scope':
            answer=scope(**opts)
        elif cmd=='project':
            answer=project_cli.run(opts, CHILDREN, handback)
            if isinstance(answer, str):
                print(answer)
                return
        elif cmd=='observe':
            answer=observations(read(opts['packet']))
        elif cmd=='handback':
            answer=handback(**opts)
        else:
            answer=plan(**opts)
        if lang == 'en' and library:
            library.english_methods(answer)
        if cmd == 'plan' and lang == 'en' and answer.get('state') == 'refer_child' and answer.get('notes'):
            if answer['task']=='assess':
                answer['notes'][-1] = (
                    'Read-only. Use scripts/assess.py for structure, spacing, flow and deformation. '
                    'Use scripts/review.py for matched regions, neighbors, interfaces and motion. '
                    'Review the full-body cage separately. Keep warnings for pending shape keys, UVs and weights. '
                    'Mark missing evidence untested. Do not edit, start production or sign off.')
            elif answer['task']=='topology-check':
                answer['notes'] = [
                    'Read-only. Prefer quads in the editable source. Review necessary triangles separately '
                    'from evaluated and export triangulation.',
                    'Use references/flow-check.en.md and scripts/flow_check.py to inspect spacing and welds. '
                    'Compare the same bends with references/joint-check.en.md and scripts/joint_check.py. '
                    'Use scripts/rebuild_check.py for budgets and surface errors on a rebuild. '
                    'For edits use scripts/edit_check.py and locate suspect faces with mesh-check.']
            elif answer['task']=='topology-plan':
                local = answer.get('topology_scope')=='local'
                answer['notes'] = [
                    'Prefer quads in the editable source. Document necessary triangles, their location and motion checks. '
                    'Keep evaluated and exported counts separate. Preserve the original.',
                    'Follow references/rebuild.en.md and references/body-flow.en.md. Build on the high-resolution '
                    'surface and preserve details. Weld retained patches on continuous skin, match spacing and direction, '
                    'protect intentional openings and add support at bends. '
                    + ('Limit repairs to the requested region and protect its boundary, keys and drivers.' if local else
                       'For characters cover the full body. For other assets stay within the requested target. '
                       'Review the raw cage, subdivision preview and trial bends first. '
                       'Restore shape keys and drivers after cage approval, then verify UVs, weights and actual motion.'),
                    'Use plan assess --stage P08 and assess.py on the source and reopened candidate. '
                    'Check original defects, neighbors, interfaces, motion and dependencies with review.py. '
                    'Use references/flow-check.en.md and references/joint-check.en.md for matching poses. '
                    'Mark missing evidence untested. Counts alone cannot establish approval.']
        if cmd == 'plan' and lang == 'en' and answer.get('child') in (RIG, ANIM, PHYSICS):
            translations = {rule['zh']:rule['en'] for rule in (FULL_DYNAMICS_POLICY, MOTION_POLICY, LIVE_BONE_POLICY, *RIG_STEPS.values(), *MOTION_STEPS.values())}
            answer['notes'] = [translations.get(s, s) for s in answer.get('notes', [])]
        if cmd in ('kb', 'route'):
            primary = (answer.get('primary') or {}).get('skill')
            if primary in (ANIM, PHYSICS):
                answer['notice'] = FULL_DYNAMICS_POLICY[lang] + ' ' + answer['notice'] + ' ' + MOTION_POLICY[lang]
                if primary == PHYSICS:
                    answer['notice'] += ' ' + LIVE_BONE_POLICY[lang]
        print(json.dumps(answer,ensure_ascii=False,indent=2,allow_nan=False))
    except (KeyError,ValueError,TypeError,OSError,IndexError,AttributeError,OverflowError,subprocess.TimeoutExpired,RuntimeError,ImportError,EOFError) as exc:
        p.error(str(exc))


if __name__=='__main__':
    main()
