"""Compare the effective displacements of a bilateral relative shape key and its L/R pair."""
import math


def inspect(obj,whole,left,right,tolerance=None):
    import numpy as np
    if obj.type!='MESH' or obj.mode!='OBJECT' or len({whole,left,right})!=3:
        raise ValueError('需要对象模式网格和三个不同的键名')
    if tolerance is not None and (not math.isfinite(tolerance) or tolerance<0):
        raise ValueError('容差必须是非负有限值，单位为对象局部坐标')
    keys=obj.data.shape_keys
    if not keys or not keys.use_relative or not obj.data.vertices:
        raise ValueError('需要非空网格和相对形态键')
    base=keys.reference_key
    n=len(obj.data.vertices)
    def coords(block):
        if len(block.data)!=n:
            raise ValueError('键与基础网格点数不同')
        points=np.empty(n*3,dtype=np.float32)
        block.data.foreach_get('co',points)
        if not np.isfinite(points).all():
            raise ValueError('检测到无效坐标')
        return points.reshape(n,3).astype(np.float64)
    reference=coords(base)
    masks={}
    def delta(name):
        block=keys.key_blocks.get(name)
        if not block or block==base or block.relative_key!=base:
            raise ValueError('未找到直接相对同一基形的键 '+name)
        if block.mute:
            raise ValueError('键已静音，不能作为可用输入 '+name)
        d=coords(block)-reference
        if block.vertex_group:
            group=obj.vertex_groups.get(block.vertex_group)
            if group is None:
                raise ValueError('缺少形态键依赖的顶点组 '+block.vertex_group)
            weight=np.fromiter((next((g.weight for g in v.groups if g.group==group.index),0.0)
                                for v in obj.data.vertices),dtype=np.float64,count=n)
            if not np.isfinite(weight).all() or np.any(weight<0) or np.any(weight>1):
                raise ValueError('遮罩权重无效')
            d*=weight[:,None]
            masks[name]=group.name
        return d
    target,a,b=(delta(k) for k in (whole,left,right))
    norm=lambda p: np.linalg.norm(p,axis=1)
    residual=norm(a+b-target)
    affected=norm(target)>0
    moved_a,moved_b=norm(a)>0,norm(b)>0
    if not affected.any():
        raise ValueError('双侧原键未产生有效位移，无法作为对照')
    warnings=[]
    if not moved_a.any() or not moved_b.any():
        warnings.append('empty_side')
    if np.array_equal(a,b):
        warnings.append('identical_sides')
    outside=int(np.count_nonzero(residual>tolerance)) if tolerance is not None else None
    status='review_split' if warnings or outside else 'needs_visual_review'
    return dict(schema='daps.character.split.1',status=status,object=obj.name,base=base.name,
                whole=whole,left=left,right=right,masks=masks,vertices=n,
                affected=int(affected.sum()),active_left=int(moved_a.sum()),active_right=int(moved_b.sum()),
                overlap=int(np.count_nonzero(moved_a & moved_b)),warnings=warnings,
                tolerance_local=tolerance,outside_tolerance=outside,
                max_residual_local=float(residual.max()),rms_local=float(np.sqrt(np.mean(residual**2))),
                worst_vertex=int(residual.argmax()) if residual.max()>0 else None,read_only=True,signoff=None,
                coverage='只核同一对象基形上的单位键位移和顶点组。左右语义、实际滑块范围、驱动、变换、修改器与渲染另验。')


def main():
    import bpy
    import argparse
    import json
    import sys
    from pathlib import Path
    flags = sys.argv[:sys.argv.index('--')] if '--' in sys.argv else []
    if not bpy.app.background or bpy.data.filepath or not {'--factory-startup','--disable-autoexec','--offline-mode'} <= set(flags):
        raise ValueError('请用全新后台 Blender，禁用脚本自动运行并离线打开')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    parser.add_argument('--object',required=True)
    for key in ('whole','left','right'):
        parser.add_argument('--'+key,required=True)
    parser.add_argument('--tolerance',type=float)
    args=parser.parse_args(sys.argv[len(flags)+1:])
    f=args.file.resolve(strict=True)
    if not f.is_file() or f.suffix.lower()!='.blend':
        parser.error('仅接受已保存的 .blend 文件')
    if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False):
        raise RuntimeError('无法重开输入')
    objs=[o for o in bpy.context.scene.objects if o.name==args.object]
    if len(objs)!=1:
        parser.error('当前场景中没有唯一同名对象')
    result=inspect(objs[0],args.whole,args.left,args.right,args.tolerance)
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf8')
    print('DAPS_JSON '+json.dumps(result,ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    main()
