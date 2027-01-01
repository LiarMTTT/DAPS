"""PCME 1.6 desktop startup and bounded, revision-specific native operations."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from daps_geometry import brief


COMMANDS = ('launch', 'tools', 'foundation', 'model-state', 'scan', 'display', 'reference', 'physics')
FOUNDATION_TASKS = ('mesh', 'model', 'hair-model', 'mesh-fix', 'topology-trial')
EDIT_TOOLS = {'precision': FOUNDATION_TASKS, 'mesh': FOUNDATION_TASKS,
              'object': FOUNDATION_TASKS[:3], 'shape': FOUNDATION_TASKS[:3]}
READ_TOOLS = {
    'object': ('tree',), 'mesh': ('audit',), 'shape': ('list',),
    'measure': ('distance', 'angle', 'snap', 'list'),
    'project': ('status', 'history', 'list'), 'exchange': ('formats',),
    'workspace': ('state', 'commands', 'keymap'),
}


def register(actions):
    q = actions.add_parser('launch', allow_abbrev=False, help='复用在线工程，或直接启动 PCME 工作台并等待就绪')
    group = q.add_mutually_exclusive_group()
    group.add_argument('--open', dest='project', help='本机工程库内的 .pcme 文件名或绝对路径')
    group.add_argument('--blank', action='store_true')
    q.add_argument('--timeout', type=float, default=30.)

    def revision(name, help_text):
        parser = actions.add_parser(name, allow_abbrev=False, help=help_text)
        parser.add_argument('--revision', required=True)
        return parser

    def page(parser):
        parser.add_argument('--start', type=int)
        parser.add_argument('--limit', type=int)

    q = revision('tools', '查询工具、参数和当前权限')
    for key in ('task', 'preset', 'query', 'operation'):
        q.add_argument('--'+key)
    q.add_argument('--available', action='store_true', default=None)
    page(q)
    revision('model-state', '只读建模配方和冲突')
    q = revision('foundation', '基础工具。测量只读，选区限 pick，模型编辑只生成候选')
    q.add_argument('--tool', choices=sorted(set(READ_TOOLS) | set(EDIT_TOOLS) | {'select'}), required=True)
    q.add_argument('--task', choices=(*FOUNDATION_TASKS, 'pick'))
    q.add_argument('--stage')
    q.add_argument('--params', type=json.loads, required=True)
    q.add_argument('--max-move-mm', type=float)
    q.add_argument('--max-points', type=int)
    q.add_argument('--request-id')
    q = revision('scan', '非接触扫描，按 scan-id 和 start 续页')
    q.add_argument('--mode', choices=('auto', 'ring', 'tri', 'box', 'sphere', 'adaptive', 'custom'))
    q.add_argument('--surface', choices=('base', 'control', 'evaluated'))
    q.add_argument('--layers', choices=('auto', 'first', 'all'))
    for key in ('candidate', 'scan-id'):
        q.add_argument('--'+key)
    for key in ('rays', 'levels', 'directions', 'ray', 'layer'):
        q.add_argument('--'+key, type=int)
    for key in ('center', 'axis'):
        q.add_argument('--'+key, nargs=3, type=float)
    q.add_argument('--span', type=float)
    q.add_argument('--passes', type=json.loads)
    for key in ('target-only', 'multi-only'):
        q.add_argument('--'+key, action='store_true', default=None)
    page(q)
    page(revision('display', '只读视口模式、隔离与物件状态'))
    q = revision('reference', '对照当前参考平面与稳定点号，不改参考图或模型')
    q.add_argument('--pairs', type=json.loads, help='1 至 32 组 {"id":点号,"pixel":[x,y]}')
    q = revision('physics', '全链解算与碰撞的只读证据')
    q.add_argument('--clip', type=int)
    q.add_argument('--frame', type=float)
    page(q)


def _executable(root):
    path = Path(os.environ.get('DAPS_PCME_EXE') or root.parent / '交付' / 'PCME.exe')
    if not path.is_absolute() or str(path).startswith(('//', '\\\\')) or path.name.lower() != 'pcme.exe':
        raise ValueError('请指定可信的本机 PCME.exe 绝对路径')
    for entry in (path, path.parent / 'engine' / 'pcme-core.exe'):
        if entry.resolve() != entry or not entry.is_file():
            raise ValueError('缺少原生工作台或引擎，检查 DAPS_PCME_EXE 与 SDK 配套目录 ' + str(entry))
    return path


def _requested(project):
    if project is None:
        return None
    p = Path(project)
    if (p.suffix.lower() != '.pcme' or any(ord(c) < 32 for c in project)
            or project.startswith(('//', '\\\\')) or ':' in p.name
            or (not p.is_absolute() and p.name != project)):
        raise ValueError('仅支持本机 .pcme 工程名或绝对路径')
    if p.is_absolute() and (p.resolve() != p or not p.is_file()):
        raise ValueError('指定的本机工程不存在或经由链接')
    return p


def _same_project(requested, current):
    if not requested.is_absolute():
        return requested.name.casefold() in {str(current.get(k) or '').casefold() for k in ('title', 'current_file')}
    # Opening an external file may create a uniquely named working copy.
    with requested.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == current.get('current_sha256')


def launch(adapter, root, *, project=None, blank=False, timeout=30.):
    """An offline engine can be started once. Never send an open command to another session."""
    if not 0 < timeout <= 300 or (project and blank):
        raise ValueError('启动等待时间应在 0 到 300 秒之间，只能选择一个工程')
    requested = _requested(project)
    deadline = time.monotonic() + timeout
    child = None
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('工作台尚未就绪，保留现场，请用 pcme status 重新读取')
        adapter.client.timeout = remaining
        state = adapter.status()
        if state.get('live_probe'):
            context = state['context']
            empty = bool(context.get('empty'))
            active = {}
            if state['available'] and not empty:
                adapter.client.timeout = max(0.01, deadline - time.monotonic())
                active = adapter.client.project(state['revision'], 'status')
                if active.get('revision') != state['revision']:
                    raise ValueError('核对工程时修订已变，保留当前现场并重新读取')
            if not state['available'] and not empty:
                action = 'protected'
            elif (blank and not empty) or (requested and (empty or not _same_project(requested, active))):
                action = 'different_project'
            else:
                action = 'started' if child else 'reused'
            return dict(state, action=action, started=child is not None,
                        ready=action in ('started', 'reused'), project=active.get('title'),
                        dirty=active.get('dirty'), requested=project, signoff=None)
        if child is None:
            exe = _executable(root)
            command = [str(exe)]
            if requested:
                if not requested.is_absolute():
                    base = Path(os.environ.get('PCME_BASE') or exe.parent)
                    store = Path(os.environ.get('PCME_STORE') or base / '本机工程')
                    source = store / requested
                    if not source.is_absolute() or source.resolve() != source or not source.is_file():
                        raise ValueError('本机工程库中没有该 .pcme 文件，请检查工程名或使用绝对路径')
                command.append('--open='+str(requested))
            elif blank:
                command.append('--blank')
            child = subprocess.Popen(command, cwd=exe.parent, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=False)
        elif child.poll() is not None:
            raise RuntimeError('PCME 在连接前已退出，请核对本机工程库、运行环境和版本')
        time.sleep(min(.15, remaining))


def foundation(adapter, revision, tool, params, can_edit, *, task=None, stage=None, request_id=None, **limits):
    client = adapter.client
    if not isinstance(params, dict) or not isinstance(params.get('action'), str):
        raise ValueError('请用 JSON 对象指定 action 与该动作的参数')
    op = params['action']
    if op in READ_TOOLS.get(tool, ()):
        if task or stage or limits or request_id:
            raise ValueError('只读动作无需声明编辑工序、请求号或写入预算')
        return client.foundation(revision, tool, params)
    if tool == 'select':
        if task != 'pick' or stage not in ('P08', 'P09') or limits:
            raise ValueError('选区操作只允许 pick 的 P08 或 P09')
        raw = client.foundation(revision, tool, params, request_id=request_id)
        return brief('select', raw)
    if (task not in EDIT_TOOLS.get(tool, ()) or not can_edit(task, stage)
            or op in ('visibility', 'select', 'preview', 'reset') or params.get('preview_only')):
        raise ValueError('该工具、操作或阶段不接受此 DAPS 试改')
    spec = dict(task=task, stage=stage, **limits)
    adapter.write_capabilities(task)
    raw = client.foundation(revision, tool, params, daps=spec, request_id=request_id)
    return dict(brief('foundation', raw), tool=tool, operation=op, task=task, stage=stage)


def registration(result):
    """Fit translation and uniform image-plane scale from paired rest landmarks."""
    import numpy as np
    rows = result['rows']
    if len(rows) < 2:
        return dict(state='need_two_landmarks')
    if len({row['id'] for row in rows}) != len(rows):
        raise ValueError('参考点对必须使用不同的稳定点号')
    source = np.array([row['projected_px'] for row in rows], dtype=float)
    target = np.array([row['pixel'] for row in rows], dtype=float)
    src = source - source.mean(0)
    dst = target - target.mean(0)
    area = float(np.sum(src * src))
    if area < 1.e-10:
        return dict(state='coincident_projection')
    gain = float(np.sum(src * dst)) / area
    if not np.isfinite(gain) or gain <= 1.e-10:
        return dict(state='check_landmark_order_and_axis')
    ref = result['reference']
    offset = np.array(ref['offset'], dtype=float)
    width, height = ref['size']
    center = (np.array([width, height])-1.)/2.
    shift = target.mean(0) - gain * source.mean(0)
    axes = ['XYZ'.index(axis) for axis in result['basis_axes']]
    scale = float(ref['scale']) / gain
    if not .001 <= scale <= 1.e10:
        return dict(state='check_reference_scale')
    offset[axes] += ((1.-gain)*center-shift) * [1.,-1.] * (scale/width)
    residual = gain * src - dst
    return dict(state='proposed', applied=False, scope='paired_landmarks_only',
                axis=ref['axis'], scale=scale, offset=offset.tolist(),
                source_span_px=np.ptp(source,axis=0).tolist(), reference_span_px=np.ptp(target,axis=0).tolist(),
                fitted_span_px=np.ptp(gain*source,axis=0).tolist(),
                rms_px=float(np.mean(np.sum(residual**2,axis=1))**.5),
                contour_error_px=np.linalg.norm(residual,axis=1).tolist())


def collision_review(result):
    """Separate measured contacts from unavailable or incomplete evidence."""
    stats = result['physics']
    if result['state'] != 'measured':
        return dict(state='unverified', reason=result.get('reason'), original_solver_required=True)
    rows = result['rows']
    complete_page = result['start'] == 0 and result['next'] is None
    if (not stats.get('complete') or not stats.get('steps') or stats['chains'] != result['total']
            or stats['solves'] != stats['steps'] * stats['joints']
            or any(r['solves'] != stats['steps'] * r['joints'] for r in rows)
            or (complete_page and (len(rows) != result['total']
                                   or sum(r['tests'] for r in rows) != stats['collider_tests']
                                   or sum(r['contacts'] for r in rows) != stats['contacts']))):
        raise ValueError('动骨解算、逐链碰撞与总计不一致')
    state = 'contacts_recorded' if stats['contacts'] else (
        'no_contact_observed' if stats['collider_tests'] else 'no_collision_test')
    return dict(state=state, complete_page=complete_page, original_solver_required=True,
                affected_roots=[r['root'] for r in rows if r['contacts']],
                untested_roots=[r['root'] for r in rows if not r['tests']])


def run(action, options, actor, adapter_type, location, can_edit):
    args = {k:v for k,v in options.items() if v is not None}
    adapter = adapter_type(actor=actor)
    if action == 'launch':
        return launch(adapter, location(), **args)
    client = adapter.client
    if action == 'foundation':
        return foundation(adapter, can_edit=can_edit, **args)
    if action == 'physics' and ('clip' in args) != ('frame' in args):
        raise ValueError('逐帧物理复核需要同时指定片段和帧号')
    if action == 'scan':
        args.setdefault('limit', 12)
    method = {'tools':'tools', 'model-state':'model_state', 'scan':'scan', 'display':'display_state',
              'reference':'reference_state', 'physics':'physics_state'}[action]
    result = getattr(client, method)(**args)
    if action in ('reference', 'physics'):
        if result.get('revision') != args['revision'] or result.get('schema') != 'pcme.'+action+'/1':
            raise ValueError('专项回读协议或修订不一致')
        result = dict(result, signoff=None, writes_mesh=False, specialist_required=True)
        if action == 'reference' and args.get('pairs'):
            result['registration'] = registration(result)
        elif action == 'physics':
            result['collision_review'] = collision_review(result)
    return result
