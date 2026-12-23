"""DAPS mesh diagnosis and candidate repair, exclusively in an empty Blender background process."""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import sys

import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

from daps_mesh_highlight.analyze import Data,TYPES,need,scan
from daps_mesh_highlight.corrections import ACTIONS,proposals,make_copy
from daps_mesh_highlight.display import draw_scene,groups


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def write(path,data):
    with path.open('x',encoding='utf8') as out:
        json.dump(data,out,separators=(',',':'),allow_nan=False,ensure_ascii=False)


def open_object(path,name):
    need(path.suffix.lower()=='.blend','使用保存的 .blend 工作副本')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and (not name or o.name==name)]
    need(len(meshes)==1,'指定唯一的网格 --object')
    return meshes[0]


def process(args):
    source=digest(args.source)
    plan=None
    if args.cmd=='fix':
        plan=json.loads(args.plan.read_text('utf-8-sig'))
        need(plan['file_sha256']==source and (not args.object or args.object==plan['object']),
             '不能在另一版本套用计划')
    obj=open_object(args.source,plan['object'] if plan else args.object)
    inp=Data(obj)
    if plan:
        candidate,changes,after=make_copy(obj,plan,only=args.only or ())
        # Replace the datablock in this isolated memory copy, preserving relative image references.
        obj.data=candidate.data
        bpy.data.objects.remove(candidate,do_unlink=True)
        bpy.context.view_layer.update()
        pre_save=Data(obj)
        name=obj.name
        path=args.out/'candidate.blend'
        bpy.context.preferences.filepaths.save_version=0
        bpy.context.preferences.filepaths.file_preview_type='NONE'
        need(not path.exists(),'拒绝覆盖旧工程')
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=True,check_existing=False)
        obj=open_object(path,name)
        d=Data(obj)
        need(d.token==pre_save.token,'保存后数据发生变化')
        report=scan(d,**plan['options'])
        need(report['counts']==after['counts'],'复开后问题计数变化')
        changes.update(source_token=inp.token,result_token=d.token,plan_sha256=digest(args.plan))
        write(args.out/'changes.json',changes)
        version=digest(path)
    else:
        d=inp
        report=scan(d,intersections=not args.no_crossings,near=args.near,sliver=args.sliver)
        version=source
    report['file_sha256']=version
    proposed=proposals(obj,d,report)
    proposed['file_sha256']=version
    write(args.out/'scan.json',report)
    out_plan='next-plan.json' if plan else 'plan.json'
    write(args.out/out_plan,proposed)
    focus=(args.focus,args.index) if args.focus else None
    locator=None
    if focus:
        need(not args.no_png and not args.json_only,'定位图需要启用预览')
        sets=groups(report,args.focus)
        need(0<=args.index<len(sets),'指定焦点超出范围')
        anchor=report['crossing_groups'][args.index]['anchor'] if args.focus=='crossing' else args.index
        item=report['issues'][args.focus][anchor]
        locator=dict(category=args.focus,index=args.index,anchor=anchor,indices=item['indices'],at=item['at'])
    display=[] if args.json_only else draw_scene(d,report,args.out,visible=args.show or (),
              xray=args.xray,proof=not args.no_png,width=args.pixels,focus=focus)
    need(digest(args.source)==source,'原件已改变')
    return dict(schema='daps.mesh.result.1',operation=args.cmd,object=d.name,token=d.token,
        source_token=inp.token,input_sha256=source,target_sha256=version,
        blender=bpy.app.version_string,counts=report['counts'],coverage=report['coverage'],
        crossing_regions=len(report['crossing_groups']),size=report['size'],
        proposals=dict(Counter(op['kind'] for op in proposed['actions'])),protected=proposed['blocked'],
        focus=locator,display=display,files={f.name:digest(f) for f in sorted(args.out.iterdir()) if f.is_file()},
        requires_uv_recheck=bool(plan),status='needs_visual_review',signoff=None)


def main():
    need(bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
         and '--disable-autoexec' in sys.argv,'只允许在全新的、禁用自动执行的后台 Blender 里使用')
    p=argparse.ArgumentParser(description=__doc__)
    cmds=p.add_subparsers(dest='cmd',required=True)
    for name in ('scan','fix'):
        c=cmds.add_parser(name)
        c.add_argument('source',type=Path)
        c.add_argument('out',type=Path)
        c.add_argument('--object')
        c.add_argument('--show',choices=list(TYPES),nargs='+')
        c.add_argument('--xray',action='store_true')
        c.add_argument('--focus',choices=list(TYPES))
        c.add_argument('--index',type=int,default=0)
        c.add_argument('--pixels',type=int,default=900)
        c.add_argument('--json-only',action='store_true')
        c.add_argument('--no-png',action='store_true')
        if name=='scan':
            c.add_argument('--no-crossings',action='store_true')
            c.add_argument('--near',type=float,default=1e-6)
            c.add_argument('--sliver',type=float,default=100.)
        else:
            c.add_argument('--plan',type=Path,required=True)
            c.add_argument('--only',choices=ACTIONS,nargs='+')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.source=args.source.resolve(strict=True)
    args.out=args.out.resolve()
    args.out.mkdir(exist_ok=False,parents=True)
    try:
        result=process(args)
        write(args.out/'report.json',result)
        print('DAPS MESH',args.cmd,result['object'],result['counts'],'regions',result['crossing_regions'],
              'proposals',result['proposals'],'blocked',result['protected'],flush=True)
    except Exception as e:
        write(args.out/'failed.json',dict(status='failed',reason=str(e)))
        raise


if __name__=='__main__':
    main()
