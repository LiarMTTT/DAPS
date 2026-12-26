"""Offline DAPS library. A plan reads one Skill's practice notes and a short stage guide."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import unicodedata
import daps_names as aliases
from functools import lru_cache

try:
    import daps_methods as methods
except ModuleNotFoundError:
    methods = None

DAPS = Path(__file__).resolve().parents[1]
LIB = DAPS / 'references/library'
MAP = DAPS / 'references/library-routes.json'
INDEX = '索引.json'
RECORD = re.compile(r'P\d{2}-([DKRST])-(?:(?:GEN|PRO)-)?\d{2}')
TABLE = {'K': 'knowledge.jsonl', 'D': 'data.csv', 'T': 'tests.csv',
         'S': 'sources.csv', 'R': 'resources.csv'}
STAGES = tuple(f'P{i:02}' for i in range(16))
POLICY = ('研究资料只作参考，案例、许可与数值按目标复核。待测值保持空白。'
          '当前需求、保护范围和专项规范优先。查阅不执行操作，也不代表签收。')


def need(ok, why):
    if not ok:
        raise ValueError(why)


def local(name):
    path = LIB / name
    need(path.resolve().is_relative_to(LIB.resolve()) and path.resolve() == path.absolute(),
         '知识库只读包内文件')
    return path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(name, hashes):
    data = local(name).read_bytes().replace(b'\r\n', b'\n')
    need(sha(data) == hashes[name], '知识库快照不一致 '+name)
    return data.decode('utf8')


@lru_cache(maxsize=1)
def route_map():
    cfg = json.loads(MAP.read_text(encoding='utf8'))
    need(cfg['schema'] == 'daps.library.routes.1' and set(cfg['stages']) == set(STAGES),
         '知识路由表不完整')
    return cfg


@lru_cache(maxsize=1)
def catalog():
    index = json.loads(local(INDEX).read_text(encoding='utf8'))
    need(index['schema'] == 'daps.library.1' and index['evidence'] == 'research_only',
         '知识库索引版本不符')
    pages = {p['id']:p for group in index['groups'] for p in group['children']}
    for page in pages.values():
        name = page['path']
        need(name.endswith('.md') and name in index['files'], '缺少知识页 '+name)
        local(name)
    return index, pages


def capabilities():
    try:
        info, pages = catalog()
        return dict(available=MAP.is_file(), snapshot=info['snapshot'], stages=len(route_map()['stages']),
                    pages=len(pages), records=len(info['records']), pending=info['pending'],
                    query='kb', verify='kb-check', guide='references/knowledge.md',
                    offline='references/library/打开知识库.html', evidence='research_only')
    except (ValueError, OSError, KeyError, TypeError) as err:
        return dict(available=False, reason=str(err))


def path_for(page):
    return 'references/library/' + page['path']


def stage_hint(stage,task=None):
    if task in ('mesh','shape-review'):
        return dict(stage=stage, title='通用建模', page='../daps-general-modeling/references/techniques.md',
                    action='按物件尺寸建立主体和接口，局部起网、挤出、桥接或开孔。混用专项时共享尺度和保护区。',
                    check='比较轮廓、厚度、装配间隙和可动范围。', evidence='method')
    cfg = route_map()['stages'][stage]
    _, pages = catalog()
    page = pages[stage]
    need(local(page['path']).is_file(), '缺少阶段页 '+stage)
    return dict(stage=stage, title=page['title'], page=path_for(page), action=cfg['action'],
                check=cfg['check'], evidence='research_only')


def for_plan(task, start=None, stage=None):
    """Return bounded pointers only. Missing documents must not change execution state."""
    try:
        options = route_map()['tasks'][task]
        if not options:
            return None
        if not stage:
            origin = {'idea':'P00', 'image':'P01', 'views':'P01', 'partial':'P02',
                      'base':'P04', 'model':'P02'}
            stage = origin.get(start, options[0])
        need(stage in options, '阶段与工序不匹配')
        return dict(stage_hint(stage,task), query='kb --task '+task+' --stage '+stage)
    except (ValueError, OSError, KeyError, TypeError) as err:
        return dict(available=False, reason=str(err))


def rows(kind):
    index, _ = catalog()
    text = read('数据/'+TABLE[kind], index['files'])
    if kind == 'K':
        for line in text.splitlines():
            yield json.loads(line)
    else:
        yield from csv.DictReader(io.StringIO(text), strict=True)


def record(key):
    match = RECORD.fullmatch(key)
    need(match and key in catalog()[0]['records'], '未找到记录 '+key)
    for row in rows(match[1]):
        if row['id'] == key:
            return row
    raise ValueError('记录不在表中 '+key)


def practice(owner, task, stage, *, brief=False):
    if methods is None:
        return dict(available=False,skill=owner,reason='本安装缺少实作方法模块')
    return methods.lookup(DAPS.parent,owner,task,stage,brief=brief)


def related_methods(owners, *, key=None, phrase=None, limit=3):
    """Explicit reverse queries may examine more than one Skill. Routine planning never does."""
    if methods is None:
        return []
    hits=[]
    for owner in sorted(set(owners.values())):
        if not (DAPS.parent/owner/'SKILL.md').is_file():
            continue
        try:
            items,_=methods.book(DAPS.parent,owner)
        except (OSError,ValueError):
            continue
        for card,_ in items.values():
            if key and key not in card['records']:
                continue
            if phrase and not any(phrase.casefold() in card[k].casefold()
                                  for k in ('title','action','check','fallback')):
                continue
            task,stage=card['tasks'][0],card['stages'][0]
            if key and key[:3] in card['stages']:
                stage=key[:3]
            hits.append(practice(owner,task,stage,brief=True) |
                        dict(task=task,stage=None if stage=='2D' else stage))
    return hits[:limit]


def navigation(owners):
    """Static offline reader data, derived from the same task map as the CLI."""
    cfg = route_map()
    names = {}
    for name in sorted(set(owners.values())):
        ui = (DAPS.parent/name/'agents/openai.yaml').read_text(encoding='utf8')
        label = re.search(r'(?m)^  display_name: "(.+)"$',ui)
        need(label, '缺少名称 '+name)
        need(label[1] == aliases.LABELS[name], '名称与路由不一致 '+name)
        names[name] = label[1]
    need(methods is not None,'缺少实作方法模块')
    guide=methods.projection(DAPS.parent,owners,cfg['tasks'],*catalog())
    return dict(stages=cfg['stages'],tasks=cfg['tasks'],owners=owners,names=names,**guide)


def validate(owners):
    """Full consistency check for packaging and diagnostics. No external requests."""
    cfg = route_map()
    index, pages = catalog()
    need(set(cfg['tasks']) == set(owners), '工序与知识路由表不一致')
    need(sum(len(g['children']) for g in index['groups']) == len(pages), '章节 ID 重复')
    for f in index['files']:
        read(f,index['files'])
    view = local('打开知识库.html').read_text(encoding='utf8')
    block = re.search(r'<script type="application/json" id="daps-navigation">(.*?)</script>',view)
    need(set(owners.values()) == set(aliases.DEFAULT) and
         all(owners.get(t)==s for s,t in aliases.DEFAULT.items()), 'Skill 名称与默认工序不一致')
    nav = navigation(owners)
    need(block and json.loads(block[1]) == nav, '离线导航与当前专项或路由不一致')
    for task, stages in cfg['tasks'].items():
        need(set(stages) <= set(STAGES) and len(stages) == len(set(stages)), task)
        need(bool(stages) != (owners[task]=='daps-live2d'), '二维路线与三维知识域混淆 '+task)
    for rule in cfg['rules']:
        task, stage = rule['task'], rule['stage']
        need((stage in cfg['tasks'][task]) if stage else not cfg['tasks'][task], '规则与工序不符 '+task)
        need(rule['match'] and all(t and all(t.split('|')) for t in rule['match']), task)
        need('exclude' not in rule or all(rule['exclude'].split('|')), '空排除词 '+task)
        need('clause' not in rule or 2 <= rule['clause'] <= len(rule['match']), '无效的同句条件 '+task)
        need('status' not in rule or (rule['status'] is True and task=='delivery-review' and stage=='P15'),
             '项目进度入口与工序不符 '+task)
    for stage, entry in cfg['stages'].items():
        need(stage in cfg['tasks'][entry['task']] and entry['guide'] in pages, stage)
        need(set(entry['handoff'])<=set(owners), '未知后续工序 '+stage)
    records, targets, pending, counts = {}, set(), set(), {}
    for kind in TABLE:
        counts[kind] = 0
        for row in rows(kind):
            key = row['id']
            need(None not in row and None not in row.values(), '表格缺列或错位 '+key)
            need(RECORD.fullmatch(key) and key[4]==kind and key not in records and
                 row['stage']==key[:3] and key[:3] in STAGES, '记录编号冲突 '+key)
            part = index['records'][key]
            page = pages[part]
            need('<a id="'+key.lower()+'"></a>' in local(page['path']).read_text(encoding='utf8'),
                 '记录锚点缺失 '+key)
            records[key] = row
            counts[kind] += 1
            targets.update(row['source_ids'].split(';'))
            if kind == 'D':
                need(bool(row['value']) != (row['status']=='pending_local'), '待测值异常 '+key)
                if not row['value']:
                    pending.add(key)
    need(set(records)==set(index['records']) and pending==set(index['pending']), '记录或待测项不一致')
    need(all(t in records and t[4]=='S' for t in targets), '出处缺失')
    for stage in STAGES:
        actual = {key for key in records if key.startswith(stage) and key[4] in 'DKRT'}
        need(actual==set(pages[stage]['record_ids']), '阶段记录不一致 '+stage)
        need({stage+'-K-GEN-01',stage+'-T-01'} <= actual, '缺操作卡或测试 '+stage)
        needed = {s for key in actual for s in records[key]['source_ids'].split(';')}
        sources = set(pages[stage]['source_ids'])
        need(needed <= sources <= {k for k in records if k[4]=='S'}, '阶段出处不一致 '+stage)
    method_stats=dict(sections=len(nav['methods']),routes=len(nav['by_task']),
                      skills=len(nav['names']),record_counts={k:counts[k] for k in 'KDT'})
    return dict(capabilities(), counts=counts, tasks=len(owners), files=len(index['files']),methods=method_stats,
                integrity='verified', external_sources_checked=False, local_tests_run=False,
                live_requests=0, signoff=None)


def normalized(s):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC',s).casefold())


def focus(text):
    """Keep the symptom. Exclude clauses that only describe protected or ruled-out parts."""
    text = re.sub(r'(?:没有(?:任何)?|没|无)(?:可用的?|现成的?)?(?:标准)?(?:素体|底模|模型|资产库?)', '无资产', text)
    text = re.sub(r'(?:没有(?:任何)?|没|无)(?:现成的?)?(?:参考图|立绘|原画|设定图|设计图)', '无图', text)
    text = re.sub(r'(?:不使用|不用|不套用?|不想用|不走)(?:现成的?|标准)?(?:素体|底模|拟合)', '', text)
    text = re.sub(r'(?<![a-z0-9])ta(?![a-z0-9])', '技术美术', text)
    text = re.sub(r'(?<![a-z0-9])(?:2d皮套|l2d|cmo3|vts|vtubestudio)(?![a-z0-9])', 'live2d', text)
    text = re.sub(r'(?:不做|别做|不用|不走|不要|不搞|不需要)(?:用)?(?:live2d|cubism|二维皮套)', '', text)
    parts = re.split(r'[，,。！？；;!?\n]|但(?:是)?|而是|(?=只修|只查|只改|只看|只想|只关心|只需要)', text)
    ignored = re.compile(r'^(?:不是|不要再|保护好|保留原来的|先别拆|别套用?)'
                         r'|^(?:我|我们|请)?(?:这次|先)?(?:不要|不用|别|不许|不需要|不)(?:再|重新|重做)?(?:动(?!时|的时|也)|改|碰|修|绑定|绑骨|重绑|套用|调整|重做)'
                         r'|(?:没问题|没毛病|确认无误|已排除|已经确认|没有改错|不需要改|不用动|不许改|不要动|不改动|已锁定|不变|别动|不动它|已经锁住|先不碰|先不动|不要改|不用改|先不改)$')
    return '，'.join(p for p in parts if p and not ignored.search(p))


def fit_intent(text):
    """Recognize a single fitting request. A protected part is never an edit target."""
    if '拟合' not in text or re.search(r'发束|头发|发型|发片|服装|衣服|裙摆|鞋履|live2d', text):
        return None
    part = r'头部|头模|头型|头形|脸型?|五官|面部|身体|身子|体型|体形|身材|身高|头'
    value = re.sub(r'(?:保护|锁住|锁定|保留|不动|别动|不要动|不要改|禁止改)(?:好|原有的?|原)?(?:'+part+r')', '', text)
    value = re.sub(r'(?:'+part+r')(?:不动|别动|锁住|锁定|保持不变|不要改|不改)', '', value)
    head = re.search(r'头部|头模|头型|头形|脸|面部|五官|眼睛|眼型|下颌|head|(?<!手)头(?!发|饰|顶|盔|身比)', value)
    body = re.search(r'身体|身子|体型|体形|躯干|身高|四肢|腰臀|身材|头身(?!比)', value)
    if (head and body) or '全身' in value or 'wholebody' in value or 'full身体' in value:
        return 'choose'
    if head or body:
        return 'head' if head else 'body'
    if re.fullmatch(r'(?:请|帮我|想|需要|做|开始|进行)*(?:素体|底模|角色)?拟合(?:一下)?', value):
        return 'choose'
    return None


def topology_with_assessment(text):
    """Require a rebuild request plus assessment. Keep negations before focus drops protected clauses."""
    if not re.search(r'评估|assess|evaluat', text) or not re.search(
            r'重拓扑|重新拓扑|全身拓扑|做拓扑|重铺全身|全身重铺|重铺底模|局部重铺|减面重建|retopo', text):
        return False
    if re.search(r'(?:只|仅)(?:做)?(?:网格体?)?评估|只读|只查|只看|只检查|是否|值不值得|要不要|能否|需不需要'
                 r'|(?:不|不要|别|禁止)(?:动|改|修|重铺|重拓扑|做拓扑)|(?:重拓扑|重铺)(?:的)?结果'
                 r'|onlyassess|assessmentonly|read-?only|noedits|whether|shouldi|shouldwe|donot|withoutediting'
                 r'|^(?:请)?评估(?!.*再)|^(?:please)?(?:assess|evaluate)(?!.*thenretopo)', text):
        return False
    return bool(re.search(r'带入|带上|带进来|引入|纳入|接入|加上|加入|配合|结合|协同|联合|一并|并评估|并做|并用'
                          r'|同时做|前后都|再(?:给[^,。]{1,10})?(?:重拓扑|做|重铺)|评估和拓扑优化'
                          r'|(?:with|include|including|and)a?meshassessment|andassess|(?:and|then)retopologi[sz]', text))


def topology_scope(query):
    """Only specialize the supplied target when the request identifies a body or region."""
    parts = re.split(r'[,。；;.!?！？\n]|\bbut\b|但是|而是', unicodedata.normalize('NFKC',query).casefold())
    text = ','.join(p.strip() for p in parts if not re.search(
        r'^(?:请)?(?:不要|不做|不用|别|不是|不动|不改|不需要|not\b|do not\b|don[’\x27]t\b|avoid\b)'
        r'|(?:不用动|不用改|不改|别动|不动|不做|不变|保持原样)$', p.strip()))
    region = (r'局部|选区|指定区域|手肘|肘部|膝盖|膝部|眼睑|眼口|口周|嘴角|头部|脸部|面部|肩部|肩膀|手部|手指|脚部|足部|腿部|小腿|大腿|前臂|上臂'
              r'|臀部|臀下|会阴|腿根|髋部|胸腋|腋下|腋窝|胸部|[肩肘膝腕指髋踝]关节|屈膝|屈肘|膝肘|肘膝'
              r'|\b(?:local|patch|selection|elbows?|knees?|eyelids?|mouth|head|face|shoulders?|arms?|hands?|fingers?|legs?|foot|feet'
              r'|glutes?|gluteal|buttocks?|perineal|perineum|chest|armpits?|underarms?|hips?|wrists?|ankles?)\b')
    if re.search(r'(?:只做|只改|只修|只重铺|仅做|仅改|限于|仅限|\bonly\b)[^,]{0,10}(?:'+region+r')', text):
        return 'local'
    if re.search(r'全身|整身|整个角色|整个人物|\b(?:whole|entire|full)[ -](?:body|character)\b', text):
        return 'full-body'
    # A preceding assessment can mention different regions from the authorized rebuild.
    if topology_with_assessment(normalized(text)):
        text = next((p for p in text.split(',') if re.search(r'拓扑|重铺|retopo',p)), text)
    # A named part in the work request takes precedence over a generic character noun.
    subject = re.split(r',|重点|优先|尤其|保留|保护|\b(?:preserv(?:e|ing)|keep(?:ing)?|focus(?:ing)?|prioriti[sz](?:e|ing)|especially)\b', text)[0]
    if re.search(region, subject):
        return 'local'
    if re.search(r'(?:角色|人物|人体|素体)(?:做|的|全部)?(?:重?拓扑|减面)|(?:重?拓扑|减面)(?:这个|整个)?(?:角色|人物|人体|素体)'
                 r'|\bretopo\w* (?:this |the |my |a )?(?:character|avatar|body)\b', subject):
        return 'full-body'
    return None


def matches(rule, text):
    if 'exclude' in rule and any(w in text for w in rule['exclude'].split('|')):
        return []
    # A later request to inspect skinning must not turn a missing cloth panel into a bone fault.
    if 'clause' in rule:
        n=rule['clause']
        local_terms=next((words for part in text.split('，')
                          if (words:=matches({'match':rule['match'][-n:]},part))), None)
        prefix=matches({'match':rule['match'][:-n]},text)
        return prefix+local_terms if local_terms and len(prefix)==len(rule['match'])-n else []
    found = []
    for alternatives in rule['match']:
        words = [a for a in alternatives.split('|') if a in text]
        if not words:
            return []
        found.append(max(words,key=len))
    return found


def anchor(key):
    index, pages = catalog()
    return path_for(pages[index['records'][key]])+'#'+key.lower()


def literal(text, limit):
    """Explicit full-text lookup. Return snippets, not entire chapters."""
    index, pages = catalog()
    found = []
    for key, page in pages.items():
        body = read(page['path'], index['files'])
        pos = body.casefold().find(text.casefold())
        if pos >= 0:
            found.append(dict(id=key, page=path_for(page),
                              excerpt=body[max(pos-32,0):pos+len(text)+54].strip()))
            if len(found)==limit:
                break
    return found


def result(state, **kw):
    return dict(schema='daps.knowledge.1', state=state, execution='read_only',
                live_requests=0, signoff=None, notice=POLICY, **kw)


def choice(task, stage, owners, trigger=()):
    skill = owners[task]
    present = (DAPS.parent/skill/'SKILL.md').is_file()
    return dict(task=task, skill=skill, display_name=aliases.LABELS[skill], installed=present, stage=stage, matched=list(trigger),
                method=practice(skill,task,stage,brief=True) if present else None,
                skill_path=('../'+skill+'/SKILL.md' if skill!='daps' else 'SKILL.md') if present else None,
                plan='plan '+task+(' --stage '+stage if stage else ''), **aliases.fit_selection(task),
                **aliases.topology_selection(task))


def topology_assessment(owners, scope):
    """Read-only partner. A missing package or script must stay visible to the caller."""
    partner = choice('assess', 'P08', owners)
    paths = ['../'+partner['skill']+'/scripts/'+f for f in ('assess.py','review.py')]
    if scope=='full-body':
        partner['review_order'] = ['source_baseline', 'cage_and_trial_bends', 'cage_approval',
                                   'shape_key_transfer', 'dependency_and_motion_recheck']
    return dict(partner, access='read_only', targets=['source','candidate'],
                review_scope='local' if scope=='local' else 'full',
                checks=['original_issues','neighbors','interfaces','motion','protected_dependencies'],
                files=[f for f in paths if (DAPS/f).is_file()],
                missing_files=[f for f in paths if not (DAPS/f).is_file()])


def recommend(owners, primary, alternatives, key=None):
    stage = primary['stage']
    if not stage:
        return result('specialist_only' if primary['installed'] else 'missing_specialist',
                      primary=primary, knowledge=None, alternatives=[])
    if not key and primary['task'] in ('mesh','shape-review'):
        return result('matched' if primary['installed'] else 'missing_specialist',
                      primary=primary, alternatives=alternatives, knowledge=stage_hint(stage,primary['task']))
    index, pages = catalog()
    page = pages[stage]
    cfg = route_map()['stages'][stage]
    ids = page['record_ids']
    explicit = bool(key)
    if not explicit:
        # Do not borrow a similarly named example as a local measurement.
        prefer_case = primary['task'] in ('character-review','hair-review','material-readback') and stage in ('P06','P14','P15')
        key = stage+('-K-PRO-01' if prefer_case else '-K-GEN-01')
    item = record(key)
    source_ids = item['source_ids'].split(';')
    knowledge = dict(stage_hint(stage), guide=path_for(pages[cfg['guide']]),
                     records=ids, test=stage+'-T-01',
                     pending=[k for k in ids if k in index['pending']],
                     selected=anchor(key), sources=[dict(id=s,page=anchor(s)) for s in source_ids])
    if not explicit:
        # Report instructions may assume a particular asset or unverified tool.
        # Read the operational card only on request, never as an executable plan.
        item = {k: item[k] for k in ('id','title','level','type','source_ids')}
    return result('matched' if primary['installed'] else 'missing_specialist',
                  primary=primary, alternatives=alternatives, knowledge=knowledge,
                  reference=item, related_tasks=[t for t in cfg['handoff'] if t!=primary['task']])

def collaborators(primary, text, owners):
    """Only include requested partners in a mixed modeling task. Never schedule simultaneous edits."""
    value = focus(normalized(text))
    general = 'daps-general-modeling'
    if (primary['skill'] in ('daps', 'daps-live2d') or
            not re.search(r'混用|混合|配合|结合|一起|同时|混搭|协作|搭配|联合|[+&]|combine|alongside|together|both|blend|mix|with|and', value)):
        return []
    selected = {primary['skill']: primary}
    cfg = route_map()['tasks']
    for sid, en, zh, task, *_ in aliases.SKILLS:
        if sid in selected or sid in ('daps','daps-live2d'):
            continue
        labels = (sid, normalized(en), normalized(zh))
        if not any(x in value for x in labels):
            continue
        if any(re.search(r'(?:不用|别用|不调用|不要用|without|donotuse)'+re.escape(x),value) for x in labels):
            continue
        selected[sid] = choice(task,next(iter(cfg[task]),None),owners)
    return list(selected.values()) if general in selected and len(selected)>1 else []


def query(owners, query='', *, stage=None, skill=None, task=None, record_id=None, limit=3, find=None):
    cfg = route_map()
    text = normalized(query)
    skill = aliases.owner(skill) if skill else None
    task = aliases.TASK_ALIASES.get(task,task)
    raw_query = query
    called = None
    need(1 <= limit <= 8, '返回数量范围为 1–8')
    need(len(query)<=2048 and (find is None or 0 < len(find.strip()) <= 120), '检索内容为空或过长')
    need(not (skill and task) and (not skill or skill in owners.values())
         and (not task or task in owners), '请指定一个已知的专项或工序')
    need(not stage or stage in STAGES, '未知阶段')
    if find is not None:
        need(not (query or stage or task or skill or record_id), '--find 独立使用')
        hits = literal(find.strip(),limit)
        related=related_methods(owners,phrase=find.strip(),limit=limit)
        return result('matches' if hits or related else 'no_match', hits=hits,methods=related)
    if text and RECORD.fullmatch(text.upper()):
        need(not record_id, '重复指定记录')
        record_id, text = text.upper(), ''
    if record_id:
        need(not text and record_id in catalog()[0]['records'], '记录不存在或同时输入了问题')
        need(not stage or record_id[:3]==stage, '记录与阶段不匹配')
        stage = record_id[:3]
    if re.fullmatch(r'p\d{2}',text):
        need(not stage and text.upper() in STAGES, '未知或重复阶段')
        stage,text = text.upper(),''
    paired = not (task or skill) and topology_with_assessment(text)
    if not (task or skill or paired):
        direct = text.removeprefix('$')
        if direct in owners:
            task, text = direct, ''
        elif direct in aliases.TASK_ALIASES:
            task, text = aliases.TASK_ALIASES[direct], ''
        else:
            called, request = aliases.call(query)
            if called:
                skill, text, query = called, normalized(request), request
                if called in ('daps-physics-tuning', 'daps-rigging', 'daps-character-controls', 'daps-animation') and re.search(
                        r'live2d|cubism|二维皮套',focus(text)):
                    # A 2D target uses the Live2D parameter system, even after a named 3D operation.
                    called = skill = 'daps-live2d'
            elif request != query:
                query, text = request, normalized(request)
    if text in ('daps知识库','知识库','角色建模知识库','知识库目录','阶段目录'):
        text=''
    if not text and not (skill or task or stage):
        _, pages = catalog()
        return result('catalog', library=capabilities(),
                      stages=[dict(stage=s,title=pages[s]['title'],task=cfg['stages'][s]['task'],
                                   skill=owners[cfg['stages'][s]['task']]) for s in STAGES])
    if not (stage or skill or task) and re.match(r'^p\d\d-',text):
        raise ValueError('未知记录，请传入完整 ID')
    if not (stage or skill or task) and re.search(r'语言模型|大模型训练|模型微调|推理显存|显卡驱动|训练显存|llm|大模型部署',text):
        return result('outside_library',primary=None,knowledge=None,alternatives=[])
    if not (stage or skill or task) and re.search(r'剪辑视频|视频剪辑|video editing',text):
        return result('outside_library',primary=None,knowledge=None,alternatives=[])
    has_question = bool(text)
    # Match English phrases before stripping spaces. Exact task IDs, filters and --find remain literal.
    if has_question and re.search(r'[a-z]{3}', text):
        from daps_english import control_names, symptom
        wording = control_names(query)
        text = normalized(wording if re.search(r'[\u3400-\u9fff]', text) else symptom(wording))
    text = focus(text)
    # A named invocation such as "Retopology: check only" has already lost its subject.
    if text and called == 'daps-topology-optimization' and re.search(r'检查|体检|诊断|只查|只读|只看', text):
        text = '拓扑' + text
    if text and called == 'daps-character-controls':
        text = '角色控件' + text
    if text and called == 'daps-rigging' and re.search(r'分关节|检查|复查|复核|只看|只查|只读|查看', text):
        text = '蒙皮' + text
    # An explicit filter narrows the question. It must never supply a match on its own.
    scope = {t:[s for s in stages if not stage or s==stage]
             for t,stages in cfg['tasks'].items()
             if (not task or task==t) and (not skill or owners[t]==skill)
             and (not stage or stage in stages)}
    need(scope,'指定的工序或专项不负责该阶段')
    ranked = {}
    def offer(t, st, rank, found=()):
        if t not in scope or (st and st not in scope[t]):
            return
        score = (rank,len(found),sum(len(w) for w in found))
        if (t,st) not in ranked or ranked[(t,st)][0]<score:
            ranked[(t,st)]=(score,found)
    if text:
        if paired:
            offer('topology-plan', 'P08', 124, ('重拓扑','网格体评估'))
        for rule in cfg['rules']:
            got=matches(rule,text)
            if got:
                offer(rule['task'], rule['stage'], rule['rank'], got)
        # A mixed brief must not be decided by whichever anatomical term ranked first.
        if not task and skill in (None, 'daps-base-mesh-fitting'):
            intent = fit_intent(text)
            if intent == 'choose':
                offer('base-fit', stage or 'P04', 200)
            elif intent == 'head':
                offer('base-identity', stage or 'P03', 115)
            elif intent == 'body':
                offer('base-stature', stage or 'P04', 115)
    if not ranked and skill and not stage and (called or not has_question):
        default = aliases.DEFAULT[skill]
        offer(default, next(iter(scope[default]),None), 1)
    if not ranked and not has_question:
        if stage:
            entry=cfg['stages'][stage]
            offer(entry['task'],stage,10)
            for t in entry['handoff']:
                if stage in cfg['tasks'][t]:
                    offer(t,stage,1)
        if skill or task:
            for name, opts in scope.items():
                if skill and not stage:
                    opts=opts[:1]
                for st in opts or [None]:
                    offer(name,st,0)
    if not ranked:
        return result('no_match',primary=None,knowledge=None,alternatives=[],
                      suggestion=('限定范围内没有匹配。去掉筛选重查，或省略问题查看该范围的工序。'
                                  if stage or task or skill else '按部位和症状描述，或用 kb --find 查原文。'))
    out = []
    for (t,st),(_,terms) in sorted(ranked.items(),key=lambda e:e[1][0],reverse=True):
        if out and out[0]['skill']=='daps-live2d':
            break
        out.append(choice(t,st,owners,terms))
        if len(out)==limit:
            break
    if out[0]['task']=='topology-plan' and text:
        target = topology_scope(query)
        if target:
            out[0].update(topology_scope=target, plan=out[0]['plan']+' --topology-scope '+target)
    if out[0]['task']=='character-start' and text:
        start = None
        if out[0]['stage']=='P00' and re.search(r'想法|文字|描述|点子|无图|没图|没有图|只有一句',text):
            start = 'idea'
        elif out[0]['stage']=='P01':
            if re.search(r'三视图|多视图|正侧稿|三面图|正侧背',text):
                start = 'views'
            elif re.search(r'单图|一张|立绘|原画|参考图|只有图|正面图',text):
                start = 'image'
        if start:
            out[0]['plan'] += ' --start '+start
    if out[0]['task']=='delivery-review' and any(rule.get('status') and matches(rule,text) for rule in cfg['rules']):
        board=bool(re.search(r'进度面板|制作台|projectboard',text))
        out[0].update(plan=None,method=None,entry='project board' if board else 'project status')
        return result('project_status',primary=out[0],alternatives=[],knowledge=None,
                      suggestion='先读已有项目记录。查进度用 project status。明确要求导出制作台时可用 project board 另存快照。')
    reply = recommend(owners,out[0],out[1:],record_id)
    if out[0]['task']=='rig-check':
        out[0]['access'] = 'read_only'
    if out[0]['task']=='controls-route':
        out[0]['access'] = 'read_only'
        reply['alternatives'] = []
        reply['related_tasks'] = []
    if out[0]['task']=='controls-check':
        out[0]['access'] = 'read_only'
        allowed = {'rig-check','motion-check','pose-compare'}
        reply['alternatives'] = [item for item in reply['alternatives'] if item['task'] in allowed]
        reply['related_tasks'] = [t for t in reply.get('related_tasks', ()) if t in allowed]
    if out[0]['task']=='topology-plan' and out[0].get('topology_scope') in aliases.TOPOLOGY_SCOPES:
        reply['assessment'] = topology_assessment(owners, out[0]['topology_scope'])
    if out[0]['task'] in ('assess','topology-check'):
        out[0]['access'] = 'read_only'
        allowed = {'assess','topology-check','mesh-check','key-compare','pose-compare'}
        reply['alternatives'] = [item for item in reply['alternatives'] if item['task'] in allowed]
        reply['related_tasks'] = [t for t in reply.get('related_tasks', ()) if t in allowed]
    if out[0]['task'] == 'base-fit' and out[0]['installed']:
        reply.update(state='needs_fit_target', alternatives=[],
                     suggestion='本轮只选头部或身体。未选择时只登记和测量，不能写入。')
    elif out[0].get('fit_target'):
        reply['alternatives'] = [item for item in reply['alternatives'] if item['task'] not in aliases.FIT_TASKS]
    if record_id:
        reply['methods']=related_methods(owners,key=record_id,limit=limit)
    if out[0]['task'] not in ('assess','controls-check','controls-route') and not (record_id or stage or task) and (not skill or called):
        mixed = collaborators(out[0],raw_query,owners)
        if mixed:
            reply['collaboration'] = mixed
    if not has_question and not record_id and (skill or task or stage):
        reply['routes'] = scope
    if out[0]['task']=='delivery-review' and text:
        # Isolate results that would otherwise be masked by a different component's keywords.
        parts = re.split(r'[，,。；;、\n]|以及|还有|和(?=导出|重导|换装|转身|抬臂|眨眼|走路)',text)
        affected = {}
        for part in parts:
            if not re.search(r'穿|错|漏|丢|夹|扭|抖|滑|卡|飘|破|塌|甩|坏|失败|异常|失效|消失|偏移|变形|不见|没了|黑边|裂',part):
                continue
            for rule in cfg['rules']:
                t = rule['task']
                if owners[t]=='daps' or not rule['stage']:
                    continue
                got = matches(rule,part)
                if got and rule['rank'] >= 99:
                    affected.setdefault((t,rule['stage']),choice(t,rule['stage'],owners,got))
                    break
        if affected:
            reply['inspect_separately']=list(affected.values())[:limit]
            reply['alternatives']=[]
    return reply


def english_methods(answer):
    """Select English guidance for CLI display without changing routing or research evidence."""
    if not methods:
        return
    if answer.get('child') == 'daps-character-controls' and answer.get('notes'):
        notes = {
            'controls-route': ('Read-only selection. Choose controls and tools by project, host and deliverable. '
                               'List the operating steps, acceptance test and unverified interfaces. '
                               'Open references/routes.html or run scripts/route.py --list --lang en in the Character Controls Skill.'),
            'controls-check': ('For offline-only inspection, do not launch a host or check out a license. '
                               'Read saved HumanIK links in Maya ASCII with scripts/inspect_maya_ascii.py in Character Controls. '
                               'When motion tests are in scope, compare the end pose, elbow and knee directions and reset. '
                               'Record faults and untested items. '
                               'Do not key or save changes.'),
            'controls': ('Inspect the existing control chains, constraints and drivers on a character copy. '
                         'Arrange the controls for the operator, preserve deformation bones, weights and animation, '
                         'then test the response and reset.')
        }
        answer['notes'][0] = notes.get(answer['task'], answer['notes'][0])
    if ((answer.get('knowledge') or {}).get('stage') == 'P11' and 'action' in answer['knowledge']
            and (answer.get('child') or (answer.get('primary') or {}).get('skill')) == 'daps-rigging'):
        answer['knowledge'].update(
            title='Skeleton, skinning and controls',
            action='Replay the pose. Check pivots, local axes and rest transforms before weights and controls.',
            check='Review each joint through mid-range, extreme and reset. Separate bone, topology and weight effects. Test target formats separately.')
    if (answer.get('knowledge') or {}).get('stage') == 'P13' and 'action' in answer['knowledge']:
        answer['knowledge'].update(
            title='Secondary motion and action review',
            action='Keep every dynamic bone active. Inspect controls, skin and solver feedback through plants, turns and gestures under natural gravity.',
            check='Use the same contact intervals and stops to inspect soles, fingers, collisions and settling. Preserve the original setup.')
    if (answer.get('knowledge') or {}).get('evidence')=='method':
        answer['knowledge'].update(
            title='General Modeling', page='../daps-general-modeling/references/techniques.en.md',
            action='Build to scale. Shape the volume and interfaces. Respect protected parts when combining Skills.',
            check='Check the profile, thickness, fit, clearances and range of travel.')
    if answer.get('library') and 'guide' in answer['library']:
        answer['library']['guide'] = 'references/knowledge.en.md'
    for item in (answer, answer.get('primary'), answer.get('assessment'), *answer.get('alternatives', ()),
                 *answer.get('collaboration', ()), *answer.get('inspect_separately', ()), *answer.get('methods', ())):
        if not item:
            continue
        if item.get('skill_path') and (DAPS.parent/item['skill']/'SKILL.en.md').is_file():
            item['skill_path'] = item['skill_path'].replace('SKILL.md', 'SKILL.en.md')
        if item.get('plan') and not item['plan'].endswith(' --lang en'):
            item['plan'] += ' --lang en'
        original = item.get('method', item)
        if not original or not original.get('available'):
            continue
        stage = item.get('stage') or (item.get('knowledge') or {}).get('stage')
        translated = methods.lookup(DAPS.parent, original['skill'], item['task'], stage,
                                    brief='action' not in original, lang='en')
        if translated.get('id') == original['id']:
            if translated.get('skill') in ('daps-topology-optimization','daps-mesh-assessment','daps-character-controls','daps-rigging') and 'files' in translated:
                # Local file names in the two method cards are identical by design.
                for i, source in enumerate(translated['files']):
                    if source.endswith('.md') and (DAPS / (source[:-3]+'.en.md')).is_file():
                        translated['files'][i] = source[:-3]+'.en.md'
            original.update(translated)
        else:
            original['translation_missing'] = True
    if 'notice' in answer:
        answer['notice'] = ('Check research, examples, licenses and measurements against this project. '
                            'Leave unknowns blank. Respect scope, protected areas and Skill rules. '
                            'A lookup neither performs work nor grants approval.')
    if answer.get('state') == 'project_status':
        answer['suggestion'] = ('Read existing project records. Use project status for progress. '
                                'Save a new project board only when requested.')
    if answer.get('state') == 'no_match':
        answer['suggestion'] = 'Try a part and a symptom, or use --task and --stage without a question.'
    if answer.get('state') == 'needs_fit_target':
        answer['suggestion'] = 'Select head or body for this pass. Until then, only inspect and measure.'
    if 'art_rule' in answer:
        answer['art_rule'] = ('Use DAPS or verified Skills, plugins and extensions already installed by the user. '
                              'Never script mesh construction or bypass fitting. Stop if the tool is missing. '
                              'Record the tool, version, actual edits, matched views and rollback point.')


def register(sub, owners):
    sub.add_parser('kb-check',help='核验内置知识文件和引用，不请求外部链接')
    p=sub.add_parser('kb', aliases=['route'],allow_abbrev=False,
                     help='从部位和症状、阶段、工序、专项或记录 ID 查知识和执行入口')
    p.add_argument('query',nargs='?',default='',help='问题、阶段号或记录 ID，留空查看阶段目录')
    p.add_argument('--stage',type=str.upper,choices=STAGES)
    p.add_argument('--lang', choices=('zh', 'en'), default='zh', help='Language for Skill and method links')
    p.add_argument('--skill',type=aliases.owner,choices=sorted(set(owners.values())))
    p.add_argument('--task',type=lambda name: aliases.TASK_ALIASES.get(name,name),choices=sorted(owners))
    p.add_argument('--id',dest='record_id',type=str.upper,help='读取单条记录及来源')
    p.add_argument('--limit',type=int,default=3,help='候选数，默认 3，最多 8')
    p.add_argument('--find',help='在内置 Markdown 中按字面搜索，返回少量段落和路径')
