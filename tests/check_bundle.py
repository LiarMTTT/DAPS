"""Check a DAPS repository or a freshly unpacked Release. No network or user project required."""
from pathlib import Path
import argparse
import json
import re
import sys
from urllib.parse import unquote


def check(ok, message):
    if not ok:
        raise ValueError(message)


EXAMPLES = [
    ('我只有想法，没有立绘和模型','character-start','P00'),
    ('只有一张角色立绘，没有现成模型','character-start','P01'),
    ('已有素体要做一个不同的腰臀比例，脸型别动','base-fit','P04'),
    ('耳前那束没改到，耳后反而动了','character-review','P06'),
    ('共用倒角的发束','hair-review','P06'),
    ('只想复核袖窿抬臂时的余量','model','P07'),
    ('肩部变形区多了几个三角面','topology-check','P08'),
    ('嘴巴边缘看起来是开口，应该补吗','mesh-check','P08'),
    ('上眼皮闭合有黑斑','ta','P10'),
    ('同一个表情拆左右后鼻子中间鼓起来了','model','P12'),
    ('转身急停时马尾甩进脸里','secondary-check','P13'),
    ('FBX 导出后头发不见了','material-readback','P14'),
    ('只看进度','delivery-review','P15'),
    ('Live2D 眨眼中间翻面','live2d-rig',None)
]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skills',type=Path,default=Path(__file__).resolve().parents[1]/'skills')
    base=parser.parse_args().skills.resolve(strict=True)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(base/'daps/scripts'))
    import bus
    import daps_blender.dispatch as dispatcher
    check(Path(dispatcher.__file__).resolve()==base/'daps/scripts/daps_blender/dispatch.py','wrong adapter')
    catalog=bus.inventory()
    versions={catalog['parent']:catalog['version'],**{c['skill']:c['version'] for c in catalog['children']}}
    check(all(versions.values()) and all(c['sibling'] for c in catalog['children']), 'missing Skill')
    lib=bus.library
    info=lib.validate(bus.OWNERS)
    nav=lib.navigation(bus.OWNERS)
    check(info['integrity']=='verified' and nav['versions']==versions,'invalid metadata')
    covered=set()
    for task, stages in lib.route_map()['tasks'].items():
        for stage in stages or [None]:
            flags={'available':['omni']} if task=='face-study' else {}
            plan=bus.plan(task,stage=stage,**flags)
            reply=lib.query(bus.OWNERS,task=task,stage=stage)['primary']
            method=plan['method']
            check(method['available'] and not method['missing_files'],(task,stage))
            check(plan['execution']=='plan_only' and not plan['live_requests'] and plan['signoff'] is None,task)
            check((plan['child'] or 'daps')==reply['skill']==method['skill'],(task,stage))
            check(method['version']==versions[method['skill']] and method['path']==reply['method']['path'],task)
            check(all(method[k] for k in ('action','check','fallback','files')),task)
            check(bool(stage)==bool(method['records'])==bool(plan['knowledge']),task)
            covered.add(task+'/'+(stage or '2D'))
    check(covered==set(nav['by_task']),'uncovered task')
    for prompt,task,stage in EXAMPLES:
        reply=lib.query(bus.OWNERS,prompt)
        p=reply['primary']
        check((p['task'],p['stage'])==(task,stage),prompt)
        if task=='delivery-review':
            check(reply['state']=='project_status' and not p['plan'],prompt)
        else:
            check(p['method']['available'],prompt)
    refs=0
    for rid in lib.catalog()[0]['records']:
        if rid[4] in 'KDT':
            reverse=lib.query(bus.OWNERS,record_id=rid)['methods']
            check(reverse and all(x['available'] for x in reverse),rid)
            refs+=1
    links=0
    for page in base.rglob('*.md'):
        for raw in re.findall(r'\]\(([^)]+)\)',page.read_text(encoding='utf8')):
            if raw.startswith(('http://','https://','#','mailto:')):
                continue
            link=unquote(raw).split('#',1)[0]
            dest=(page.parent/link).resolve(strict=True)
            check(dest.is_relative_to(base) and dest.is_file(),raw)
            links+=1
    print(json.dumps(dict(version=catalog['version'],skills=len(versions),methods=len(nav['methods']),
                          tasks=len(bus.TASKS),routes=len(covered),examples=len(EXAMPLES),reverse=refs,links=links)))


if __name__=='__main__':
    main()
