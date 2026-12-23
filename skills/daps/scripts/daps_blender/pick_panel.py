"""DAPS precision picking, one Blender process only. No installation, sockets or file saves."""
import json
from pathlib import Path
import sys

import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty, FloatProperty, IntProperty
import numpy as np

sys.dont_write_bytecode = True
if __package__:
    from . import seams, pick_blender as native
    from .dispatch import require
else:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from daps_blender import seams, pick_blender as native
    from daps_blender.dispatch import require

picker = native.Picker()
_ui = {}
_handle = None
_markers = None
_reason = {
    'outside_scope':'点或共边超出范围', 'locked':'进入锁区', 'miss':'未命中',
    'overlap':'多层重叠，请换角复选', 'occluded':'中途有遮挡', 'sample_hidden':'换角后点被遮挡',
    'need_more_edges':'请依次选至少两条相连边', 'same_view':'换一个斜视角，至少 5°',
    'no_edge':'靠近边的中段再试', 'order':'按同一方向逐边点选', 'repeat':'选到了重复边',
    'gap_or_loop':'断开或形成闭环', 'branch':'出现分叉', 'disconnected_fan':'接点处不属于同一面扇',
    'ambiguous_edge':'多条边距离接近', 'backface_or_grazing':'背面或掠视，请换角',
    'bad_edge':'非普通共边', 'clipped':'视图未覆盖全段', 'foreshortened':'边投影过短',
}


def _reset(reason):
    picker.invalidate(reason)
    _ui.clear()
    _ui['message'] = reason


@persistent
def forget(*_):
    _reset('现场已变，请重读范围')


def _refresh(ctx):
    if ctx.screen:
        for area in ctx.screen.areas:
            if area.type=='VIEW_3D':
                area.tag_redraw()


def _vectors(ctx, scope, edges=()):
    ob = ctx.active_object
    data = ob.data
    def pos(v):
        return tuple(ob.matrix_world @ data.vertices[v].co)
    grid = {data.loops[j].edge_index for f in scope for j in data.polygons[f].loop_indices}
    def segment(e):
        return [pos(v) for v in data.edges[e].vertices]
    _ui.update(ob=ob,mesh=data,grid=[p for e in grid for p in segment(e)],
               path=[p for e in edges for p in segment(e)],start=[],end=[],matrix=ob.matrix_world.copy(),
               doc=bpy.data.filepath,layer=ctx.view_layer.name)
    _ui['locked'] = [pos(v) for f in picker.locked for pair in data.polygons[f].edge_keys for v in pair]


def _view(ctx):
    area = ctx.area
    require(area and area.type=='VIEW_3D' and not ctx.space_data.region_quadviews, '使用单一三维视口')
    region = next(r for r in area.regions if r.type=='WINDOW')
    rv = ctx.space_data.region_3d
    require(not rv.use_clip_planes and not ctx.space_data.local_view, '退出局部视图和裁剪框后再选')
    return region, native.camera(rv.perspective_matrix,[region.width,region.height],picker.anchor['token'])


def _describe(ctx, report):
    _vectors(ctx,picker.scope,report['chain']['edges'] if report['chain'] else [])
    if report['chain']:
        ob=ctx.active_object
        for key,i in [('start',0),('end',-1)]:
            v=report['chain']['vertices'][i]
            _ui[key]=[tuple(ob.matrix_world @ ob.data.vertices[v].co)]
    _ui['points'] = [s['layers'][0]['world'] for s in report['samples'] if s['layers']]
    if report['issues']:
        issue = report['issues'][0]
        where = ('点 '+str(issue['sample']) if 'sample' in issue else
                 '边 '+str(issue['edge']) if 'edge' in issue else '')
        _ui['message'] = where+' '+_reason.get(issue['reason'],issue['reason'])
    elif report['state']=='needs_second_view':
        _ui['message'] = '已有候选，转到斜面复核'
    else:
        _ui['message'] = '两视图已核对，请看片决定'
    _refresh(ctx)


def _selected(ctx, domain):
    ob = ctx.active_object
    require(ob and ob.type=='MESH' and ob.mode=='OBJECT', '请从编辑模式返回物体模式')
    return np.flatnonzero(native.uv.column(getattr(ob.data,domain),'select',dtype=bool)).tolist()


def load_draft(ctx, path):
    """Fresh re-cast only. Portable requests cannot restore live authority."""
    req = json.loads(Path(path).read_text('utf-8-sig'))
    require(req['schema']=='daps.pick.request.1' and bpy.data.filepath and
            native.file_hash(bpy.data.filepath)==req['source_sha256'] and
            ctx.active_object and ctx.active_object.name==req['object'] and not bpy.data.is_dirty,
            '工作副本或对象已变，请重新指定范围')
    _reset('读取副本')
    picker.define(ctx,req['scope'],req['locked'],expected_token=req['token'])
    key = picker.begin(ctx,req['views'][0])
    # Only prepare the first view; the artist must verify the angle in the current viewport.
    result = picker.evaluate(ctx,key,req['stroke'],req['radius'])
    _describe(ctx,result)
    _ui['template'] = {k:v for k,v in req.items() if k!='stroke'}
    return result


def import_stroke(ctx, text):
    """An explicit paste may replace taps only, never the mesh, view or protection."""
    template = _ui.get('template')
    require(template and picker.scope and len(text)<=65536,'请先加载同版工作副本和取点请求')
    try:
        draft = json.loads(text)
    except (ValueError, RecursionError):
        raise ValueError('请复制完整的选区草稿 JSON') from None
    require(type(draft) is dict and 'stroke' in draft and
            {k:v for k,v in draft.items() if k!='stroke'}==template,
            '草稿与本副本、机位或保护范围不符')
    picker._current(ctx)
    require(bpy.data.filepath and native.file_hash(bpy.data.filepath)==template['source_sha256'],
            '副本已变化，请重读范围')
    key=picker.begin(ctx,template['views'][0])
    result=picker.evaluate(ctx,key,draft['stroke'],template['radius'])
    _describe(ctx,result)
    return result


class DAPS_OT_pick_action(bpy.types.Operator):
    bl_idname = 'daps.precise_action'
    bl_label = '精确选区'
    bl_options = {'REGISTER'}
    action: EnumProperty(items=[(k,label,'') for k,label in [
        ('SCOPE','以所选面定范围'),('LOCK','以所选面定锁区'),('MANUAL','读取手选边'),
        ('VERIFY','当前斜面复核'),('SELECT','仅选中候选边'),('RESTORE','撤回选择'),
        ('PASTE','从剪贴板读取网页草稿'),('PAUSE','暂停并接管'),('CLEAR','清空范围')]])

    def execute(self,ctx):
        a = self.action
        try:
            if a=='CLEAR':
                _reset('已清空，请重新定范围')
            elif a=='PAUSE':
                picker.pause('人工接管')
                _ui.update(path=[],points=[],message='已暂停，旧候选不可执行')
            elif a in ('SCOPE','LOCK'):
                faces = _selected(ctx,'polygons')
                if a=='SCOPE':
                    picker.define(ctx,faces,[])
                else:
                    picker._current(ctx)
                    picker.define(ctx,picker.scope,faces)
                _ui.clear()
                _vectors(ctx,picker.scope)
                _ui['message'] = '范围已更新，旧候选已作废'
            elif a=='PASTE':
                import_stroke(ctx,ctx.window_manager.clipboard)
            elif a=='MANUAL':
                chosen = _selected(ctx,'edges')
                region,view = _view(ctx)
                key = picker.begin(ctx,view)
                ob,m,bound = picker._current(ctx)
                require(2<=len(chosen)<=256,'只选连续的 2–256 条边')
                ordered = seams.inspect(m,chosen,token=m.token,scope=picker.scope,
                                        locked=picker.locked,start=ctx.window_manager.daps_pick_start)
                chain = ordered['chain']
                require(chain and chain['kind']=='open','选区越界、闭合或分叉')
                lens = native.projection(m,view,None)
                stroke = [(lens.xy[m.edges[e]].mean(0)/lens.size).tolist() for e in chain['edges']]
                result = picker.evaluate(ctx,key,stroke,ctx.window_manager.daps_pick_radius)
                if result['chain'] and result['chain']['edges']!=chain['edges']:
                    picker.pause('手选边被遮挡')
                    raise ValueError('屏幕首层与手选边不一致，请换角')
                _describe(ctx,result)
            elif a=='VERIFY':
                old = picker.session.report
                require(old is not None,'请先逐边点选或读取手选边')
                _,view = _view(ctx)
                result = picker.evaluate(ctx,picker.session.key,old['stroke'],old['radius'],view)
                _describe(ctx,result)
            elif a=='SELECT':
                _,view = _view(ctx)
                picker.select(ctx,picker.session.key,view)
                _ui['message'] = '仅改选择。可撤回，或 Tab 接管'
            elif a=='RESTORE':
                picker.restore(ctx)
                _ui.update(message='已恢复原选择',path=[],points=[])
            _refresh(ctx)
            return {'FINISHED'}
        except (ValueError, RuntimeError, AttributeError, ReferenceError, KeyError, OSError,
                TypeError, OverflowError, RecursionError) as exc:
            picker.pause('check failed')
            _ui.update(message=str(exc),path=[],points=[])
            self.report({'WARNING'},str(exc))
            _refresh(ctx)
            return {'CANCELLED'}


class DAPS_OT_pick_taps(bpy.types.Operator):
    bl_idname = 'daps.precise_taps'
    bl_label = '逐边标注'
    bl_description = '按方向左键逐条点边的中段，回车查看候选，Esc 交还控制。每条边点一次'

    def invoke(self,ctx,event):
        try:
            self.region,view = _view(ctx)
            self.key = picker.begin(ctx,view)
            self.points = []
            self.lens = native.projection(picker._current(ctx)[1],view,None)
            self.radius = ctx.window_manager.daps_pick_radius
            _ui.update(path=[],points=[],message='逐边点中段 · Enter 完成 · Esc 暂停')
            ctx.window_manager.modal_handler_add(self)
            _refresh(ctx)
            return {'RUNNING_MODAL'}
        except (ValueError, RuntimeError, AttributeError, TypeError, KeyError, OSError) as exc:
            self.report({'WARNING'},str(exc))
            return {'CANCELLED'}

    def modal(self,ctx,event):
        try:
            if self.key != picker.session.key:
                return {'CANCELLED'}
            if event.type in {'ESC','RIGHTMOUSE','WINDOW_DEACTIVATE'}:
                self.cancel(ctx)
                return {'CANCELLED'}
            if event.value!='PRESS':
                return {'RUNNING_MODAL'}
            region,view = _view(ctx)
            require(view==picker.front and region==self.region,'视口已变，请重选')
            if event.type=='LEFTMOUSE':
                x,y = event.mouse_x-region.x,region.height-(event.mouse_y-region.y)
                if 0<=x<region.width and 0<=y<region.height:
                    require(len(self.points)<256,'本次点数已满')
                    self.points.append([x/region.width,y/region.height])
                    hits = self.lens.cast([x,y])
                    if hits:
                        _ui['points'].append(hits[0]['world'])
                    _ui['message']=f'{len(self.points)} 点 · Enter 完成 · Esc 暂停'
                    _refresh(ctx)
            if event.type in {'RET','NUMPAD_ENTER'}:
                require(self.points,'未标注')
                result = picker.evaluate(ctx,self.key,self.points,self.radius)
                _describe(ctx,result)
                return {'FINISHED'}
            return {'RUNNING_MODAL'}
        except (ValueError, RuntimeError, ReferenceError, AttributeError, KeyError, OSError) as exc:
            self.cancel(ctx)
            self.report({'WARNING'},str(exc))
            return {'CANCELLED'}

    def cancel(self,ctx):
        if self.key==picker.session.key:
            picker.pause('cancelled')
            _ui.update(message='已暂停，旧候选不可执行',path=[],points=[])
        _refresh(ctx)


class DAPS_PT_precision(bpy.types.Panel):
    bl_label = '精确选区 · 0.2.0'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'DAPS'

    def draw(self,ctx):
        ui = self.layout
        def cmd(parent,k,text,enabled=True):
            row = parent.row()
            row.enabled = enabled
            row.operator('daps.precise_action',text=text).action = k
        ui.label(text='编辑模式选面，Tab 返回后登记')
        cmd(ui,'SCOPE','读所选面为范围（重置锁区）')
        cmd(ui,'LOCK','读所选面为锁区',bool(picker.scope))
        ui.label(text=f'范围 {len(picker.scope)} 面   锁区 {len(picker.locked)} 面')
        ui.prop(ctx.window_manager,'daps_pick_radius')
        line = ui.row()
        line.enabled = bool(picker.scope)
        line.operator('daps.precise_taps',text='逐边点选 · 回车完成')
        if _ui.get('template'):
            cmd(ui,'PASTE','从剪贴板读取网页草稿',bool(picker.scope))
        ui.prop(ctx.window_manager,'daps_pick_start')
        cmd(ui,'MANUAL','按起点读取手选边',bool(picker.scope))
        info = ui.box()
        info.label(text=_ui.get('message','请先登记选面范围'))
        report = picker.session.report
        if report:
            if report['chain']:
                chain=report['chain']
                info.label(text=f"起 {chain['vertices'][0]}  →  终 {chain['vertices'][-1]}  ·  {len(chain['edges'])} 边")
                info.label(text='绿点起步 · 黄线方向 · 粉点结束')
            info.label(text='采样点 · 由近到远的面号')
            for i,sample in enumerate(report['samples'][:8]):
                info.label(text=f"{i+1}  ·  "+' / '.join(str(h['faces'][0]) for h in sample['layers'][:4]))
        cmd(ui,'VERIFY','换角后复核当前视图',bool(report))
        cmd(ui,'SELECT','仅选中候选边',bool(report and report['state']=='needs_visual_review'))
        cmd(ui,'RESTORE','撤回选择',picker.undo is not None)
        cmd(ui,'PAUSE','暂停并接管')
        cmd(ui,'CLEAR','清空范围')
        ui.label(text='辅助线可穿透 · 判断遮挡请复核')


def draw():
    import gpu
    from gpu_extras.batch import batch_for_shader
    ob = bpy.context.active_object
    try:
        if (not picker.scope or not ob or ob!=_ui.get('ob') or ob.mode!='OBJECT'
            or ob.data!=_ui['mesh'] or ob.matrix_world!=_ui['matrix'] or _ui['doc']!=bpy.data.filepath
            or _ui['layer']!=bpy.context.view_layer.name or not ob.visible_get()):
            return
    except (ReferenceError,KeyError):
        return
    shader = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    old = gpu.state.depth_test_get(),gpu.state.blend_get()
    try:
        gpu.state.depth_test_set('NONE')
        gpu.state.blend_set('ALPHA')
        for k,c,width in [('grid',(.10,.96,.79,.72),1.3),('locked',(1,.23,.1,.85),2),
                           ('path',(1,.79,.02,1),5)]:
            pts = _ui.get(k)
            if not pts:
                continue
            shader.bind()
            shader.uniform_float('viewportSize',gpu.state.viewport_get()[2:])
            shader.uniform_float('lineWidth',width)
            shader.uniform_float('color',c)
            batch_for_shader(shader,'LINES',{'pos':pts}).draw(shader)
    finally:
        gpu.state.depth_test_set(old[0])
        gpu.state.blend_set(old[1])


def mark_points():
    import gpu, blf, math
    from mathutils import Vector
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from gpu_extras.batch import batch_for_shader
    ctx=bpy.context
    ob=ctx.active_object
    if (not ctx.region_data or not picker.scope or not ob or ob!=_ui.get('ob') or ob.mode!='OBJECT'
            or ob.data!=_ui['mesh'] or ob.matrix_world!=_ui['matrix'] or _ui['doc']!=bpy.data.filepath
            or _ui['layer']!=ctx.view_layer.name or not ob.visible_get()):
        return
    shader=gpu.shader.from_builtin('UNIFORM_COLOR')
    def circle(pos,radius,color):
        pts=[(pos.x+radius*math.cos(i*math.pi/14),pos.y+radius*math.sin(i*math.pi/14))
             for i in range(29)]
        shader.bind()
        shader.uniform_float('color',color)
        batch_for_shader(shader,'TRI_FAN',{'pos':[(pos.x,pos.y)]+pts}).draw(shader)
    occupied=[]
    def dot(point,radius,color,text=''):
        pos=location_3d_to_region_2d(ctx.region,ctx.region_data,Vector(point))
        if pos is None:
            return
        if text and any((other-pos).length<radius+size+4 for other,size in occupied):
            target=pos.copy()
            for a in (0,3.14159,1.57079,-1.57079):
                target=pos+Vector((26*math.cos(a),26*math.sin(a)))
                if all((q-target).length>=radius+size+4 for q,size in occupied):
                    break
            shader.bind()
            shader.uniform_float('color',(.025,.025,.04,1))
            batch_for_shader(shader,'LINES',{'pos':[tuple(pos),tuple(target)]}).draw(shader)
            pos=target
        occupied.append((pos,radius))
        circle(pos,radius+1.6,(.02,.025,.04,1))
        circle(pos,radius,color)
        if text:
            blf.size(0,12)
            w,h=blf.dimensions(0,text)
            blf.color(0,.02,.025,.04,1)
            blf.position(0,pos.x-w/2,pos.y-h/2,0)
            blf.draw(0,text)
    if _ui.get('path'):
        dot(_ui['start'][0],6,(.15,1,.43,1))
        dot(_ui['end'][0],6,(1,.17,.52,1))
    report=picker.session.report
    points=enumerate(_ui.get('points',[]),1)
    if report:
        points=((i,s['layers'][0]['world']) for i,s in enumerate(report['samples'],1) if s['layers'])
    for i,point in points:
        error=report and report['samples'][i-1].get('reason')
        dot(point,9 if i<10 else 12,(1,.23,.1,1) if error else (1,.94,.63,1),str(i))


@persistent
def changed(scene, depsgraph):
    if not picker.scope:
        return
    try:
        ob=_ui.get('ob')
        if (not ob or ob!=bpy.context.active_object or ob.data!=_ui['mesh'] or
                ob.matrix_world!=_ui['matrix'] or ob.mode!='OBJECT'):
            if ob and ob==bpy.context.active_object and ob.data==_ui['mesh'] and ob.mode=='EDIT':
                if picker.session.key or picker.undo:
                    picker.pause('manual edit')
                    _ui.update(path=[],points=[],message='已接管，回物体模式重核范围')
            else:
                forget()
    except (ReferenceError,KeyError):
        forget()


classes=(DAPS_OT_pick_action,DAPS_OT_pick_taps,DAPS_PT_precision)
barriers=('load_pre','save_pre','undo_pre','redo_pre')


def register():
    global _handle, _markers
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.daps_pick_radius=FloatProperty(name='点选半径（像素）',min=.25,max=64,default=5,options={'SKIP_SAVE'})
    bpy.types.WindowManager.daps_pick_start=IntProperty(name='手选起点顶点号',min=-1,default=-1,options={'SKIP_SAVE'})
    for name in barriers:
        getattr(bpy.app.handlers,name).append(forget)
    bpy.app.handlers.depsgraph_update_post.append(changed)
    if not bpy.app.background:
        _handle=bpy.types.SpaceView3D.draw_handler_add(draw,(),'WINDOW','POST_VIEW')
        _markers=bpy.types.SpaceView3D.draw_handler_add(mark_points,(),'WINDOW','POST_PIXEL')


def unregister():
    global _handle, _markers
    if _handle:
        bpy.types.SpaceView3D.draw_handler_remove(_handle,'WINDOW')
        _handle=None
    if _markers:
        bpy.types.SpaceView3D.draw_handler_remove(_markers,'WINDOW')
        _markers=None
    for name,cb in [(k,forget) for k in barriers]+[('depsgraph_update_post',changed)]:
        handlers = getattr(bpy.app.handlers,name)
        if cb in handlers:
            handlers.remove(cb)
    for name in ('daps_pick_radius','daps_pick_start'):
        delattr(bpy.types.WindowManager,name)
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    forget()


def focus_panel():
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.show_region_ui=True
            for region in area.regions:
                if region.type=='UI':
                    region.active_panel_category='DAPS'
            area.tag_redraw()
    return None


if __name__=='__main__':
    register()
    if '--' in sys.argv and sys.argv[sys.argv.index('--')+1:][:1]==['--daps-request']:
        load_draft(bpy.context,sys.argv[sys.argv.index('--')+2])
        if not bpy.app.background:
            bpy.app.timers.register(focus_panel,first_interval=.7)
