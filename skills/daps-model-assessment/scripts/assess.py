"""Read an isolated Blender file and write assessment artifacts only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from decision import PURPOSES,decide,need,report_text


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def read(p):
    return json.loads(p.read_text("utf-8-sig"))


def write(p,value):
    s=value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(s)


def structural_flags(mesh):
    """One linear pass. Leave precise localization and crossing checks to mesh repair."""
    from collections import Counter
    degree=[0]*len(mesh.edges)
    winding=[0]*len(mesh.edges)
    seen=set()
    counts=Counter()
    for face in mesh.polygons:
        vertices=tuple(sorted(face.vertices))
        if vertices in seen:
            counts["duplicate_faces"]+=1
        seen.add(vertices)
        if face.area==0 or len(set(vertices))!=len(vertices):
            counts["degenerate_faces"]+=1
        for e in face.loop_indices:
            i=mesh.loops[e].edge_index
            degree[i]+=1
            winding[i]+=1 if mesh.loops[e].vertex_index==mesh.edges[i].vertices[0] else -1
    for d,w in zip(degree,winding):
        if d>2:
            counts["multi_face_edges"]+=1
        if d==2 and w!=0:
            counts["winding_conflicts"]+=1
    return dict(counts)


def collect(source,version,objects,regions):
    import bpy
    from geometry import inspect_mesh
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    by_name={o.name:o for o in scene.objects if o.type=="MESH"}
    if objects is None:
        objects=sorted(by_name)
    need(objects and len(objects)==len(set(objects)) and set(objects)<=by_name.keys(),
         "请指定本场景中存在且不重复的网格名称")
    need(isinstance(regions,dict) and set(regions)<=set(objects),"区域清单中的对象与所选网格不一致")
    rows=[]
    for name in objects:
        obj=by_name[name]
        data=obj.data
        need(len(data.polygons)>0,"没有可评估的面："+name)
        zones=regions.get(name,[])
        need(isinstance(zones,list),"regions 每个对象对应一个区域数组")
        for spec in zones:
            need(isinstance(spec,dict) and set(spec) in ({"name","vertices"},{"name","group"})
                 and isinstance(spec["name"],str) and spec["name"].strip(),"核对区域名和顶点来源")
            if "vertices" in spec:
                need(isinstance(spec["vertices"],list) and spec["vertices"],"顶点清单为空")
            else:
                need(isinstance(spec["group"],str) and spec["group"].strip(),"顶点组名称为空")
        need(len(set(s["name"] for s in zones))==len(zones),"同一对象不能用重复的计划区域名称")
        row=inspect_mesh(obj,zones)
        row["defects"]=structural_flags(data)
        for flag,present in (("shared",data.users>1),("linked",obj.library or data.library),
              ("rig",obj.find_armature()),("animation",obj.animation_data or data.animation_data),
              ("custom_normals",data.has_custom_normals),("constraints",obj.constraints),
              ("materials",obj.material_slots),("hierarchy",obj.parent or obj.children),
              ("seams",any(e.use_seam or e.use_edge_sharp for e in data.edges))):
            if present and flag not in row["protection"]:
                row["protection"].append(flag)
        if any(r["source"]=="future_action" and not r["vertices"] for r in row["regions"]):
            row["warnings"].append("存在不含有效顶点的计划区域")
        if any(k["empty"] for k in row["shape_keys"]):
            row["warnings"].append("有空键或完全遮罩的键，需确认用途")
        row["limits"].append("基础缺陷仅统计重复面、退化面、多面共边和绕向冲突。交穿、实际画面和组合动作另查。")
        rows.append(row)
    return dict(schema="daps.intake.metrics.1",input_sha256=version,blender=bpy.app.version_string,
        scene=scene.name,scene_meshes=sorted(by_name),frame=scene.frame_current,objects=rows)


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    scope=parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--object",dest="objects",action="append")
    scope.add_argument("--all",action="store_true",help="当前场景的全部网格，包括隐藏对象和替代件")
    parser.add_argument("--brief",type=Path)
    parser.add_argument("--purpose",choices=PURPOSES)
    parser.add_argument("--target")
    parser.add_argument("--triangle-budget",type=int)
    args=parser.parse_args(argv)
    import bpy
    need(bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
         and '--disable-autoexec' in sys.argv,"只在新的后台 Blender 禁用自动执行后运行")
    source=args.source.resolve(strict=True)
    need(source.is_file() and source.suffix.lower()=='.blend',"请提供可编辑的 .blend 源件")
    need(not args.out.exists(),"请选择不存在的新输出目录")
    version=sha(source)
    if args.brief:
        need(all(x is None for x in (args.purpose,args.target,args.triangle_budget)),"有工单时请在工单中统一指定目标和预算")
        brief=read(args.brief)
        need(isinstance(brief,dict) and brief.get('input_sha256')==version,"工单来自其他文件或版本")
    else:
        brief=dict(input_sha256=version,purpose=args.purpose or "unknown",target=args.target or "",
                   scope="selection",motions=[],motion_targets={},regions={},exclude={},checks=[],preserve=[],
                   triangle_budget=args.triangle_budget,hour_limit=None,hours={})
    metrics=collect(source,version,args.objects,brief.get("regions",{}))
    decision=decide(metrics,brief)
    need(sha(source)==version,"评估过程中源文件已改变")
    text=report_text(metrics,brief,decision)
    args.out.mkdir(parents=True,exist_ok=False)
    files={"metrics.json":metrics,"brief.json":brief,"decision.json":decision,"评估报告.md":text}
    for file,body in files.items():
        write(args.out/file,body)
    result=dict(schema="daps.assessment.1",input_sha256=version,
        objects=[r["object"] for r in metrics["objects"]],action=decision["action"],
        status="recommendation_only",signoff=None,
        files={p:sha(args.out/p) for p in files})
    write(args.out/"report.json",result)
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
