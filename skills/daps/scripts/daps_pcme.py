"""Optional local PCME host binding. Planning never opens an engine or imports its SDK."""
import ast
import json
import os
from pathlib import Path
import sys

from daps_geometry import PAIR_PARTS, SINGLE_PARTS
import daps_pcme_tools as native_tools

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
SCHEMA = 'daps.pcme.edit.1'
EDITS = {'mesh': 'daps-general-modeling', 'model': 'character-modeling',
         'hair-model': 'character-modeling', 'mesh-fix': 'daps-mesh-repair',
         'topology-trial': 'daps-topology-optimization',
         'unwrap':'daps-uv-texture', 'paint':'daps-uv-texture',
         'rig':'daps-rigging', 'controls':'daps-character-controls', 'animate':'daps-animation',
         'ta':'daps-technical-art'}
RIG_TASKS = ('rig','controls','animate')
# Keep the rules at the DAPS boundary. A PCME operation alone cannot certify a production stage.
PARTS = ('uv', 'rig', 'shapes')
INSPECTIONS = tuple(SINGLE_PARTS)
PAIRS = tuple(PAIR_PARTS)
SUPPLEMENT = {'reference', 'physics', 'physics-check', 'controls-check', 'motion-check', 'verify'}
READS = {'pick', 'ta-check', *INSPECTIONS, *PAIRS, *SUPPLEMENT}
MODELING = ('P02','P03','P04','P05','P06','P07','P08')
WRITE_STAGES = {
    'mesh': MODELING, 'model': MODELING, 'hair-model': ('P06',),
    'mesh-fix': ('P03','P04','P06','P07','P08'), 'topology-trial': ('P04','P07','P08'),
    'unwrap': ('P09',), 'paint': ('P10',),
    'ta': ('P10',),
    'rig': ('P11',), 'controls': ('P11',), 'animate': ('P13',),
}
VALID_STAGES = sorted(set().union(*WRITE_STAGES.values()))


def stage_compatible(live):
    table = live.get('daps_stages')
    return (live.get('daps_stage_required') is True and isinstance(table,dict)
            and table.keys() == WRITE_STAGES.keys()
            and all(table[k] in (values,list(values)) for k,values in WRITE_STAGES.items()))


# Same task, different evidence. Do not offer a mesh write at kickoff, animation or delivery review.
REVIEW = {
    ('ta','P06'):'material-readback', ('ta','P09'):'material-readback',
    ('ta-check','P10'):'material-readback', ('ta-check','P14'):'material-readback',
    ('rig','P04'): 'rig-check', ('rig','P05'): 'rig-check', ('rig','P12'): 'rig-check',
    ('animate','P12'): 'rig-check',
    ('model','P00'): None, ('model','P01'): 'shape-review', ('model','P09'): 'diagnose',
    ('model','P10'): 'material-readback', ('model','P11'): 'rig-check', ('model','P12'): 'key-compare',
    ('model','P13'): 'rig-check', ('model','P14'): 'material-readback', ('model','P15'): 'character-review',
    ('topology-trial','P14'): 'topology-check', ('paint','P09'): 'diagnose',
}
RECHECK = {
    'mesh': 'shape-review', 'model': 'character-review', 'hair-model': 'hair-review',
    'mesh-fix': 'mesh-check', 'topology-trial': 'topology-check',
    'unwrap':'diagnose', 'paint':'material-readback',
    'ta':'material-readback',
    'rig':'rig-check', 'controls':'rig-check', 'animate':'rig-check',
}
# Concise machine-readable boundaries are shared by plan, direct Skill calls and the offline matrix.
EVIDENCE = {
    'reference': ('reference_registration_and_outline', 'source_images_and_artist_alignment'),
    'physics': ('all_chain_measurements_and_contacts', 'original_solver_and_feedback'),
    'physics-check': ('all_chain_measurements_and_contacts', 'original_solver_and_settling'),
    'controls-check': ('pose_and_deform_groups', 'original_controls_poles_and_reset'),
    'motion-check': ('clip_sample_and_all_chain_contacts', 'original_motion_and_playback'),
    'verify': ('uv_quality_and_material_channels', 'target_import_and_render'),
    'pick': ('selection_and_locks', 'second_view_and_intent'),
    'assess': ('rest_mesh_and_key_coverage', 'deformation_and_motion'),
    'base-register': ('template_layout_and_dependencies', 'neck_and_body_landmarks'),
    'base-check': ('protected_displacement_and_dependencies', 'socket_contact_and_motion'),
    'mesh-check': ('polygon_connectivity', 'loose_edges_and_design_intent'),
    'topology-check': ('polygon_connectivity', 'joint_bends_and_flow'),
    'topology-plan': ('polygon_baseline_and_dependencies', 'rebuild_scope_and_cage_review'),
    'shape-review': ('selected_projection_sections', 'aligned_reference_and_clearance'),
    'hair-study': ('connectivity_and_uv_charts', 'layer_identity_and_binding'),
    'hair-review': ('selected_strand_sections', 'ordered_strip_twist_and_motion'),
    'character-review': ('target_and_protected_motion', 'matched_views_and_deformation'),
    'key-compare': ('relative_key_deltas_and_weights', 'drivers_combinations_and_return'),
    'rig-check': ('deform_weight_coverage', 'original_rig_controls_and_pose'),
    'diagnose': ('signed_uv_area_and_tile_bounds', 'overlap_padding_and_bake'),
    'ta-check': ('stored_material_channels', 'render_and_target_import'),
    'material-readback': ('stored_material_channels', 'render_and_target_import'),
}
CHANNELS = ('codex', 'claude', 'agy', 'dsh', 'desktop', 'test')


def can_edit(task, stage):
    return task in EDITS and stage in WRITE_STAGES[task]


def procedure(task, stage):
    """Describe only the geometry work owned by this adapter. Never infer a right to write."""
    if task not in READS and task not in EDITS:
        return dict(stage=stage, access='specialist_only', inspection=None)
    write = can_edit(task, stage)
    mode = RECHECK[task] if write else REVIEW.get((task, stage), task if task in READS else None)
    if task=='ta-check':mode='material-readback'
    proof, remaining = EVIDENCE.get(mode, ('rest_inventory', 'scope_and_budget'))
    if task in SUPPLEMENT:
        mode = {'verify':'material-readback', 'controls-check':'rig-check', 'motion-check':'rig-check'}.get(task)
    if task in ('ta','ta-check'):
        if write:proof='studio_replay_and_first_frame'
        remaining='matched_frames_and_target_import'
    if task in RIG_TASKS:
        remaining={'rig':'deformation_and_bind_review','controls':'endpoints_poles_and_reset',
                   'animate':'full_solver_and_motion_review'}[task]
    if task == 'model' and stage in ('P11','P12','P13','P14','P15'):
        remaining = {'P11':'rig_pose_and_weights', 'P12':'expressions_drivers_and_reset',
                     'P13':'motion_with_all_original_chains', 'P14':'source_export_reimport_and_target',
                     'P15':'delivery_and_artist_review'}[stage]
    return dict(stage=stage, supplemental=task in SUPPLEMENT, access='candidate_only' if write else
                ('selection_only' if task == 'pick' else 'read_only'),
                inspection=None if write or mode == 'pick' else mode, recheck=mode if write else None,
                evidence=proof, remaining=remaining, pair=mode in PAIRS)


def inspection_command(mode):
    if mode in PAIRS:
        # Compare the original selection against the same stable IDs, never a candidate-defined mask.
        return 'pcme geometry --source <source.pcme> --candidate <candidate.pcme> --inspect ' + mode
    cmd = 'pcme geometry --revision <revision>'
    return cmd + (' --inspect ' + mode if mode else '')


def workflows(owners, stages, versions, *, task=None, skill=None, stage=None, show_all=False):
    """Explicit drill-down, with a small default summary and no SDK import or network access."""
    if (task and task not in owners) or (skill and skill not in owners.values()):
        raise ValueError('工序或专项不存在')
    counts, rows = {}, []
    for key, owner in owners.items():
        if (task and key != task) or (skill and owner != skill):
            continue
        options = stages[key] or [None]
        if stage and stage not in options:
            continue
        spec = procedure(key, stage or options[0])
        access = spec['access']
        counts[access] = counts.get(access, 0) + 1
        if task or skill or stage or show_all:
            row = dict(task=key, skill=owner, version=versions(owner), **spec)
            if not stage:
                row['stages'] = stages[key]
                if key in EDITS:
                    row['write_stages'] = [s for s in options if can_edit(key,s)]
            row['plan'] = 'plan ' + key + (' --stage ' + spec['stage'] if spec['stage'] else '')
            rows.append(row)
    if not counts:
        raise ValueError('没有符合专项和阶段的工序')
    return dict(schema='daps.pcme.workflows.1', version=versions('daps'), tasks=sum(counts.values()),
                access=counts, stage=stage, procedures=rows, scope='geometry_stage_only',
                host=capabilities(), live_requests=0, signoff=None)


def location():
    """Configured by the operator, never by the task, asset, report or current directory."""
    raw = os.environ.get('DAPS_PCME_ROOT') or os.environ.get('PCME_APP')
    if raw:
        p = Path(raw)
        if not p.is_absolute():
            raise ValueError('DAPS_PCME_ROOT 必须是本机 SDK 绝对路径')
    else:
        # Optional workspace declaration next to a local Skills checkout. Not part of the distribution.
        if len(SKILLS.parents) < 2:
            return None
        base = SKILLS.parents[1]
        marker = base / '.daps-pcme.json'
        if not marker.is_file():
            return None
        if marker.resolve() != marker or marker.stat().st_size > 2048:
            raise ValueError('PCME 工作区声明无效')
        cfg = json.loads(marker.read_text(encoding='utf-8-sig'))
        if cfg.get('schema') != 'daps.local.pcme.1':
            raise ValueError('PCME 工作区声明版本错误')
        rel = Path(cfg['root'])
        if rel.anchor or '..' in rel.parts:
            raise ValueError('PCME 目录必须位于当前工作区')
        p = base / rel
        if not p.resolve().is_relative_to(base):
            raise ValueError('PCME 目录超出工作区')
    if str(p).startswith(('//', chr(92)*2)) or p.resolve() != p:
        raise ValueError('请指定本机实际 PCME 目录')
    return p


def installed(p):
    return bool(p and all((p / n).is_file() and (p / n).resolve() == p / n
                          for n in ('pcme_sdk.py', 'pcme_geometry.py', 'lib/daps_receipt.py')))


def capabilities():
    p = location()
    version = None
    if installed(p):
        entry = p / 'lib' / '__init__.py'
        if entry.is_file() and entry.resolve() == entry and entry.stat().st_size <= 16384:
            for item in ast.parse(entry.read_text(encoding='utf-8-sig')).body:
                if (isinstance(item, ast.Assign) and any(getattr(k,'id','')=='VERSION' for k in item.targets)
                        and isinstance(item.value, ast.Constant) and isinstance(item.value.value, str)):
                    version = item.value.value
    return dict(configured=p is not None, installed=installed(p), sdk_version=version, protocol='native/v1',
                geometry='pcme.geometry.1', receipt=SCHEMA, live_probe=False, stage_required=True,
                native_commands=list(native_tools.COMMANDS),
                studio='pcme.studio/1' if installed(p) and (p/'lib/stage_tools.py').is_file() else None,
                rig='pcme.rig/1' if installed(p) and (p/'lib/rig_tools.py').is_file() else None,
                edit=sorted(EDITS), read=sorted(READS), priority=['pcme', 'blender'],
                inspections=list(INSPECTIONS), comparisons=list(PAIRS))


def specialist(skill, tasks):
    """Which part can consume PCME data, and what evidence still needs its own host."""
    inputs = {
        'character-reference':'reference_images', 'daps-live2d':'live2d_project',
        'daps-technical-art':'render_and_settings', 'daps-physics-tuning':'original_solver',
        'daps-animation':'original_rig_and_solver', 'daps-character-controls':'original_rig_and_controls',
        'daps-rigging':'original_rig', 'daps-base-mesh-fitting':'protected_base_pair',
        'daps-uv-texture':'material_and_uv_workflow',
    }
    return dict(read=sorted(READS.intersection(tasks)), edit=sorted(EDITS.keys() & set(tasks)),
                geometry_only=not set(tasks).intersection((*RIG_TASKS,'ta','ta-check',*SUPPLEMENT)), specialist_input=inputs.get(skill,'specialist_working_copy'),
                automatic_handoff=False)


def choose(task, available):
    if task not in READS and task not in EDITS:
        return False
    # Explicit tool lists restrict planning. A broken configured host cannot trigger a silent fallback.
    return 'pcme' in available if available else location() is not None


def route(task, state, busy=False, annotation=False, surface=False, stage=None):
    spec = procedure(task, stage)
    writable = spec['access'] == 'candidate_only'
    host = capabilities()
    steps = []
    def add(operation, access, interface):
        steps.append(dict(operation=operation, owner='PCME', access=access, interface=interface))
    add('pcme_context', 'observe', 'pcme status')
    if not host['installed']:
        state = 'unavailable'
    elif busy:
        state = 'reread_before_write'
    elif annotation:
        # A Blender viewport coordinate is not a PCME stable point/shot.
        state = 'reselect'
    elif state not in ('unavailable', 'reread_before_write', 'reselect'):
        if task not in ('reference','physics','physics-check'):
            add('pcme_geometry', 'observe', inspection_command(spec['inspection']))
        if task == 'reference':
            add('pcme_reference','observe','pcme reference --revision <revision> --pairs <landmarks_json>')
        if task in ('physics','physics-check','motion-check','animate'):
            add('pcme_physics','observe','pcme physics --revision <revision> --clip <clip> --frame <frame>')
            steps[-1].update(all_original_chains=True, original_solver_required=True)
        if task in ('controls-check','motion-check'):
            query='pose' if task=='controls-check' else 'sample --clip <clip> --frame <frame>'
            add('pcme_pose','observe','pcme rig --revision <revision> --query '+query)
        if task in ('diagnose','verify') or spec['inspection']=='diagnose':
            add('pcme_uv_quality','observe','pcme uv --revision <revision> --query quality --scope all --resolution <pixels> --gap <pixels>')
        if task in ('mesh','model','mesh-fix','hair-model','topology-trial','pick','shape-review','hair-review','assess'):
            add('pcme_display','observe','pcme display --revision <revision>')
            add('pcme_tools','observe','pcme tools --revision <revision> --task foundation')
            add('pcme_scan','observe','pcme scan --revision <revision> --mode auto --layers all')
        if task in ('ta','ta-check'):
            add('pcme_studio','observe','pcme studio --revision <revision> --query summary')
        if surface or task == 'pick':
            add('pcme_surface', 'observe', 'Geometry.surface / Client.camera')
        if writable or task == 'pick':
            add('pcme_regions', 'observe', 'pcme regions --revision <revision>')
            add('pcme_select', 'selection', 'pcme select --revision <revision> --name <region>')
        if writable:
            suffix = ' --stage '+stage if stage else ''
            action=' --stage-steps <json>' if task=='ta' else ' --code <program>'
            if task in RIG_TASKS:
                add('pcme_rig','observe','pcme rig --revision <selection_revision> --query bones')
                action=' --rig-steps <json>'
            if task in ('unwrap','paint'):
                add('pcme_uv', 'observe', 'pcme uv --revision <selection_revision> --query quality')
                action=' --preset '+('uv_unwrap' if task=='unwrap' else 'texture_paint')+' --tool-version 1 --params <json>'
            add('pcme_trial', 'preview', 'pcme edit --task '+task+suffix+' --revision <selection_revision>'+action)
            if task in native_tools.FOUNDATION_TASKS:
                steps[-1]['foundation'] = dict(
                    tools=[k for k,v in native_tools.EDIT_TOOLS.items() if task in v],
                    preview='pcme foundation --task '+task+suffix+' --revision <selection_revision> --tool <tool> --params <json>')
            if task=='ta':
                steps[-1]['studio']=dict(require='pcme.studio/1',stage=stage,
                    inspect='pcme studio --revision <selection_revision> --candidate <candidate> --query render --preview',
                    review=['materials','sample','particles','render'],all_original_chains=True)
            if task in RIG_TASKS:
                steps[-1]['rig']=dict(require='pcme.rig/1',stage=stage,
                    inspect='pcme rig --revision <selection_revision> --candidate <candidate> --query pose',
                    review=['weights','pose','sample','physics'],all_original_chains=True)
            if task=='topology-trial' and stage in WRITE_STAGES[task] and (location()/'lib/sculpt_tools.py').is_file():
                steps[-1]['sculpt']=dict(require='pcme.sculpt/1',writeback='modifier_apply',
                    layer_preview='pcme sculpt-layer --stage '+stage+' --revision <selection_revision> --steps <json>',
                    inspect='pcme sculpt --revision <selection_revision> --query keys --candidate <candidate>',
                    layer_and_writeback_separate=True)
            add('pcme_commit', 'candidate_only', 'pcme apply'+suffix+' --revision <selection_revision> --candidate <candidate>')
            add('pcme_replay', 'independent_check', 'handback <report> --source <source.pcme> --candidate <candidate.pcme>')
            steps[-1]['recheck'] = spec['recheck']
    can_offer = any(s['operation'] == 'pcme_trial' for s in steps)
    return dict(host='pcme', state=state, native=dict(installed=host['installed'], sdk_version=host['sdk_version'], live_probe=False,
                geometry=host['geometry'], task=task, access='candidate_only' if can_offer else (
                    'selection_only' if any(s['operation']=='pcme_select' for s in steps) else 'read_only'),
                automatic_fallback=False, receipt=SCHEMA if can_offer else None,
                scope='geometry_stage_only', signoff=None, **{k:v for k,v in spec.items() if k!='access'}), steps=steps)


def sdk():
    root = location()
    if not installed(root):
        raise ValueError('未配置适配版 PCME，请设置 DAPS_PCME_ROOT，禁止自动切换宿主写入')
    for name in ('lib', 'pcme_sdk', 'pcme_geometry'):
        if name in sys.modules:
            file = getattr(sys.modules[name], '__file__', None)
            if not file or not Path(file).resolve().is_relative_to(root):
                raise ValueError('已加载不同来源的 SDK，请使用独立 Python 进程')
    if str(root) not in sys.path[:1]:
        sys.path.insert(0, str(root))
    try:
        import pcme_sdk
        from pcme_geometry import Geometry, SCHEMA as geometry
        from lib.daps_receipt import SCHEMA as receipt, TASKS
    except ModuleNotFoundError as exc:
        raise ValueError(f'PCME 运行依赖不全，缺少 {exc.name}。请用已安装 {root / "requirements.txt"} 的 Python 3.12 x64。') from exc
    if pcme_sdk.VERSION != 1 or geometry != 'pcme.geometry.1' or SCHEMA != receipt or EDITS != TASKS:
        raise ValueError('PCME 与 DAPS 的协议或工序表不一致')
    return pcme_sdk, Geometry


def handback(report, source, candidate):
    sdk()
    from lib.daps_receipt import verify
    from daps_geometry import compare, recheck
    pages = []
    def capture(a, b, **opts):
        pages.extend((a, b))
        return compare(a, b, **opts)
    result = verify(report, source, candidate, compare=capture)
    stage = result.get('stage')
    if stage is not None and (not can_edit(result.get('task'), stage) or result.get('stage_verified') is not True):
        raise ValueError('交回工序与试改阶段不符')
    if stage is None:
        engine = tuple(int(x) for x in result['engine'].split('.'))
        if engine >= (1,6,0) or result.get('stage_verified'):
            raise ValueError('新版 PCME 回执必须带经过核实的阶段')
        result.update(stage=None, stage_verified=False, stage_warning='legacy_stage_unverified')
    if (result.get('schema') != SCHEMA or result.get('child') != EDITS.get(result.get('task'))
            or result.get('signoff', False) is not None or not result.get('replayed')
            or not (SKILLS / result['child'] / 'SKILL.md').is_file()):
        raise ValueError('专项、回放或签收状态与 PCME 工序不符')
    review = result.get('geometry', {})
    if review.get('lost') or review.get('guard') is False or (
            review.get('guard') is None and review.get('metric_check') != 'scale_unknown'):
        raise ValueError('DAPS 几何复查未通过，请保留现场，核对依赖、保护范围和位移上限。' +
                         ', '.join(review.get('issues', [])[:6]))
    mode = RECHECK[result['task']]
    result['recheck'] = recheck(mode, *pages, review)
    if result['task']=='ta':
        proof=result['change']['studio']
        if not proof['preserved_surface'] or proof['schema']!='pcme.studio/1' or not proof['shading']['preview']:
            raise ValueError('技术美术工序缺少同镜头重放证据')
        result['recheck']['studio']=proof
    if result['task'] in RIG_TASKS:
        proof=result['change']['rig']
        if not proof['preserved_surface'] or proof['schema']!='pcme.rig/1':
            raise ValueError('绑定工序缺少独立重放证据')
        result['recheck']['rig']=proof
    result['remaining'] = procedure(result['task'],stage)['remaining'] if stage else 'verify_legacy_stage'
    return result


class Adapter:
    """Use an existing engine. This never starts a second writer or takes over the driver."""
    def __init__(self, client=None, actor='codex'):
        module, _ = sdk()
        self.client = client if client is not None else module.Client(actor=actor)

    def status(self):
        info = capabilities()
        try:
            running = self.client.capabilities()
            frame = self.client.focus()
        except (FileNotFoundError, ConnectionRefusedError):
            return dict(info, version=None, available=False, action='pcme launch', signoff=None)
        if running.get('engine') != 'pcme' or any(running.get(k)!=info[k] for k in ('protocol','geometry','receipt','edit')):
            raise ValueError('在线宿主和本地 SDK 的几何或回执协议不匹配')
        features = {k:running.get(k) for k in ('tools','foundation','display','scan','reference','physics','daps_stage_required','daps_stages')}
        features['stage_compatible'] = stage_compatible(running)
        return dict(info, **features, version=running['version'], live_probe=True, available=frame.get('available', False),
                    context=frame, revision=frame.get('revision'), sculpt=running.get('sculpt'),rig=running.get('rig'),studio=running.get('studio'), signoff=None)

    def geometry(self, revision, *parts, rings=None):
        return self.client.geometry(revision, *parts, rings=rings)

    def inspect(self, revision, task, *, rings=None):
        from daps_geometry import inspect, required
        if task not in INSPECTIONS:
            raise ValueError('该工序没有原生几何检查')
        page = self.geometry(revision, *required(task), rings=rings)
        return dict(page.summary(), inspection=inspect(page, task))

    def regions(self, revision, *, query='', start=0, limit=8):
        if type(start) is not int or start < 0 or type(limit) is not int or not 1 <= limit <= 16:
            raise ValueError('请提供非负起点和 1 到 16 的条数')
        result = self.client.observe(revision, 'regions', query=query, start=start, limit=limit)
        return dict(revision=revision, start=start, found=result['found'], items=[
            {k:row[k] for k in ('name','label','category','count','branch') if k in row}
            for row in result['items']])

    def select(self, revision, **target):
        return self.client.select(revision, **target)

    def write_capabilities(self, task=None):
        if task and not (SKILLS / EDITS[task] / 'SKILL.md').is_file():
            raise ValueError('此工序缺少可写的 DAPS 专项')
        live = self.client.capabilities()
        if not stage_compatible(live) or live.get('edit') != sorted(EDITS):
            raise ValueError('PCME 在线工序阶段表与 DAPS 不一致，请更新配套 SDK 与引擎')
        return live

    def sculpt_layer(self, revision, *, stage, steps, apply=False, request_id=None):
        """Keep the base intact. The separate modifier_apply DAPS edit owns the mesh receipt."""
        if stage is None or not can_edit('topology-trial',stage):
            raise ValueError('雕刻层仅开放于拓扑可写阶段')
        if self.write_capabilities('topology-trial').get('sculpt')!='pcme.sculpt/1':
            raise ValueError('该 PCME 版本没有原生雕刻，保留原工程')
        result=self.client.sculpt_batch(revision,steps,apply=apply,**(
            {'request_id':request_id} if request_id is not None else {}))
        if result.get('applied') and (result.get('modifier',{}).get('baked') is not False or result.get('saved')):
            raise ValueError('雕刻层没有独立于写回')
        return result

    def edit(self, revision, *, task='mesh', stage=None, **params):
        if not can_edit(task, stage):
            raise ValueError('该 DAPS 工序或阶段不允许几何编辑')
        live = self.write_capabilities(task)
        if task=='topology-trial' and params.get('preset')=='modifier_apply':
            params.setdefault('tool_version',1)
        if task=='ta':
            if live.get('studio')!='pcme.studio/1' or task not in live.get('edit',[]):
                raise ValueError('本机 PCME 缺少镜头原生接口')
            if 'preset' in params:params.setdefault('tool_version',1)
            elif 'stage_steps' not in params:raise ValueError('技术美术需要 --preset 或 --stage-steps')
        if task in RIG_TASKS:
            if live.get('rig')!='pcme.rig/1' or task not in live.get('edit',[]):
                raise ValueError('本机 PCME 缺少绑定工序原生接口')
            if 'preset' in params:params.setdefault('tool_version',1)
            elif 'rig_steps' not in params:raise ValueError('请指定版本化绑定工具或 --rig-steps')
        if task in ('unwrap','paint'):
            if 'preset' in params:params.setdefault('tool_version',1)
            elif 'uv_steps' not in params:raise ValueError('UV 工序需要 --preset 或 --uv-steps')
        return self.client.daps_edit(revision, task=task, stage=stage, **params)

    def apply(self, revision, candidate, *, stage, request_id=None):
        if stage not in VALID_STAGES:
            raise ValueError('提交缺少有效试改阶段')
        self.write_capabilities()
        return self.client.daps_apply(revision, candidate, stage=stage, request_id=request_id)

    def history(self, revision, direction, *, request_id=None):
        if direction not in ('undo','redo'):
            raise ValueError('只接受 undo 或 redo')
        return self.client.history(revision, direction=direction, request_id=request_id)


def open_geometry(source, *parts, rings=None, name=None):
    return sdk()[1].open(source, *parts, rings=rings, name=name)


def compare_saved(source, candidate, task, *, name=None):
    """One offline comparison. Keep arrays out of the CLI response."""
    from daps_geometry import inspect_pair
    if task not in PAIRS or not source or not candidate or Path(source).samefile(candidate):
        raise ValueError('前后对照需要同工程两份独立的 .pcme 文件')
    parts = PAIR_PARTS[task]
    before = open_geometry(source, *parts, name=name)
    after = open_geometry(candidate, *parts)
    if task=='key-compare' and name is None:
        check=getattr(sdk()[1],'sculpt_compare',None)
        proof=check(source,candidate) if check else None
        if proof:
            if proof['source_model']!=before.model or proof['candidate_model']!=after.model:
                raise ValueError('雕刻复查期间输入发生变化')
            return dict(before.summary(),candidate_revision=after.revision,inspection=proof)
    return dict(before.summary(), candidate_revision=after.revision,
                inspection=inspect_pair(before, after, task))


def register(sub):
    q = sub.add_parser('pcme', help='PCME 原生几何、选区、试算与副本编辑', allow_abbrev=False)
    q.add_argument('--actor', choices=CHANNELS, default='codex')
    actions = q.add_subparsers(dest='action', required=True)
    native_tools.register(actions)
    actions.add_parser('status', allow_abbrev=False)
    q = actions.add_parser('workflows', allow_abbrev=False, help='离线核对各专项的 PCME 工序与交回条件')
    q.add_argument('--task')
    q.add_argument('--skill')
    q.add_argument('--stage')
    q.add_argument('--all', dest='show_all', action='store_true')
    q = actions.add_parser('regions', allow_abbrev=False)
    q.add_argument('--revision', required=True)
    q.add_argument('--query', default='')
    q.add_argument('--start', type=int, default=0)
    q.add_argument('--limit', type=int, default=8)
    q = actions.add_parser('studio',allow_abbrev=False,help='检查镜头、材质、预览、粒子和缓存摘要')
    q.add_argument('--revision',required=True)
    q.add_argument('--query',default='summary')
    for key in ('candidate','camera','pass-name'):q.add_argument('--'+key)
    for key in ('start','limit','frame','resolution'):q.add_argument('--'+key,type=int)
    q.add_argument('--preview',action='store_true',default=None)
    q = actions.add_parser('rig',allow_abbrev=False,help='分页读取真实骨架、权重、位姿、曲线和逐链动骨')
    q.add_argument('--revision',required=True)
    q.add_argument('--query',choices=['summary','bones','weights','pose','sample','clips','keys','physics','playback'],default='summary')
    for key in ('candidate','bone','channel'):q.add_argument('--'+key)
    for key in ('start','limit','clip'):q.add_argument('--'+key,type=int)
    q.add_argument('--frame',type=float)
    q.add_argument('--ids',type=int,nargs='+')
    q = actions.add_parser('sculpt', allow_abbrev=False, help='只读雕刻级别、遮罩和迁移误差')
    q.add_argument('--revision',required=True)
    q.add_argument('--query',choices=['summary','levels','mask','keys'],default='summary')
    q.add_argument('--candidate')
    q.add_argument('--start',type=int,default=0)
    q.add_argument('--limit',type=int,default=12)
    q = actions.add_parser('sculpt-layer',allow_abbrev=False,help='雕刻试算或更新非破坏层。网格写回需独立走 edit')
    q.add_argument('--revision',required=True)
    q.add_argument('--stage',required=True,choices=WRITE_STAGES['topology-trial'])
    q.add_argument('--steps',type=json.loads,required=True)
    q.add_argument('--apply',action='store_true')
    q.add_argument('--request-id')
    q = actions.add_parser('uv', allow_abbrev=False, help='分页读取面角、岛、通道或质量量测')
    q.add_argument('--revision', required=True)
    q.add_argument('--query', choices=['summary','corners','islands','textures','quality'],default='summary')
    q.add_argument('--candidate')
    q.add_argument('--target')
    q.add_argument('--layer', type=int)
    q.add_argument('--material', type=int)
    q.add_argument('--resolution', type=int)
    q.add_argument('--gap', type=float)
    q.add_argument('--channel')
    q.add_argument('--scope',choices=['selection','all'])
    q.add_argument('--start', type=int)
    q.add_argument('--limit', type=int)
    q = actions.add_parser('geometry', allow_abbrev=False)
    where = q.add_mutually_exclusive_group(required=True)
    where.add_argument('--source', type=Path)
    where.add_argument('--revision')
    q.add_argument('--name', help='仅读取已保存工程的指定部位，在线请先 select')
    q.add_argument('--parts', choices=PARTS, nargs='+', default=[])
    q.add_argument('--rings', type=int, choices=range(5))
    q.add_argument('--precision', type=float)
    q.add_argument('--inspect', choices=INSPECTIONS + PAIRS)
    q.add_argument('--candidate', type=Path, help='双版对照必须和 --source 一同提供')
    for name in ('select', 'edit', 'apply', 'undo', 'redo'):
        q = actions.add_parser(name, allow_abbrev=False)
        q.add_argument('--revision', required=True)
        q.add_argument('--request-id')
        if name == 'select':
            choice = q.add_mutually_exclusive_group(required=True)
            choice.add_argument('--name')
            choice.add_argument('--ids', type=int, nargs='+')
        if name == 'apply':
            q.add_argument('--candidate', required=True)
            q.add_argument('--stage', required=True, choices=VALID_STAGES)
        if name == 'edit':
            q.add_argument('--task', choices=EDITS, default='mesh')
            q.add_argument('--stage', required=True, choices=VALID_STAGES, help='与计划、提交和回执一致的阶段')
            choice = q.add_mutually_exclusive_group(required=True)
            choice.add_argument('--code')
            choice.add_argument('--preset')
            choice.add_argument('--uv-steps',type=json.loads)
            choice.add_argument('--stage-steps',type=json.loads)
            choice.add_argument('--rig-steps',type=json.loads)
            q.add_argument('--tool-version',type=int)
            q.add_argument('--params', type=json.loads)
            q.add_argument('--apply', action='store_true')
            q.add_argument('--max-move-mm', type=float)
            q.add_argument('--max-points', type=int)


def run(action, actor, **args):
    import daps_geometry
    if action in native_tools.COMMANDS:
        return native_tools.run(action, args, actor, Adapter, location, can_edit)
    if action == 'status':
        info = capabilities()
        if not info['installed']:
            return dict(info, available=False, signoff=None)
        return Adapter(actor=actor).status()
    if action == 'regions':
        return Adapter(actor=actor).regions(**args)
    if action == 'studio':
        return Adapter(actor=actor).client.stage_state(**{k:v for k,v in args.items() if v is not None})
    if action == 'rig':
        return Adapter(actor=actor).client.rig_state(**{k:v for k,v in args.items() if v is not None})
    if action == 'sculpt':
        return Adapter(actor=actor).client.sculpt_state(**{k:v for k,v in args.items() if v is not None})
    if action == 'sculpt-layer':
        result=Adapter(actor=actor).sculpt_layer(**args)
        return daps_geometry.brief(action,result)
    if action == 'uv':
        return Adapter(actor=actor).client.uv_state(**{k:v for k,v in args.items() if v is not None})
    if action == 'geometry':
        parts, mode = args['parts'], args['inspect']
        if mode in PAIRS:
            if args.get('source') is None or not args.get('candidate') or parts or any(
                    args.get(k) is not None for k in ('rings','precision')):
                raise ValueError('双版工序只接受 --source、--candidate、--inspect 和可选的源件 --name')
            return compare_saved(args['source'], args['candidate'], mode, name=args['name'])
        if args.get('candidate') is not None:
            raise ValueError('只有双版检查可提供 --candidate')
        if len(parts) != len(set(parts)):
            raise ValueError('同类几何附加页只能选一次')
        parts = sorted(set(parts).union(daps_geometry.required(mode)))
        if args['source'] is not None:
            page = open_geometry(args['source'], *parts, name=args['name'], rings=args['rings'])
        else:
            if args['name'] is not None:
                raise ValueError('在线读取前请用 select 明确选区')
            page = Adapter(actor=actor).geometry(args['revision'], *parts, rings=args['rings'])
        result = page.summary(args['precision'])
        if mode:
            result['inspection'] = daps_geometry.inspect(page, mode)
        return result
    if action == 'edit' and not can_edit(args['task'], args.get('stage')):
        raise ValueError('该 DAPS 工序或阶段不允许几何编辑')
    client = Adapter(actor=actor)
    params = {k:v for k,v in args.items() if v is not None}
    if action in ('undo', 'redo'):
        result = client.history(direction=action, **params)
    else:
        result = getattr(client, action)(**params)
    # Do not dump vertex lists, full reports or any program inputs into the agent prompt.
    return daps_geometry.brief(action, result)
