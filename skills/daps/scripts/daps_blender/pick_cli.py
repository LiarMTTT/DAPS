"""Recheck a draft against the actual saved Blender mesh. Run only in an empty background process."""
import argparse
import json
from pathlib import Path
import sys


def main():
    import bpy
    if not (bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
            and '--disable-autoexec' in sys.argv and '--' in sys.argv):
        raise RuntimeError('use a new --background --factory-startup --disable-autoexec process')
    sys.dont_write_bytecode = True
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from daps_blender import pick_blender as native, selection
    from daps_blender.dispatch import require
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--object', help='inspect one exact mesh and its current version')
    p.add_argument('--request', type=Path)
    p.add_argument('--out', type=Path)
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    src = args.source.resolve(strict=True)
    require(src.suffix.lower()=='.blend','expected a .blend working copy')
    require(not args.out or (args.out.suffix=='.json' and not args.out.exists()
            and args.out.absolute().parent==args.out.resolve().parent),'choose a new JSON path')
    before = native.file_hash(src)
    request = None
    if args.request:
        request = json.loads(args.request.read_text('utf-8-sig'))
        require(request['source_sha256']==before and (not args.object or args.object==request['object']),
                'wrong .blend or object')
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
    ctx = bpy.context
    name = request['object'] if request else args.object
    if not name:
        answer = {'source_sha256':before,'meshes':[ob.name for ob in ctx.scene.objects if ob.type=='MESH']}
    else:
        ob = ctx.view_layer.objects.get(name)
        require(ob is not None and ob.type=='MESH', 'target mesh not in view layer')
        ctx.view_layer.objects.active = ob
        if request:
            result = native.inspect(ctx,ob,request,before)
            selection.review(result)
            answer = dict(schema='daps.pick.review.1',source_sha256=before,object=name,report=result,
                          digest=selection.digest([before,name,result]))
        else:
            m = native.read_base(ctx,ob)
            answer = dict(source_sha256=before,object=name,token=m.token,mesh=m.describe())
    require(native.file_hash(src)==before,'source changed while reading')
    raw = json.dumps(answer,ensure_ascii=False,allow_nan=False,indent=2)
    if args.out:
        with args.out.open('x',encoding='utf-8') as f:
            f.write(raw+'\n')
        print('DAPS',answer.get('report',{}).get('state','inspected'),args.out.name)
    else:
        print(raw)


if __name__ == '__main__':
    main()
