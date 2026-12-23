"""Exercise an unpacked DAPS pick tool in a factory Blender session, without user files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def create_sample(base, target):
    import bpy
    import numpy as np
    flags = sys.argv[:sys.argv.index('--')]
    require(bpy.app.background and not bpy.data.filepath and
            {'--factory-startup', '--disable-autoexec', '--offline-mode'} <= set(flags), 'use factory Blender')
    require(not target.exists() and target.parent == Path.cwd().resolve(), 'invalid fixture directory')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx = bpy.context
    m = bpy.data.meshes.new('TestGrid')
    m.from_pydata([(x,0,z) for z in (-1,0,1) for x in (-1,0,1)], [],
                  [(i,i+1,i+4,i+3) for i in (0,1,3,4)])
    m.update()
    m.uv_layers.new(name='Control')
    ob = bpy.data.objects.new('Grid',m)
    ctx.scene.collection.objects.link(ob)
    ob.select_set(True)
    ctx.view_layer.objects.active = ob
    ctx.view_layer.update()
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(target),check_existing=False), 'save sample')

    sys.path.insert(0,str(base/'daps/scripts'))
    from daps_blender import pick_blender as picker, pick_panel
    require(Path(picker.uv.__file__).resolve() == base/'daps-general-modeling/scripts/uv_mesh.py',
            'wrong shared module')
    pick_panel.register()
    try:
        require(hasattr(bpy.types.WindowManager,'daps_pick_start'), 'panel registration failed')
    finally:
        pick_panel.unregister()
    require(not hasattr(bpy.types.WindowManager,'daps_pick_start'), 'panel cleanup failed')
    original = picker.bits(ob,'select')
    original_mode = tuple(ctx.tool_settings.mesh_select_mode)
    token = picker.read_base(ctx,ob).token
    p = picker.Picker()
    p.define(ctx,[0,1,2,3],[],expected_token=token)
    key = p.begin(ctx,views()[0])
    first = p.evaluate(ctx,key,stroke(),4)
    require(first['state']=='needs_second_view', 'first view must not authorize selection')
    second = p.evaluate(ctx,key,stroke(),4,views()[1])
    require(second['state']=='needs_visual_review', str(second['issues']))
    edges = p.select(ctx,key,second['views'][1])
    require(len(edges)==2 and {e.index for e in m.edges if e.select}==set(edges), 'wrong selected edges')
    require(p.restore(ctx)=='restored', 'restore failed')
    require(all(np.array_equal(a,b) for a,b in zip(original,picker.bits(ob,'select'))) and
            tuple(ctx.tool_settings.mesh_select_mode)==original_mode, 'selection did not round-trip')
    require(picker.read_base(ctx,ob).token == token, 'mesh or UV changed')
    print('DAPS_PICK_OK')


def views():
    return [dict(center=[0,0,0],yaw=a,pitch=0,width=4,size=[800,800],depth=6) for a in (0,25)]


def stroke():
    return [[.5,.625],[.5,.375]]


def check(base, blender, sandbox):
    require(base.is_dir() and sandbox.is_dir() and not sandbox.is_relative_to(base), 'use a separate test folder')
    require(sandbox==Path(tempfile.gettempdir()).resolve(), 'set TEMP/TMP/TMPDIR to the test folder')
    with tempfile.TemporaryDirectory(dir=sandbox,prefix='pick-') as tmp:
        location=Path(tmp).resolve()
        def launch(script,*args,expected=0,contains=None):
            # Blender can ignore PYTHONDONTWRITEBYTECODE when running isolated.
            cmd=[str(blender),'--background','--factory-startup','--disable-autoexec','--offline-mode',
                 '--python-exit-code','2','--python-expr','import sys; sys.dont_write_bytecode=True',
                 '--python',str(script),'--',*map(str,args)]
            p=subprocess.run(cmd,cwd=location,capture_output=True,encoding='utf8',errors='replace',timeout=90)
            logs=p.stdout+p.stderr
            require(p.returncode==expected and (not contains or contains in logs),logs[-2200:])
        target=location/'grid.blend'
        launch(Path(__file__).resolve(),base,target,contains='DAPS_PICK_OK')
        start=hashlib.sha256(target.read_bytes()).hexdigest()
        cli=base/'daps/scripts/daps_blender/pick_cli.py'
        main=base/'daps/scripts/bus.py'
        info=location/'inspect.json'
        launch(cli,'--source',target,'--object','Grid','--out',info)
        data=json.loads(info.read_text(encoding='utf8'))
        require(data['object']=='Grid' and data['source_sha256']==start,'inspection mismatch')
        request=dict(schema='daps.pick.request.1',object='Grid',token=data['token'],source_sha256=start,
                     scope=[0,1,2,3],locked=[],views=views(),stroke=stroke(),radius=4)
        req=location/'request.json'
        out=location/'review.json'
        def run(values,label):
            req.write_text(json.dumps(values),encoding='utf8')
            dest=location/label
            launch(cli,'--source',target,'--request',req,'--out',dest)
            return json.loads(dest.read_text(encoding='utf8'))['report']
        report=run(request,out.name)
        require(report['state']=='needs_visual_review' and report['chain']['vertices'] in ([1,4,7],[7,4,1])
                and report['cut_authorized'] is False and report['signoff'] is None, 'invalid review')
        reply=json.loads(subprocess.check_output([sys.executable,'-I','-B','-X','utf8',main,'handback',out,
                                                  '--source',target],cwd=location,encoding='utf8',timeout=60))
        require(reply['source_checked'] and not reply.get('cut_authorized') and reply.get('signoff') is None,
                'invalid handback')
        protected=run(dict(request,locked=[0]),'locked.json')
        require(protected['state']=='reselect' and protected['chain'] is None, 'lock ignored')
        req.write_text(json.dumps(dict(request,token='outdated')),encoding='utf8')
        stale=location/'stale.json'
        launch(cli,'--source',target,'--request',req,'--out',stale,expected=2,contains='mesh, material, transform or UV changed')
        require(not stale.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==start,'source or output changed')
        print(json.dumps(dict(panel_registration=True,selection_restored=True,source_unchanged=True,
                              review=report['state'],chain=report['chain']['vertices'],locked=protected['state'],
                              stale_rejected=True,handback=True,cut_authorized=False,signoff=None)))


if __name__=='__main__':
    if 'bpy' in sys.modules:
        path,target=sys.argv[sys.argv.index('--')+1:]
        create_sample(Path(path),Path(target))
    else:
        ap=argparse.ArgumentParser(description=__doc__)
        ap.add_argument('--skills',default=Path(__file__).resolve().parents[1]/'skills',type=Path)
        args=ap.parse_args()
        check(args.skills.resolve(strict=True),Path(os.environ['BLENDER_BIN']).resolve(strict=True),
              Path(os.environ['DAPS_TEST_ROOT']).resolve(strict=True))
