"""Read task-specific practice notes directly from the owning Skill, without running operations."""
from functools import lru_cache
import re

BOOK = 'references/techniques.md'
EN_BOOK = 'references/techniques.en.md'
ANCHOR = re.compile(r'^<a id="([a-z][a-z0-9-]*)"></a>[ \t]*$', re.M)
FIELDS = {'做法':'action', '复查':'check', '失败处理':'fallback'}


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def version(root, owner):
    path=root/owner/'SKILL.md'
    if not path.is_file():
        return None
    header=path.read_text(encoding='utf8').partition('---')[2].partition('---')[0]
    found=re.search(r'^  version: "(\d+\.\d+\.\d+)"$',header,re.MULTILINE)
    return found[1] if found else None


@lru_cache(maxsize=32)
def book(root, owner, lang='zh'):
    folder = root / owner
    english = lang == 'en'
    path = folder / (EN_BOOK if english else BOOK)
    heading = (r'\*\*Task\*\*\s+(.+?)\s+\*\*Stage\*\*\s+(.+)' if english else
               r'\*\*工序\*\*\s+(.+?)\s+\*\*阶段\*\*\s+(.+)')
    fields = {'Procedure':'action', 'Check':'check', 'If it fails':'fallback'} if english else FIELDS
    files_label = '**Local files**' if english else '**本地配套**'
    ensure(path.resolve() == path.absolute() and path.is_relative_to(root), '方法页路径异常 '+owner)
    sections = ANCHOR.split(path.read_text(encoding='utf8'))
    items, routes = {}, {}
    for key, block in zip(sections[1::2], sections[2::2]):
        lines = [s.strip() for s in block.splitlines() if s.strip()]
        ensure(len(lines) in (6,7) and lines[0].startswith('## ') and key not in items, '方法格式错误 '+owner+'/'+key)
        header = re.fullmatch(heading,lines[1])
        ensure(header, '缺少工序或阶段 '+key)
        tasks, stages = (re.findall(r'`([\w-]+)`',s) for s in header.groups())
        ensure(tasks and stages, '方法没有目标 '+key)
        detail = dict(id=key, title=lines[0][3:], skill=owner, tasks=tasks, stages=stages)
        for line,(label,name) in zip(lines[2:5],fields.items()):
            prefix = '**'+label+'**'
            ensure(line.startswith(prefix) and line[len(prefix):].strip(), '缺少'+label+' '+key)
            detail[name]=line[len(prefix):].strip()
        ensure(lines[5].startswith(files_label),'缺少本地配套 '+key)
        local=re.findall(r'\[([^\]]+)\]\(([^)]+)\)',lines[5])
        ensure(local,'空的本地配套 '+key)
        detail['files']=[]
        for name,link in local:
            reference = name.endswith(('.md', '.json'))
            ensure(re.fullmatch(r'[\w-]+\.(md|json|py|mjs)', name) and
                   link == (name if reference else '../scripts/'+name), '配套路径不符 '+name)
            detail['files'].append(('references/' if reference else 'scripts/')+name)
        refs = re.findall(r'\[(P\d{2}-[KDT]-(?:(?:GEN|PRO)-)?\d{2})\]\(([^)]+)\)',lines[6]) if len(lines)==7 else []
        ensure((owner=='daps-live2d') == (stages==['2D']) == (not refs), '研究记录与二维工序混用 '+key)
        detail['records']=[ref for ref,_ in refs]
        ensure(len(set(detail['records']))==len(refs), '重复研究对照 '+key)
        items[key]=(detail,refs)
        for task in tasks:
            for stage in stages:
                pair=(task,stage)
                ensure(pair not in routes,'方法重复 '+owner+'/'+task+'/'+stage)
                routes[pair]=key
    ensure(items,'专项方法为空 '+owner)
    return items,routes


def lookup(root, owner, task, stage, *, brief=False, lang='zh'):
    """One local section only. An absent or broken guide never changes project state."""
    try:
        items,routes=book(root,owner) if lang=='zh' else book(root,owner,lang)
        key=routes[(task,stage or '2D')]
        data=items[key][0]
        prefix='' if owner=='daps' else '../'+owner+'/'
        number=version(root,owner)
        ensure(number, '缺少专项版本 '+owner)
        choice=dict(available=True,id=key,skill=owner,version=number,title=data['title'],path=prefix+(EN_BOOK if lang=='en' else BOOK)+'#'+key)
        if not brief:
            choice.update({name:data[name] for name in ('action','check','fallback','records')})
            choice['files']=[prefix+f for f in data['files'] if (root/owner/f).is_file()]
            choice['missing_files']=[f for f in data['files'] if not (root/owner/f).is_file()]
        return choice
    except (OSError,KeyError,TypeError,ValueError) as exc:
        return dict(available=False,skill=owner,reason=str(exc))


def projection(root, owners, tasks, index, pages):
    """Validate ALL task and stage pairs, local anchors and report cross-references."""
    expected={(t,stage) for t,steps in tasks.items() for stage in steps or ['2D']}
    entries, mapping, covered = {}, {}, set()
    for owner in sorted(set(owners.values())):
        items,routes=book(root,owner)
        spec=(root/owner/'SKILL.md').read_text(encoding='utf8')
        ensure('('+BOOK+')' in spec, '缺少专项实作入口 '+owner)
        for local in re.findall(r'\(references/techniques\.md#([^)]+)\)',spec):
            ensure(local in items, '专项锚点不存在 '+owner+'/'+local)
        for task,stage in routes:
            ensure(owners.get(task)==owner and (task,stage) in expected, '专项越界 '+owner+'/'+task+'/'+stage)
            mapping[task+'/'+stage]=owner+'/'+routes[task,stage]
        for key,(card,refs) in items.items():
            for f in card['files']:
                p=root/owner/f
                ensure(p.is_file() and p.resolve()==p.absolute(), '缺少本地配套 '+owner+'/'+f)
            for rid,link in refs:
                page=pages[index['records'][rid]]
                start='library/' if owner=='daps' else '../../daps/references/library/'
                ensure(link==start+page['path']+'#'+rid.lower(), '研究对照错位 '+owner+'/'+rid)
                covered.add(rid)
            entries[owner+'/'+key]=card
    missing=sorted(t+'/'+s for t,s in expected if t+'/'+s not in mapping)
    ensure(not missing, '缺少工序实作方法 '+', '.join(missing))
    required={key for key in index['records'] if key[4] in 'KDT'}
    ensure(covered==required, '技术资料缺少专项对应 '+str(sorted(required-covered)))
    versions={name:version(root,name) for name in sorted(set(owners.values()))}
    ensure(all(versions.values()),'专项版本缺失')
    return dict(methods=entries,by_task=mapping,versions=versions)
