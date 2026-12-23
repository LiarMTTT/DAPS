"""blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P fit_blender.py -- --help"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import argparse
import json
import os
import bpy
from fit_contract import (CHILD,SCHEMA,ARTIFACTS,UNVERIFIED,file_hash,need,read,
                          validate_reports,handback,draft)
from fit_source import Source, inspect, details


def plain(v):
    return v.tolist()


def put(path,value):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,ensure_ascii=False,allow_nan=False,default=plain,separators=(',',':'))
        f.write('\n')


def main(args):
    parser=argparse.ArgumentParser(description='Independent neck-open body studies in Blender, rest pose in metres.')
    parser.add_argument('mode',choices=('inspect','build','verify'))
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--object')
    parser.add_argument('--rig')
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--out',type=Path)
    a=parser.parse_args(args)
    need(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute
         and not bpy.data.filepath,'use factory startup, background mode and disabled autoexec')
    path=a.source.resolve(strict=True)
    need(path.is_file() and path.suffix.lower()=='.blend', 'source must be a Blender file')
    need(a.mode=='inspect' or bool(a.out),'supply a study directory')
    folder=a.out.absolute() if a.out else None
    if folder:
        need(folder==folder.resolve() and folder.parent.is_dir() and not path.is_relative_to(folder),'unsafe output or source location')
    for base in ('DAPS_TEST_ROOT','CHARACTER_ART_TEST_ROOT'):
        if folder and os.environ.get(base):
            root=Path(os.environ[base]).resolve(strict=True)
            need(folder.is_relative_to(root) or (root.name=='测试' and (folder.is_relative_to(root.parent/'验收') or (os.environ.get('DAPS_REVIEW_STAGE')=='1' and folder.is_relative_to(root.parent/'重验')))),
                 'choose this batch’s test or review directory')
    if a.mode=='inspect':
        need(not a.plan and bool(a.object)==bool(a.rig),'specify both --object and --rig, or neither')
        result=details(path,a.object,a.rig) if a.object else inspect(path)
        if folder:
            need(not folder.exists(),'registration needs a new directory')
            folder.mkdir()
            put(folder/'inventory.json',result)
            if a.object:
                put(folder/'draft.plan.json',draft(result))
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
        return
    need(not a.object and not a.rig,'take exact object names from the saved plan')
    candidate=folder/'candidate.blend'
    plan_path=folder/'plan.json'
    if a.mode=='build':
        from fit_scene import build
        need(a.plan and a.plan.is_file() and not folder.exists(),'use --plan plus a new output folder')
        plan=read(a.plan)
        source=Source(path,plan)
        folder.mkdir()
        put(plan_path,plan)
        put(folder/'source.json',source.info)
        build(source,candidate,file_hash(plan_path))
        need(file_hash(path)==plan['source_sha256'],'source changed during build')
        print('Saved independent studies:',candidate)
        return
    from fit_verify import verify
    need(not a.plan and candidate.resolve()==candidate and candidate.is_file() and plan_path.resolve()==plan_path,
         'verify uses the saved candidate and its own plan')
    plan=read(plan_path)
    source=Source(path,plan)
    need(all((folder/name).resolve()==folder/name for name in (*ARTIFACTS,'report.json')),
         'linked evidence path')
    need(read(folder/'source.json')==source.info,'registration changed')
    original=file_hash(candidate)
    lines,measurements,reopen=verify(source,candidate,file_hash(plan_path))
    validate_reports(plan,source.info,lines,measurements,reopen)
    need(file_hash(path)==plan['source_sha256'] and file_hash(candidate)==original,'study or source changed while verifying')
    report=folder/'report.json'
    for f,d in zip(ARTIFACTS[2:],(lines,measurements,reopen)):
        x=folder/f
        need(x==x.resolve(),'linked attachment')
        if x.exists():
            need(json.dumps(read(x),sort_keys=True)==json.dumps(d,sort_keys=True,default=plain,ensure_ascii=True),
                 'existing evidence disagrees with independent reopen: '+f)
        else:
            need(not report.exists(),'evidence missing; rebuild to a new directory')
            put(x,d)
    ident=dict(schema=SCHEMA,child=CHILD,status='needs_visual_review',signoff=None,
               blender=bpy.app.version_string,input_sha256=plan['source_sha256'],candidate_sha256=original,
               files={f:file_hash(folder/f) for f in ARTIFACTS},unverified=list(UNVERIFIED))
    if not report.exists():
        put(report,ident)
    need(read(report)==ident,'report changed')
    print(json.dumps(handback(report,path,candidate),ensure_ascii=False))


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
