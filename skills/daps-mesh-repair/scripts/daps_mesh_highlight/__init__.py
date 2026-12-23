"""DAPS native mesh inspector. Nothing runs on import and no background transport is started."""
bl_info = {
    "name":"DAPS · 网格纠错与高亮",
    "description":"在原网格上按类别检查问题，逐处定位，只在副本尝试修复",
    "author":"DAPS",
    "version":(0,1,0),
    "blender":(5,3,0),
    "location":"3D View > Sidebar > DAPS",
    "category":"Mesh",
}

import bpy
import bmesh
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import BoolProperty,EnumProperty,FloatProperty,IntProperty,PointerProperty
from mathutils import Vector

from .analyze import Data, TYPES, scan, need
from .corrections import make_copy, proposals
from .display import groups,positions

_state={}
_handle=None
_items=[(k,r[0],k) for k,r in TYPES.items()]
_fix={'degenerate':'diagonal','winding':'flip','fan':'split_fan',
      'duplicate':'drop_duplicate','wire':'drop_wire','isolated':'drop_point'}


def redraw(ctx):
    if ctx and ctx.screen:
        for area in ctx.screen.areas:
            if area.type=='VIEW_3D':
                area.tag_redraw()


@persistent
def forget(*unused):
    _state.clear()


@persistent
def changed(scene,graph):
    if not _state:
        return
    try:
        ob=_state['ob']
        if ob.mode!='OBJECT' or ob.data!=_state['data'] or ob.matrix_world!=_state['matrix']:
            forget()
            return
        for item in graph.updates:
            if item.id.original==ob.data or item.id.original==ob and item.is_updated_geometry:
                forget()
                return
    except (ReferenceError,KeyError):
        forget()


def current(ctx):
    try:
        ob=ctx.active_object
        return bool(_state and ob and ob==_state['ob'] and ob.mode=='OBJECT'
                    and ob.data==_state['data'] and ob.matrix_world==_state['matrix'])
    except ReferenceError:
        return False


def check(ctx):
    need(current(ctx),'请在当前对象上重新扫描')
    if Data(ctx.active_object).token!=_state['report']['token']:
        forget()
        raise ValueError('网格已改变，请重新扫描')


def reset_category(settings,ctx):
    settings.position=0
    settings.visible=True
    redraw(ctx)


def forget_options(settings,ctx):
    forget()
    redraw(ctx)


def get_number(settings):
    return settings.position+1


def set_number(settings,value):
    count=len(_state.get('groups',{}).get(settings.kind,()))
    settings.position=max(0,min(value,count)-1)
    settings.visible=True


class DAPSReviewOptions(bpy.types.PropertyGroup):
    crossing: BoolProperty(name='检查交穿',default=True,update=forget_options)
    near: FloatProperty(name='近邻距离 / 包围盒对角线',default=.000001,precision=6,
                        min=0,max=.01,update=forget_options)
    sliver: FloatProperty(name='针状面长高比',default=100.,min=2.,max=1000000.,update=forget_options)
    kind: EnumProperty(items=_items,name='问题类别',update=reset_category)
    position: IntProperty(name='当前序号',default=0,min=0,options={'SKIP_SAVE'})
    number: IntProperty(name='第几处',min=1,get=get_number,set=set_number,options={'SKIP_SAVE'})
    visible: BoolProperty(name='显示高亮',default=True)
    xray: BoolProperty(name='穿透显示',default=False)
    one: BoolProperty(name='仅当前处',default=False)
    size: FloatProperty(name='点大小',default=8.,min=2.,max=36.)


def indices(settings,all_items=False):
    sets=_state['groups'][settings.kind]
    need(sets,'本类没有命中')
    return (list(range(len(_state['report']['issues'][settings.kind]))) if all_items
            else sets[settings.position%len(sets)])


def batch(shader,key,kind,index):
    from gpu_extras.batch import batch_for_shader
    cache=_state['draw']
    if key not in cache:
        if len(cache)>12:
            cache.clear()
        pts,lines=positions(_state['d'],_state['report'],kind,index)
        cache[key]=(batch_for_shader(shader,'POINTS',{'pos':pts}) if pts else None,
                    batch_for_shader(shader,'LINES',{'pos':np.asarray(lines,dtype='f').reshape(-1,3)}) if lines else None)
    return cache[key]


def draw():
    import gpu
    ctx=bpy.context
    if not current(ctx) or not ctx.active_object.visible_get():
        return
    s=ctx.window_manager.daps_mesh_review
    if not s.visible or not _state['groups'][s.kind]:
        return
    shader=gpu.shader.from_builtin('UNIFORM_COLOR')
    depth=gpu.state.depth_test_get()
    line_width=gpu.state.line_width_get()
    try:
        gpu.state.depth_test_set('NONE' if s.xray else 'LESS_EQUAL')
        def show(key,subset,rgb,size):
            dots,lines=batch(shader,key,s.kind,subset)
            shader.bind()
            shader.uniform_float('color',(*rgb,1.))
            if lines:
                gpu.state.line_width_set(2.)
                lines.draw(shader)
            if dots:
                gpu.state.point_size_set(size)
                dots.draw(shader)
        if not s.one:
            show((s.kind,'all'),None,TYPES[s.kind][3],s.size)
        here=indices(s)
        show((s.kind,s.position),here,(1.,.82,.014),s.size+4.)
        points=[_state['report']['issues'][s.kind][k]['at'] for k in here]
        slot=(s.kind,s.position,'dots')
        if slot not in _state['draw']:
            from gpu_extras.batch import batch_for_shader
            _state['draw'][slot]=batch_for_shader(shader,'POINTS',{'pos':points})
        gpu.state.point_size_set(s.size+3.)
        shader.uniform_float('color',(1.,.82,.014,1.))
        _state['draw'][slot].draw(shader)
    finally:
        gpu.state.depth_test_set(depth)
        gpu.state.line_width_set(line_width)
        gpu.state.point_size_set(1.)


class DAPS_OT_scan(bpy.types.Operator):
    bl_idname='daps_mesh.scan'
    bl_label='扫描当前网格'
    bl_description='仅检查基础网格，不应用修改器或更改原件'

    @classmethod
    def poll(cls,ctx):
        return bool(ctx.active_object and ctx.active_object.type=='MESH' and ctx.mode=='OBJECT')

    def execute(self,ctx):
        forget()
        s=ctx.window_manager.daps_mesh_review
        ob=ctx.active_object
        try:
            d=Data(ob)
            r=scan(d,intersections=s.crossing,near=s.near,sliver=s.sliver)
            plan=proposals(ob,d,r)
            sets={k:groups(r,k) for k in TYPES}
            _state.update(ob=ob,data=ob.data,matrix=ob.matrix_world.copy(),d=d,report=r,
                          plan=plan,groups=sets,draw={})
            s.kind=next((k for k in TYPES if sets[k]),'degenerate')
            s.visible=True
            s.position=0
            redraw(ctx)
            return {'FINISHED'}
        except (RuntimeError,ValueError,TypeError,MemoryError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}


class DAPS_OT_clear(bpy.types.Operator):
    bl_idname='daps_mesh.clear'
    bl_label='清除标记'
    def execute(self,ctx):
        forget()
        redraw(ctx)
        return {'FINISHED'}


class DAPS_OT_category(bpy.types.Operator):
    bl_idname='daps_mesh.category'
    bl_label='显示此类'
    kind: EnumProperty(items=_items)
    def execute(self,ctx):
        ctx.window_manager.daps_mesh_review.kind=self.kind
        return {'FINISHED'}


class DAPS_OT_focus(bpy.types.Operator):
    bl_idname='daps_mesh.focus'
    bl_label='定位当前处'
    step: IntProperty(default=0,min=-1,max=1)

    def execute(self,ctx):
        try:
            check(ctx)
            s=ctx.window_manager.daps_mesh_review
            count=len(_state['groups'][s.kind])
            need(count and ctx.area and ctx.area.type=='VIEW_3D','请从三维视图选择有效的问题类别')
            s.position=(s.position+self.step)%count
            rows=_state['report']['issues'][s.kind]
            ids={v for j in indices(s) for v in rows[j]['vertices']}
            d=_state['d']
            p=d.world[sorted(ids)]
            view=ctx.space_data.region_3d
            if view.view_perspective=='CAMERA':
                view.view_perspective='ORTHO'
            view.view_location=Vector((p.min(0)+p.max(0))/2)
            view.view_distance=max(np.linalg.norm(np.ptp(p,axis=0))*1.45,d.scale*.035)
            s.visible=True
            redraw(ctx)
            return {'FINISHED'}
        except (RuntimeError,ValueError) as exc:
            self.report({'WARNING'},str(exc))
            return {'CANCELLED'}


class DAPS_OT_select(bpy.types.Operator):
    bl_idname='daps_mesh.select'
    bl_label='选中问题元素'
    bl_description='在原网格上切入编辑模式并选中问题。不会移动点或改动拓扑'
    bl_options={'REGISTER','UNDO'}
    all_items: BoolProperty(default=False)

    def execute(self,ctx):
        try:
            check(ctx)
            s=ctx.window_manager.daps_mesh_review
            obj=ctx.active_object
            selected=[o for o in ctx.selected_objects if o.type=='MESH']
            need(selected==[obj] and obj.data.users==1 and not obj.library and not obj.data.library,
                 '请只选中一个独立的本地网格')
            kind=s.kind
            rows=_state['report']['issues'][kind]
            which=sorted({i for j in indices(s,self.all_items) for i in rows[j]['indices']})
            domain=TYPES[kind][1]
            data={'VERT':obj.data.vertices,'EDGE':obj.data.edges,'FACE':obj.data.polygons}[domain]
            need(not any(data[i].hide for i in which),'包含隐藏元素，请先检查遮挡和隐藏状态')
            need(bpy.ops.object.mode_set.poll(),'当前上下文无法进入编辑模式')
            forget()
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='DESELECT')
            bpy.ops.mesh.select_mode(type=domain)
            bm=bmesh.from_edit_mesh(obj.data)
            elements={'VERT':bm.verts,'EDGE':bm.edges,'FACE':bm.faces}[domain]
            elements.ensure_lookup_table()
            for j in which:
                elements[j].select_set(True)
            bm.select_flush_mode()
            bmesh.update_edit_mesh(obj.data,loop_triangles=False,destructive=False)
            return {'FINISHED'}
        except (RuntimeError,ValueError,IndexError) as exc:
            self.report({'WARNING'},str(exc))
            return {'CANCELLED'}


def scoped_plan(settings):
    key=_fix.get(settings.kind)
    if not key:
        return []
    item=_state['report']['issues'][settings.kind][indices(settings)[0]]
    rows=[]
    for op in _state['plan']['actions']:
        if op['kind']!=key:
            continue
        if key=='flip':
            apply=op['faces'][0] in item['faces']
        elif key=='diagonal' or key=='drop_duplicate':
            apply=op['faces'][0] in item['indices'] or key=='diagonal' and item['indices'][0] in op['faces']
        elif key=='drop_wire':
            apply=op['edge']==item['indices'][0]
        else:
            apply=op['vertices']==item['vertices']
        if apply:
            rows.append(op)
    return rows


class DAPS_OT_candidate(bpy.types.Operator):
    bl_idname='daps_mesh.candidate'
    bl_label='仅试修当前处 · 另建副本'
    bl_options={'REGISTER','UNDO'}
    def execute(self,ctx):
        try:
            check(ctx)
            s=ctx.window_manager.daps_mesh_review
            actions=scoped_plan(s)
            need(actions,'该处没有可验证的拓扑修复候选')
            src=ctx.active_object
            copy,change,_=make_copy(src,_state['plan'] | dict(actions=actions))
            copy.location.x+=max(src.dimensions.x*1.15,_state['d'].scale*.25)
            copy['daps_parent_token']=_state['report']['token']
            ctx.scene.collection.objects.link(copy)
            copy.select_set(False)
            forget()
            self.report({'INFO'},'已在右侧建立候选，原网格未替换。选中候选重新扫描。')
            return {'FINISHED'}
        except (ValueError,RuntimeError,KeyError) as exc:
            self.report({'WARNING'},str(exc))
            return {'CANCELLED'}


class DAPS_PT_mesh(bpy.types.Panel):
    bl_idname='DAPS_PT_mesh_review'
    bl_label='网格纠错与高亮'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='DAPS'
    def draw(self,ctx):
        ui=self.layout
        s=ctx.window_manager.daps_mesh_review
        if ctx.mode!='OBJECT':
            ui.label(text='回到对象模式后重新扫描')
            return
        ui.prop(s,'crossing')
        ui.prop(s,'near')
        ui.prop(s,'sliver')
        ui.operator('daps_mesh.scan',icon='VIEWZOOM')
        if not current(ctx):
            ui.label(text='检查单个基础网格')
            return
        r=_state['report']
        if r['modifiers'] or r['shape_keys']:
            ui.label(text='仅检查基础网格，未评估变形',icon='INFO')
        if r['coverage']['crossing'] not in ('disabled','complete') or r['coverage']['near'].startswith('partial'):
            ui.label(text='部分检查超限，请缩小范围',icon='ERROR')
        box=ui.box()
        for key,(label,domain,rank,color) in TYPES.items():
            count=r['counts'][key]
            if not count:
                continue
            suffix=str(count) if key!='crossing' else f"{len(r['crossing_groups'])} 区"
            icon='ERROR' if rank=='error' else 'INFO'
            box.operator('daps_mesh.category',text=label+'    '+suffix,icon=icon,depress=s.kind==key).kind=key
        sets=_state['groups'][s.kind]
        if not sets:
            ui.label(text='此次检查范围内未命中')
        else:
            row=ui.row(align=True)
            row.prop(s,'visible')
            row.prop(s,'xray')
            ui.prop(s,'one')
            ui.prop(s,'size',slider=True)
            row=ui.row(align=True)
            row.prop(s,'number',text='第')
            row.label(text=f' / {len(sets)} 处')
            ui.label(text='黄色为当前处，点边面编号从 0 起')
            rows=r['issues'][s.kind]
            ids=sorted({v for i in indices(s) for v in rows[i]['indices']})
            label={'VERT':'点','EDGE':'边','FACE':'面'}[TYPES[s.kind][1]]
            ui.label(text=label+' '+', '.join(map(str,ids[:5]))+(' …' if len(ids)>5 else ''))
            row=ui.row(align=True)
            row.operator('daps_mesh.focus',text='上一处').step=-1
            row.operator('daps_mesh.focus',text='聚焦').step=0
            row.operator('daps_mesh.focus',text='下一处').step=1
            row=ui.row(align=True)
            row.operator('daps_mesh.select',text='选当前处').all_items=False
            row.operator('daps_mesh.select',text='选同类').all_items=True
            if scoped_plan(s):
                ui.operator('daps_mesh.candidate')
            elif _state['plan']['blocked']:
                ui.label(text='已保护拓扑，仅定位与选取',icon='LOCKED')
            else:
                ui.label(text='这类情况需检查后手工处理')
        ui.operator('daps_mesh.clear',icon='X')


_classes=(DAPSReviewOptions,DAPS_OT_scan,DAPS_OT_clear,DAPS_OT_category,DAPS_OT_focus,
          DAPS_OT_select,DAPS_OT_candidate,DAPS_PT_mesh)
_handlers=((bpy.app.handlers.load_pre,forget),(bpy.app.handlers.undo_pre,forget),
           (bpy.app.handlers.redo_pre,forget),(bpy.app.handlers.depsgraph_update_post,changed))


def register():
    global _handle
    for c in _classes:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.daps_mesh_review=PointerProperty(type=DAPSReviewOptions)
    for handlers,fn in _handlers:
        if fn not in handlers:
            handlers.append(fn)
    if not bpy.app.background:
        _handle=bpy.types.SpaceView3D.draw_handler_add(draw,(),'WINDOW','POST_VIEW')


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle,'WINDOW')
        _handle=None
    for handlers,fn in _handlers:
        if fn in handlers:
            handlers.remove(fn)
    forget()
    del bpy.types.WindowManager.daps_mesh_review
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
