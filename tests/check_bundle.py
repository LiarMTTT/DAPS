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
    ('对照原件与候选复查网格体','assess','P08'),
    ('只读复查重拓扑前后的网格','assess','P08'),
    ('先做好全身拓扑，再还原形态键','topology-plan','P08'),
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
    ('给角色整理手脚 IK 控件和面部控制器','controls','P11'),
    ('角色控件：只读试动手腕','controls-check','P11'),
    ('不启动 Maya，离线分析 HumanIK 文件','controls-check','P11'),
    ('离线查看 .ma 角色控件','controls-check','P11'),
    ('HumanIK 工作原理','controls-route','P11'),
    ('只读检查 HumanIK 骨架权重','rig-check','P11'),
    ('切换 IK/FK 时手腕跳变','controls-check','P11'),
    ('膝盖极向翻转','controls-check','P11'),
    ('给两只手加个双手总控','controls','P11'),
    ('切换手部跟随空间后跳了一下','controls-check','P11'),
    ('画面里看不到角色控件','controls-check','P11'),
    ('工业级绑定方案有哪些，能用在什么内容','controls-route','P11'),
    ('角色控件：整理成一套路线规范','controls-route','P11'),
    ('控件体系包括哪些','controls-route','P11'),
    ('主角应该用 Rigify 还是 Auto-Rig Pro','controls-route','P11'),
    ('面捕比较 FACS、ARKit 与 MetaHuman','controls-route','P11'),
    ('全身 IK 控件怎么选','controls-route','P11'),
    ('CAT、Biped、AdvancedSkeleton 的适用方向','controls-route','P11'),
    ('什么是 ARP','controls-route','P11'),
    ('ARP 适合什么','controls-route','P11'),
    ('CAT 适合什么','controls-route','P11'),
    ('游戏用什么控制器','controls-route','P11'),
    ('双人交接长柄道具','controls-route','P11'),
    ('要给游戏团队继续用，双手交接长柄道具，选什么方案','controls-route','P11'),
    ('直播眨眼和嘴型','controls-route','P11'),
    ('面捕怎么串','controls-route','P11'),
    ('面捕怎么接','controls-route','P11'),
    ('ARKit 怎么映射 VRM 眨眼和口型','controls-route','P11'),
    ('面捕有 ARKit，怎么映射到 MetaHuman','controls-route','P11'),
    ('面捕眨眼不动','controls-check','P11'),
    ('控件怎么选不到','controls-check','P11'),
    ('怎么选中 Rigify 的控件','controls-check','P11'),
    ('Control Rig 手柄拖不动','controls-check','P11'),
    ('Rigify 和 ARP 都拖不动','controls-check','P11'),
    ('ARP 切 IK/FK 跳变','controls-check','P11'),
    ('双人交接长柄道具做动画','animate','P13'),
    ('做一把双人交接用的武器','mesh','P02'),
    ('面捕口型导出后失效','model','P14'),
    ('查看直播口型的形态键','model','P12'),
    ('已有模型能直接用吗','assess','P02'),
    ('检查 ARP 权重','rig-check','P11'),
    ('Rigify 和 ARP 权重检查','rig-check','P11'),
    ('检查角色控制器的跟随权重','controls-check','P11'),
    ('我的 Picker 选不到手指','controls-check','P11'),
    ('检查样条 IK 有没有目标','controls-check','P11'),
    ('给角色做 Picker','controls','P11'),
    ('Rigify 权重检查','rig-check','P11'),
    ('检查头发物理','physics-check','P13'),
    ('制作带手脚 IK 控件的 UE 骨架预设','rig-presets','P11'),
    ('不要改角色控件，只查肩膀蒙皮权重','rig-check','P11'),
    ('独立重绑','rig','P11'),
    ('给这个角色重新绑骨并配权','rig','P11'),
    ('把新模型去掉原绑定自己绑，跟原版对比一下','rig','P11'),
    ('独立重绑后和原版对照','rig','P11'),
    ('复查独立重绑的肩部、膝盖和肘部','rig-check','P11'),
    ('对照原绑定和独立重绑，复查肩膀、腿根和膝盖','rig-check','P11'),
    ('骨骼与蒙皮：分关节复核','rig-check','P11'),
    ('不要重绑，只看原绑定的屈肘','rig-check','P11'),
    ('用已有控件做走路动画','animate','P13'),
    ('角色控件：Live2D 眨眼','live2d-rig',None),
    ('转身急停时马尾甩进脸里','physics-check','P13'),
    ('FBX 导出后头发不见了','material-readback','P14'),
    ('只看进度','delivery-review','P15'),
    ('Live2D 眨眼中间翻面','live2d-rig',None)
]


ENGLISH = [
    ('Use the supplied character sheets as is', 'reference', 'P01', 'register'),
    ('Inspect the quality of my mesh', 'assess', 'P02', 'accept'),
    ('Compare the original mesh and the candidate mesh', 'assess', 'P08', 'salvage'),
    ('Review the mesh before and after retopology', 'assess', 'P08', 'salvage'),
    ('Retopologize this character', 'topology-plan', 'P08', 'density'),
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
    ('Organize the character controls for posing', 'controls', 'P11', 'layout'),
    ('Character Controls: test the left wrist', 'controls-check', 'P11', 'response'),
    ('My wrist pops when switching from IK to FK', 'controls-check', 'P11', 'response'),
    ('The elbow pole vector flips', 'controls-check', 'P11', 'response'),
    ('Build an offset control for both hands', 'controls', 'P11', 'layout'),
    ('Check a facial slider', 'controls-check', 'P11', 'response'),
    ('My hand jumps when I switch spaces', 'controls-check', 'P11', 'response'),
    ('Which rigging system should I choose for a game?', 'controls-route', 'P11', 'route'),
    ('Compare mGear and AdvancedSkeleton', 'controls-route', 'P11', 'route'),
    ('Compare CAT vs Biped', 'controls-route', 'P11', 'route'),
    ('Compare HumanIK and UE Control Rig', 'controls-route', 'P11', 'route'),
    ('What is ARKit used for?', 'controls-route', 'P11', 'route'),
    ('What is ARP?', 'controls-route', 'P11', 'route'),
    ('What is Auto-Rig Pro?', 'controls-route', 'P11', 'route'),
    ('What is CAT?', 'controls-route', 'P11', 'route'),
    ('What is Biped?', 'controls-route', 'P11', 'route'),
    ('How do we map ARKit to MetaHuman?', 'controls-route', 'P11', 'route'),
    ('How do I connect facial capture to VRM?', 'controls-route', 'P11', 'route'),
    ('Two characters hand over a prop', 'controls-route', 'P11', 'route'),
    ('How do I stream blinks and lip sync?', 'controls-route', 'P11', 'route'),
    ('Animate a two-handed prop handoff', 'animate', 'P13', 'curve'),
    ('How do I select the Rigify controls?', 'controls-check', 'P11', 'response'),
    ("I can't select the Control Rig handle", 'controls-check', 'P11', 'response'),
    ("The controls won't move in ARP", 'controls-check', 'P11', 'response'),
    ('Build a character picker', 'controls', 'P11', 'layout'),
    ('Test spline IK', 'controls-check', 'P11', 'response'),
    ('Check the gaze target', 'controls-check', 'P11', 'response'),
    ('Inspect saved HumanIK wiring offline', 'controls-check', 'P11', 'response'),
    ('Offline review of .ma controls', 'controls-check', 'P11', 'response'),
    ('How does HumanIK work?', 'controls-route', 'P11', 'route'),
    ('How do I use HumanIK?', 'controls-route', 'P11', 'route'),
    ('Diagnose a broken finger slider', 'controls-check', 'P11', 'response'),
    ('Make a VRC rig preset with IK controls', 'rig-presets', 'P11', 'profile'),
    ('Do not change the controllers, check the skin weights', 'rig-check', 'P11', 'volume'),
    ('Rebind this character from scratch', 'rig', 'P11', 'center'),
    ('Review the original rig and the independent rebind', 'rig-check', 'P11', 'volume'),
    ('Compare the original rig to the new rig at the elbow', 'rig-check', 'P11', 'volume'),
    ('Compare two rigs at the knee', 'rig-check', 'P11', 'volume'),
    ('Retarget an animation with existing hand controls', 'retarget', 'P13', 'reach'),
    ('Check Live2D controls', 'live2d-check', None, 'runtime'),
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
    for prompt in ('Do not rebind this character', '不要重绑这个角色'):
        check(lib.query(bus.OWNERS,prompt)['state']=='no_match',prompt)
    review=lib.query(bus.OWNERS,'只看原绑定和重绑的屈肘差别')['primary']
    check(review.get('access')=='read_only' and bus.plan('rig-check').get('access')=='read_only','rig inspection')
    for task in ('rig','rig-check'):
        plan=bus.plan(task)
        check('daps-rigging/references/joint-review.md' in str(plan['method']['files']), task)
        lib.english_methods(plan)
        check('daps-rigging/references/joint-review.en.md' in str(plan['method']['files']), task)
    check(bus.plan('controls-check')['access']=='read_only','control inspection plan')
    check('inspect_maya_ascii.py' in bus.plan('controls-check')['notes'][0], 'offline inspection plan')
    for question in ('离线查看 .ma 角色控件','Offline analysis of HumanIK files','Read saved HumanIK wiring'):
        answer=lib.query(bus.OWNERS,question)['primary']
        check(answer['task']=='controls-check' and answer['access']=='read_only' and
              answer['method']['id']=='response' and
              'inspect_maya_ascii.py' in str(bus.plan(answer['task'])['method']['files']),question)
    check(bus.plan('controls-route')['access']=='read_only','control route plan')
    for task in bus.CHILDREN[bus.CONTROLS]:
        plan=bus.plan(task)
        lib.english_methods(plan)
        check(plan['notes'] and not re.search(r'[\u3400-\u9fff]', ' '.join(plan['notes'])),task)
        if task=='controls-check':
            check('inspect_maya_ascii.py' in plan['notes'][0] and 'license' in plan['notes'][0],task)
        if task=='controls-route':
            check('route.py --list --lang en' in plan['notes'][0],task)
    for question in ('角色控件路线图','Compare ARKit and MetaHuman','How do I choose a full body IK solver?',
                     '双人短片要交给游戏团队，双手交接长柄道具，直播眨眼和嘴型。Rigify 和 ARP 怎么选，面捕怎么串？'):
        reply=lib.query(bus.OWNERS,question)
        check(reply['primary']['task']=='controls-route' and reply['primary']['access']=='read_only'
              and not reply.get('collaboration') and not reply.get('related_tasks')
              and not reply['alternatives'],question)
    for question in ('Check my color picker','How do I choose a color picker?', 'What is a cat?',
                     'Compare illustration categories', 'Compare sharp corners', 'catalog 怎么选', '比较 sharp 边角'):
        check((lib.query(bus.OWNERS,question).get('primary') or {}).get('skill') !=
              'daps-character-controls',question)
    for question in ('只读检查角色控制器','Inspect the rig controls'):
        reply=lib.query(bus.OWNERS,question)
        check(reply['primary']['access']=='read_only' and not reply.get('collaboration')
              and 'controls' not in reply.get('related_tasks',())
              and not any(item['task']=='controls' for item in reply['alternatives']),question)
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
