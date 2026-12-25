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
    ('用一张原画生成全套角色设定集','reference','P01'),
    ('已有全套设定集，直接用','reference','P01'),
    ('从零建模一个角色','model','P02'),
    ('制作一件角色服装','model','P07'),
    ('评估我自己做的网格体','assess','P08'),
    ('做一把椅子','mesh','P02'),
    ('关闭物理后头发仍穿脸','character-review','P06'),
    ('头发开启物理后穿脸','physics-check','P13'),
    ('调吊坠的刚体关节','physics','P13'),
    ('动态骨骼','physics','P13'),
    ('Live2D 头发物理调试','live2d',None),
    ('模型是我自己建的，只检查网格','assess','P02'),
    ('帮我搭个书架','mesh','P02'),
    ('物理调试：Live2D头发','live2d',None),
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
    ('转身急停时马尾甩进脸里','physics-check','P13'),
    ('FBX 导出后头发不见了','material-readback','P14'),
    ('只看进度','delivery-review','P15'),
    ('Live2D 眨眼中间翻面','live2d-rig',None)
]


ENGLISH = [
    ('Use the supplied character sheets as is', 'reference', 'P01', 'register'),
    ('Inspect the quality of my mesh', 'assess', 'P02', 'accept'),
    ('Build a character from scratch', 'model', 'P02', 'mass'),
    ('Make a 3D chair', 'mesh', 'P02', 'block'),
    ('My hair clips through the face with physics off', 'character-review', 'P06', 'hair'),
    ('Tune cloth physics', 'physics', 'P13', 'solve'),
    ('Tune the rigid body joint', 'physics', 'P13', 'solve'),
    ('Adjust the hair spring bones', 'physics', 'P13', 'solve'),
    ('Live2D hair physics', 'live2d', None, 'receive'),
    ('I have an idea but no model', 'character-start', 'P00', 'intent'),
    ('I have one illustration and no model', 'character-start', 'P01', 'camera'),
    ('Create a character reference sheet', 'reference', 'P01', 'register'),
    ('Evaluate a generated model', 'assess', 'P02', 'accept'),
    ('Fit a base mesh to my body', 'base-stature', 'P04', 'stature'),
    ('The wrong lock of hair behind the ear was edited', 'character-review', 'P06', 'hair'),
    ('Extrude a new hair strand', 'hair-model', 'P06', 'strand'),
    ('Check the topology for triangles', 'topology-check', 'P08', 'edit'),
    ('Check my mesh for non-manifold edges', 'mesh-check', 'P08', 'scan'),
    ('The collar pattern stretches when I raise an arm', 'dynamic-uv', 'P09', 'strain'),
    ('The face shadows look broken', 'ta', 'P10', 'face'),
    ('Rig my character', 'rig', 'P11', 'center'),
    ('Retarget an animation', 'retarget', 'P13', 'reach'),
    ('My character has a sliding foot', 'motion-check', 'P13', 'play'),
    ('Hair swings into the face after a sudden stop', 'physics-check', 'P13', 'isolate'),
    ('My model is missing hair after FBX export', 'material-readback', 'P14', 'readback'),
    ('Live2D blink', 'live2d-rig', None, 'rig'),
    ('Check project progress', 'delivery-review', 'P15', None),
    ('Do not change the rig, check the topology for triangles', 'topology-check', 'P08', 'edit'),
]


def check_editions(lib, base, versions):
    for owner, version in versions.items():
        folder=base/owner
        for lang, target in (('', '.en'), ('.en', '')):
            entry=(folder/f'SKILL{lang}.md').read_text(encoding='utf8')
            header=entry.split('---', 2)[1]
            check(f'name: {owner}\n' in header and f'version: "{version}"' in header, owner)
            check(f'(SKILL{target}.md)' in entry, owner)
            check(f'(references/techniques{lang}.md)' in entry, owner)
            guide=(folder/f'references/techniques{lang}.md').read_text(encoding='utf8')
            check(f'(techniques{target}.md)' in guide, owner)
            for key in re.findall(r'\(references/techniques'+re.escape(lang)+r'\.md#([^)]+)\)',entry):
                check(f'<a id="{key}"></a>' in guide,(owner,lang,key))
        source, routes=lib.methods.book(base,owner)
        translated, routes_en=lib.methods.book(base,owner,'en')
        check(routes==routes_en and source.keys()==translated.keys(),owner)
        for key, (card, refs) in source.items():
            other, refs_en=translated[key]
            check(refs==refs_en and all(other[k]==card[k] for k in ('tasks','stages','files','records')),
                  (owner,key))
            check(all(other[k]!=card[k] for k in ('title','action','check','fallback')),(owner,key))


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
    check_editions(lib,base,versions)
    check(set(versions)==set(bus.names.LABELS), 'name registry mismatch')
    for sid,en,zh,default,*_ in bus.names.SKILLS:
        label=en+' · '+zh
        for edition in ('SKILL.md','SKILL.en.md'):
            check('# '+label in (base/sid/edition).read_text(encoding='utf8'), (sid,edition))
        for name in (en,zh):
            check(bus.plan(name)['task']==default, name)
            for result in (lib.query(bus.OWNERS, name), lib.query(bus.OWNERS,'$daps '+name),
                           lib.query(bus.OWNERS,skill=name)):
                p=result['primary']
                check(p and p['skill']==sid and p['task']==default, name)
    for old,sid in bus.names.FORMER.items():
        check(not (base/old).exists() and lib.query(bus.OWNERS,old)['primary']['skill']==sid, old)
    for phrase in ('用角色建模和通用建模混合制作', 'Combine General Modeling with Character Modeling'):
        mixed=lib.query(bus.OWNERS,phrase)['collaboration']
        check({x['skill'] for x in mixed}=={'character-modeling','daps-general-modeling'}, phrase)
    for phrase in ('把素体拟合到设定集，局部配合通用建模', 'Use General Modeling with Base Mesh Fitting'):
        reply=lib.query(bus.OWNERS,phrase)
        lib.english_methods(reply)
        check({x['skill'] for x in reply['collaboration']}=={'daps-base-mesh-fitting','daps-general-modeling'},phrase)
    check(not lib.query(bus.OWNERS,'角色建模配合素体拟合，不用通用建模').get('collaboration'), 'protected partner')
    for term in ('Live2D 头发物理调试', 'Live2D hair physics'):
        reply=lib.query(bus.OWNERS,term)
        check(reply['primary']['stage'] is None and not reply['alternatives'] and not reply.get('collaboration'),term)
    covered=set()
    for task, stages in lib.route_map()['tasks'].items():
        for stage in stages or [None]:
            flags={'available':['omni']} if task=='face-study' else {}
            plan=bus.plan(task,stage=stage,**flags)
            reply=lib.query(bus.OWNERS,task=task,stage=stage)['primary']
            if task=='base-fit':
                check(plan['state']=='needs_fit_target' and plan['fit_target'] is None
                      and plan['method'] is None and plan['knowledge'] is None, (task,stage))
                # Validate the underlying read-only reference without offering it as a write plan.
                plan = dict(plan, method=lib.practice(bus.FIT,task,stage),
                            knowledge=lib.for_plan(task,stage=stage))
            method=plan['method']
            check(method['available'] and not method['missing_files'],(task,stage))
            check(plan['execution']=='plan_only' and not plan['live_requests'] and plan['signoff'] is None,task)
            check((plan['child'] or 'daps')==reply['skill']==method['skill'],(task,stage))
            check(method['version']==versions[method['skill']] and method['path']==reply['method']['path'],task)
            check(all(method[k] for k in ('action','check','fallback','files')),task)
            check(bool(stage)==bool(method['records'])==bool(plan['knowledge']),task)
            lib.english_methods(plan)
            lib.english_methods(reply)
            english=plan['method']
            check(english['id']==reply['method']['id'] and english['path']==reply['method']['path'] and
                  '/techniques.en.md#' in english['path'] and reply['skill_path'].endswith('SKILL.en.md'),
                  (task,stage))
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
    for prompt,task,stage,key in ENGLISH:
        reply=lib.query(bus.OWNERS,prompt)
        lib.english_methods(reply)
        p=reply['primary']
        check(p and (p['task'],p['stage'])==(task,stage),prompt)
        if key:
            check(p['method']['id']==key and p['plan'].endswith(' --lang en'),prompt)
        else:
            check(reply['state']=='project_status' and not p['plan'],prompt)
    check(lib.query(bus.OWNERS,'Do not modify the rig')['state']=='no_match','protected scope')
    check(lib.query(bus.OWNERS,'Live2D blink',task='rig')['state']=='no_match','filter leakage')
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
                          tasks=len(bus.TASKS),routes=len(covered),bilingual_names=len(bus.names.LABELS)*2,examples=len(EXAMPLES),english_examples=len(ENGLISH),reverse=refs,links=links)))


if __name__=='__main__':
    main()
