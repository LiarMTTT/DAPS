"""Read-only pre-edit scope check for mesh islands and classic Blender curve strands."""


def mesh_island(mesh,seed,protected):
    n=len(mesh.vertices)
    if seed is None or not 0<=seed<n or any(i<0 or i>=n for i in protected):
        raise ValueError('网格需指定有效的起点与保护点编号')
    graph=[[] for _ in range(n)]
    for e in mesh.edges:
        i,j=e.vertices
        graph[i].append(j)
        graph[j].append(i)
    seen={seed}
    stack=[seed]
    while stack:
        for other in graph[stack.pop()]:
            if other not in seen:
                seen.add(other)
                stack.append(other)
    return dict(seed=seed,vertices=len(seen),mesh_vertices=n,protected_hits=sorted(seen.intersection(protected)))


def inspect(obj,objects,seed=None,protect=(),spline=None):
    if obj.type not in ('MESH','CURVE') or obj.mode!='OBJECT':
        raise ValueError('仅支持对象模式的网格或传统曲线。Hair Curves、节点生成与实例需另查')
    objects=list(objects)
    users=sorted(o.name for o in objects if o!=obj and o.data==obj.data)
    risks=['shared_object_data'] if users else []
    if obj.library or obj.data.library:
        risks.append('library_link')
    result=dict(schema='daps.strand.scope.1',target=obj.name,kind=obj.type,shared_data=users,
                read_only=True,signoff=None,risks=risks,
                coverage='原网格边连通或传统曲线及其倒角、收尖共享关系。节点、约束、修改器、动画与实际发束归属另查。')
    if obj.type=='MESH':
        if spline is not None:
            raise ValueError('网格不使用样条编号')
        region=mesh_island(obj.data,seed,protect)
        result['region']=region
        if region['protected_hits']:
            risks.append('connected_to_protected_vertices')
        if not protect:
            risks.append('no_protected_vertices_tested')
    else:
        if seed is not None or protect:
            raise ValueError('曲线不能用网格顶点号确定保护范围')
        curve=obj.data
        count=len(curve.splines)
        if count==0 or (spline is not None and not 0<=spline<count):
            raise ValueError('目标样条不存在')
        if count>1 and spline is None:
            risks.append('choose_spline')
        profiles=[]
        for attr in ('bevel_object','taper_object'):
            ref=getattr(curve,attr,None)
            if ref is None:
                continue
            others=set()
            for other in objects:
                if other==obj or other.type!='CURVE':
                    continue
                for field in ('bevel_object','taper_object'):
                    ptr=getattr(other.data,field,None)
                    if ptr and (ptr==ref or ptr.data==ref.data):
                        others.add(other.name)
            profiles.append(dict(role=attr,name=ref.name,other_strands=sorted(others)))
            if others or count>1:
                risks.append('shared_'+attr)
        result.update(splines=count,spline=spline,profiles=profiles)
    result['status']='review_scope' if risks else 'needs_visual_review'
    return result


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
    parser.add_argument('--seed',type=int)
    parser.add_argument('--protect',type=int,action='append',default=[])
    parser.add_argument('--spline',type=int)
    args=parser.parse_args(sys.argv[len(flags)+1:])
    f=args.file.resolve(strict=True)
    if not f.is_file() or f.suffix.lower()!='.blend':
        parser.error('仅接受已保存的 .blend 文件')
    if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False):
        raise RuntimeError('无法重开输入')
    objs=[o for o in bpy.context.scene.objects if o.name==args.object]
    if len(objs)!=1:
        parser.error('当前场景中没有唯一同名对象')
    result=inspect(objs[0],bpy.data.objects,args.seed,args.protect,args.spline)
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf8')
    print('DAPS_JSON '+json.dumps(result,ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    main()
