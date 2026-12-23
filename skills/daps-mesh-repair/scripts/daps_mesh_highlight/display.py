"""Standalone, script-free Blender inspection scene with categorized marker geometry."""
from math import pi, radians

import bpy
import numpy as np
from mathutils import Vector

from .analyze import TYPES,need,array

def groups(report,kind):
    if kind=='crossing':
        return [g['pairs'] for g in report['crossing_groups']]
    return [[i] for i in range(report['counts'][kind])]


def positions(d,report,kind,subset=None):
    """Return marker centers and true mesh-edge or intersection segments in world space."""
    rows=report['issues'][kind]
    selected=range(len(rows)) if subset is None else subset
    lines=[]
    points=[]
    if kind=='crossing' and subset is None:
        anchors={g['anchor'] for g in report['crossing_groups']}
    else:
        anchors=None
    for i in selected:
        row=rows[i]
        lines.extend(d.segments(kind,row))
        if (kind!='boundary' or not np.ptp(d.world[row['vertices']],axis=0).any()) and (anchors is None or i in anchors):
            points.append(row['at'])
    return points,lines


def local_frame(d,row,fs,vertices,direction):
    """View even a tiny or edge-on fault across the surfaces, at its own scale."""
    patch=d.world[vertices]
    span=float(np.linalg.norm(np.ptp(patch,axis=0)))
    points=d.world[row['vertices']]
    focus=float(np.linalg.norm(np.ptp(points,axis=0)))
    normals=d.normals[np.isin(d.pid,list(fs)) & (d.area>d.area_epsilon)]
    if len(normals):
        ref=normals[0]
        aligned=normals*np.where(normals@ref>=0.,1.,-1.)[:,None]
        axis=Vector(aligned.mean(0)).normalized()
    else:
        axis=Vector(np.linalg.svd(patch-patch.mean(0),full_matrices=False)[2][-1])
    if axis.dot(direction)<0:
        axis.negate()
    axis=(axis+direction*.15).normalized()
    return axis,max(d.scale*1.e-6,focus*2.1,span*.26)


def pin_mesh(points,segments,radius):
    """Octahedral points and six-sided tubes, one mesh per issue class."""
    pts=np.asarray(points,dtype=float).reshape(-1,3)
    lines=np.asarray(segments,dtype=float).reshape(-1,2,3)
    vertices=[]
    faces=[]
    size=0
    if len(pts):
        template=np.vstack([np.eye(3),-np.eye(3)])*radius
        tris=np.array([[0,1,2],[1,3,2],[3,4,2],[4,0,2],[0,5,1],[1,5,3],[3,5,4],[4,5,0]])
        vertices.extend((pts[:,None]+template).reshape(-1,3).tolist())
        faces.extend((np.arange(len(pts))[:,None,None]*6+tris).reshape(-1,3).tolist())
        size=len(vertices)
    if len(lines):
        ab=lines[:,1]-lines[:,0]
        den=np.linalg.norm(ab,axis=1)
        use=den>1e-14
        lines=lines[use]
        axes=ab[use]/den[use,None]
        u=np.cross(axes,np.eye(3)[np.argmin(abs(axes),axis=1)])
        u/=np.linalg.norm(u,axis=1)[:,None]
        v=np.cross(axes,u)
        t=np.arange(6)*pi/3.
        ring=(u[:,None]*np.cos(t)[None,:,None]+v[:,None]*np.sin(t)[None,:,None])*(.365*radius)
        vertices.extend((lines[:,:,None]+ring[:,None]).reshape(-1,3).tolist())
        template=[[i,(i+1)%6,(i+1)%6+6,i+6] for i in range(6)]
        faces.extend((size+np.arange(len(lines))[:,None,None]*12+template).reshape(-1,4).tolist())
        ends=[[5,4,3,2,1,0],[6,7,8,9,10,11]]
        faces.extend((size+np.arange(len(lines))[:,None,None]*12+ends).reshape(-1,6).tolist())
    return vertices,faces


def material(title,rgb):
    mat=bpy.data.materials.new(title)
    mat.diffuse_color=(*rgb,1.)
    return mat


def object_mesh(col,name,coords,polygons,mat,edges=()):
    m=bpy.data.meshes.new(name)
    m.from_pydata(coords,edges,polygons)
    m.update()
    m.materials.append(mat)
    ob=bpy.data.objects.new(name,m)
    col.objects.link(ob)
    return ob


def style(sh):
    sh.light='STUDIO'
    sh.color_type='MATERIAL'
    sh.show_specular_highlight=False
    sh.show_object_outline=False
    sh.show_cavity=False
    sh.show_shadows=False
    sh.background_type='WORLD'
    if any(s.name=='paint.sl' for s in bpy.context.preferences.studio_lights):
        sh.studio_light='paint.sl'


def draw_scene(d,report,out,*,visible=(),xray=False,proof=True,width=900,focus=None):
    need(bpy.app.background,'仅供后台建立独立标记工程')
    need(256<=width<=2800,'宽度超限')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    scene=bpy.context.scene
    scene.name='DAPS 精修 · '+d.name
    scene.world=bpy.data.worlds.new('DAPS 诊断背景')
    scene.world.color=(.026,.030,.046)
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.film_transparent=False
    scene.display.render_aa='16'
    scene.view_settings.view_transform='Standard'
    style(scene.display.shading)

    def collection(name):
        col=bpy.data.collections.new(name)
        scene.collection.children.link(col)
        return col

    target=object_mesh(collection('00 · 灰模与定位组'),d.name+' · 定位灰模',d.world.tolist(),d.faces,
                       material('中性灰模',(.32,.36,.46)),d.edges.tolist())
    m=target.data
    need(np.array_equal(array(m.loops,'vertex_index'),d.lv) and
         np.array_equal(array(m.edges,'vertices',2),d.edges),'Diagnostic index drift')
    m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),dtype='?'))
    m.set_sharp_from_angle(angle=radians(50))
    target['daps_snapshot']=d.token
    target['daps_note']='定位副本。坐标为世界坐标，原始点、边、面号见同目录 scan.json。不要覆盖工作网格。'
    error={k for k,v in TYPES.items() if v[2]=='error' and report['counts'][k]}
    selected=set(visible) if visible else error | {'isolated','wire'}
    if not visible and not any(report['counts'][k] for k in selected):
        selected={k for k in ['crossing','sliver','branch'] if report['counts'][k]}
        if not any(report['counts'][k] for k in selected):
            selected={'near','boundary'}
    if focus:
        selected.add(focus[0])
    display=[]
    for i,(kind,(label,domain,severity,color)) in enumerate(TYPES.items(),1):
        entries=report['issues'][kind]
        if not entries:
            continue
        ids=sorted({v for item in entries for v in item['vertices']})
        verts=target.vertex_groups.new(name=f'{i:02d} {label}')
        verts.add(ids,1.,'REPLACE')
        suffix=(str(len(report['crossing_groups']))+' 区') if kind=='crossing' else str(len(entries))
        title=f'{i:02d} · {label}  {suffix}'
        col=collection(title)
        points,lines=positions(d,report,kind)
        r=d.scale*(.0017 if kind=='crossing' else .0014 if kind=='boundary' else .00255)
        v,f=pin_mesh(points,lines,r)
        if not v:
            continue
        ob=object_mesh(col,title,v,f,material(label,color))
        ob.hide_select=True
        ob.show_in_front=xray
        ob['category']=kind
        ob['severity']=severity
        ob['items']=len(entries)
        ob['selected_vertices']=len(ids)
        col.color_tag='COLOR_01' if severity=='error' else 'COLOR_04' if severity=='review' else 'COLOR_05'
        color_layer=bpy.context.view_layer.layer_collection.children[col.name]
        color_layer.hide_viewport=kind not in selected
        col.hide_render=kind not in selected
        display.append(dict(category=kind,count=len(entries),visible=kind in selected,
                            vertices=len(ids),collection=col.name))
    camera=bpy.data.cameras.new('DAPS 正交复查')
    camera.type='ORTHO'
    cam=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(cam)
    scene.camera=cam
    camera.clip_start=max(.000001,d.scale*.0001)
    camera.clip_end=d.scale*32
    cam.hide_set(True)
    low,high=d.world.min(0),d.world.max(0)
    center=Vector((low+high)*.5)
    extent=high-low
    aspect=max(.75,min(1.65,float(extent[0]/max(extent[2],1e-12))))
    h=int(round(width/aspect))
    def frame(point,vec,span,w,h):
        scene.render.resolution_x=w
        scene.render.resolution_y=h
        cam.location=point+Vector(vec).normalized()*d.scale*4
        cam.rotation_euler=(point-cam.location).to_track_quat('-Z','Y').to_euler()
        camera.ortho_scale=span

    def whole(vec):
        q=(-Vector(vec)).to_track_quat('-Z','Y')
        projected=(d.world-np.asarray(center))@np.array(q.to_matrix())[:,:2]
        x,y=abs(projected).max(axis=0)*2
        span=max(x*max(1,h/width),y*max(1,width/h),d.scale*.03)*1.075
        frame(center,vec,span,width,h)

    def shot(name):
        need(bpy.ops.render.render(write_still=False)=={'FINISHED'},'预览渲染失败')
        bpy.data.images['Render Result'].save_render(filepath=str(out/(name+'.png')),scene=scene)

    front=(0,-1,0) if min(extent[0],extent[2])>max(extent)*1.e-4 else (.32,-.65,.7)
    whole(front)
    if proof:
        shot('front')
        whole((.16,1,.04) if front==(0,-1,0) else (-.32,.65,-.7))
        shot('back')
        if focus:
            kind,num=focus
            sets=groups(report,kind)
            need(0<=num<len(sets),'指定焦点超出范围')
            anchor=report['crossing_groups'][num]['anchor'] if kind=='crossing' else num
            row=report['issues'][kind][anchor]
            points=d.world[row['vertices']]
            mid=Vector(row['at'])
            vec=mid-center
            direction=Vector((.21 if vec.x>=0 else -.21,-1 if vec.y<=0 else 1,.125)).normalized()
            span=max(float(np.ptp(points,axis=0).max())*3.1,d.scale*.10)
            frame(mid,direction,span,width,width)
            shot('context')
            # The ring is a camera-plane locator. Only markers in the separate collection use X-ray.
            q=(-direction).to_track_quat('-Z','Y')
            right=np.array(q@Vector((1.,0.,0.)))
            up=np.array(q@Vector((0.,1.,0.)))
            base=np.asarray(mid+direction*d.scale*2)
            ring=[]
            for start in np.arange(4)*pi/2:
                angles=start+np.linspace(.14,pi/2-.14,18)
                rim=base+span*.069*(np.cos(angles)[:,None]*right+np.sin(angles)[:,None]*up)
                ring.extend(np.stack((rim[:-1],rim[1:]),axis=1).tolist())
                u=right*np.cos(start)+up*np.sin(start)
                ring.append([base+span*.052*u,base+span*.087*u])
            marker=collection('90 · 近景定位环 · 仅对应 detail.png')
            v,f=pin_mesh([],ring,span*.0047)
            locator=object_mesh(marker,'近景目标 · '+kind,v,f,material('定位环',(1.,.77,.016)))
            locator.hide_select=True
            locator['world_target']=list(mid)
            shot('detail')
            # Discard the camera overlay before saving the freely rotatable project.
            bpy.data.objects.remove(locator,do_unlink=True)
            bpy.data.collections.remove(marker)
            # Isolate the true neighboring faces to expose a hidden or layered contact.
            domain=TYPES[kind][1]
            if domain=='FACE':
                fs=set(row['indices'])
            elif domain=='EDGE':
                fs={f for edge in row['indices'] for f,_,_ in d.links[edge]}
            else:
                fs={f for v in row['vertices'] for f in d.incident[v]}
            if fs:
                part=set(fs)
                for _ in range(3):
                    part.update({f for j in list(part) for e in d.face_edges[j] for f,_,_ in d.links[e]})
                selection=collection('91 · 焦点隔离 · '+kind+' '+str(num))
                faces=sorted(part)
                vertices=sorted({v for f in faces for v in d.faces[f]})
                axis,local_span=local_frame(d,row,fs,vertices,direction)
                remap={v:k for k,v in enumerate(vertices)}
                cells=[[remap[v] for v in d.faces[f]] for f in faces]
                patch=object_mesh(selection,'焦点附近三圈',d.world[vertices].tolist(),cells,material('邻域',(.25,.31,.43)))
                patch.data.materials.append(material('表面 A',(.91,.15,.08)))
                patch.data.materials.append(material('表面 B',(.02,.66,.64)))
                for j,f in enumerate(faces):
                    if f in fs:
                        patch.data.polygons[j].material_index=1+int(f!=min(fs))
                eids=sorted({e for f in part for e in d.face_edges[f]})
                v,f=pin_mesh([],d.world[d.edges[eids]].tolist(),local_span*.004)
                object_mesh(selection,'实际共边',v,f,material('线框',(.03,.023,.058)))
                _,lines=positions(d,report,kind,[anchor])
                v,f=pin_mesh([row['at']],lines,local_span*.016)
                pin=object_mesh(selection,'定位点与问题边',v,f,material('焦点',(1.,.77,.016)))
                pin.show_in_front=True
                visibility=[(o,o.hide_render) for o in scene.objects if o!=cam and o.name not in selection.objects]
                for ob,_ in visibility:
                    ob.hide_render=True
                frame(mid,axis,local_span,width,width)
                shot('isolated')
                for ob,flag in visibility:
                    ob.hide_render=flag
                selection.hide_render=True
                bpy.context.view_layer.layer_collection.children[selection.name].hide_viewport=True
            scene['daps_focus']=kind+' '+str(num)
            scene['daps_world_focus']=list(mid)
        whole(front)
    bpy.context.view_layer.objects.active=target
    target.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':
                continue
            s=area.spaces.active
            s.shading.type='SOLID'
            style(s.shading)
            s.overlay.show_overlays=True
            s.overlay.show_floor=False
            s.overlay.show_axis_x=False
            s.overlay.show_axis_y=False
            s.overlay.show_axis_z=False
            s.overlay.show_cursor=False
            s.overlay.show_outline_selected=False
            s.clip_start=max(.000001,d.scale*.0001)
            s.clip_end=d.scale*32
            v=s.region_3d
            v.view_rotation=(-Vector(front)).to_track_quat('-Z','Y')
            v.view_location=center
            v.view_distance=max(extent)*1.35
            v.view_perspective='ORTHO'
    path=out/'review.blend'
    name=target.name
    need(not path.exists(),'不覆盖旧诊断')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,check_existing=False)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=True,use_scripts=False)
    obj=bpy.data.objects[name]
    cl=bpy.context.view_layer.layer_collection.children
    need(obj['daps_snapshot']==d.token and len(obj.data.vertices)==len(d.xyz)
         and np.array_equal(array(obj.data.loops,'vertex_index'),d.lv)
         and np.array_equal(array(obj.data.edges,'vertices',2),d.edges),'点面号在复开后变化')
    for item in display:
        tree=cl[item['collection']]
        need(tree.hide_viewport!=item['visible'] and tree.collection.objects[0]['category']==item['category'],
             '标记层未恢复')
    return display
