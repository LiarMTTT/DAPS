// Site-independent evidence. A planned relation is not evidence of an image generation call.
import fs from 'node:fs';
import { ensure, standardIds } from './recipes.mjs';
import { hashObject, inside, getJSON, exists, matches, safeText } from './project-io.mjs';

export const fields={hair:'发顶',chin:'颏尖',shoulder:'肩',elbow:'肘',hip:'髋',knee:'膝',ankle:'踝',ground:'接地',eye:'眼线',nose:'鼻尖',mouth:'口线'};
export const names={front:'正面',right:'右侧',left:'左侧',back:'背面',oblique:'斜面'};
export const topics={style:'画风',identity:'身份与侧别',structure:'形体与接合',parts:'拆件与遮挡',hand:'手部',reuse:'返修与复用'};
const body=['hair','chin','shoulder','elbow','hip','knee','ankle','ground'];
const face=['hair','eye','nose','mouth','chin'];
const panels=['01','03B','03P','06'];
const schema='daps.set-review.1';
const sheetKey=ctx=>hashObject([ctx.doc.source.sha256,ctx.profile,ctx.rows.filter(r=>!r.extension)
  .map(r=>[r.task.id,r.ticket,r.job?.result?.sha256,r.status])]);
const canShow=r=>r?.job?.result&&['pass','review','revise'].includes(r.status);
const photo=r=>({ticket:r.ticket,file:r.job.result.file,sha256:r.job.result.sha256,w:r.job.result.w,h:r.job.result.h});
export function draftSet(ctx){
  const sheets={};
  for(const id of panels){
    const row=ctx.byId.get(id);
    if(!canShow(row))continue;
    const views={};
    for(const view of ['front','right','left',id==='06'?'oblique':'back']){
      views[view]={box:null,region:null,center:null,y:Object.fromEntries((id==='06'?face:body).map(k=>[k,null]))};
    }
    sheets[id]={ticket:row.ticket,views};
  }
  return {schema,revision:sheetKey(ctx),sheets,notes:Object.fromEntries(Object.keys(topics).map(k=>[k,''])),conflicts:[]};
}
const round=n=>Number(n.toFixed(2));
function align(ctx,id,sheet){
  const row=ctx.byId.get(id);
  ensure(panels.includes(id)&&canShow(row)&&row.ticket===sheet.ticket,'对齐底图不可用或版本已变 '+id);
  const image=photo(row),keys=id==='06'?face:body;
  const views=[];
  for(const [name,v] of Object.entries(sheet.views)){
    ensure(['front','right','left',id==='06'?'oblique':'back'].includes(name),'不支持的视角 '+name);
    if(v.box===null&&v.region==null&&v.center===null&&Object.values(v.y).every(n=>n===null))continue;
    ensure(Array.isArray(v.box)&&v.box.length===4&&v.box.every(Number.isInteger),'请提供原图取景框 '+name);
    const [x0,y0,x1,y1]=v.box;
    ensure(0<=x0&&x0<x1&&x1<=image.w&&0<=y0&&y0<y1&&y1<=image.h&&
      Number.isFinite(v.center)&&v.center>=x0&&v.center<x1,'取景框或中轴越界 '+name);
    if(v.region!=null)ensure(Array.isArray(v.region)&&v.region.length>=3&&v.region.every(p=>
      Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&p[0]>=x0&&p[0]<=x1&&p[1]>=y0&&p[1]<=y1),
      '视角隔离范围超出取景框 '+name);
    ensure(Object.keys(v.y).every(k=>keys.includes(k))&&keys.every(k=>v.y[k]===null||
      (Number.isFinite(v.y[k])&&v.y[k]>=y0&&v.y[k]<y1)),'定位项缺失或标记越界 '+name);
    const top=v.y.hair,end=v.y[keys.at(-1)];
    ensure(top!==null&&end!==null&&top<end,'对齐需要发顶和'+fields[keys.at(-1)]+'，不可见时跳过该视角。');
    for(const key of keys)if(v.y[key]!==null)ensure(v.y[key]>=top&&v.y[key]<=end,'标记超出比较范围 '+name);
    const ordered=keys.filter(k=>k!=='elbow'&&v.y[k]!==null);
    ensure(ordered.every((k,i)=>!i||v.y[ordered[i-1]]<v.y[k]),'标记顺序异常 '+name);
    const ratios=Object.fromEntries(keys.map(k=>[k,v.y[k]===null?null:(v.y[k]-top)*100/(end-top)]));
    views.push({name,box:v.box,region:v.region??null,center:v.center,y:v.y,top,span:end-top,ratios});
  }
  if(!views.length)return null;
  ensure(views.length>=2&&views.some(v=>v.name==='front'),'至少标出正面和一个可比视角。');
  views.sort((a,b)=>Object.keys(names).indexOf(a.name)-Object.keys(names).indexOf(b.name));
  const offsets=[];
  for(const v of views){
    v.delta={};
    for(const key of keys){
      const base=views[0].ratios[key],value=v.ratios[key];
      v.delta[key]=value===null||base===null?null:round(value-base);
      if(v.delta[key])offsets.push({view:v.name,key,points:v.delta[key]});
    }
  }
  for(const v of views)for(const k of keys)if(v.ratios[k]!==null)v.ratios[k]=round(v.ratios[k]);
  offsets.sort((a,b)=>Math.abs(b.points)-Math.abs(a.points));
  return {id,image,keys,views,offsets};
}

function history(ctx,change,ticket){
  if(!ticket)return null;
  const row=ctx.byId.get(change);
  ensure(canShow(row)&&/^[A-Z0-9-]+\/v\d{3,}$/.test(ticket)&&ticket.split('/')[0]===change&&
    Number(ticket.split('/v')[1])<Number(row.ticket.split('/v')[1]),'旧稿需为同一图号的更早任务。');
  const prefix='jobs/'+ticket+'/';
  const entry=getJSON(ctx.dir,prefix+'result.json');
  ensure(entry.ticket===ticket&&entry.file===prefix+'image.png'&&matches(ctx.dir,entry),'旧稿文件或摘要异常。');
  return {ticket,file:entry.file,sha256:entry.sha256,w:entry.w,h:entry.h};
}

// Read only the known generated indexes. Never evaluate gallery markup.
function scanIndexes(ctx){
  const old=[],unread=[];
  for(const name of ['图集配置.json','图集预览.html','图稿清单与提示词.json']){
    try{
      if(!exists(ctx.dir,name))continue;
      const raw=fs.readFileSync(inside(ctx.dir,name),'utf8').replace(/^\uFEFF/,'');
      const data=name.endsWith('.html')?JSON.parse(raw.match(/<script type="application\/json" id="catalog">([\s\S]*?)<\/script>/)?.[1]??'null'):JSON.parse(raw);
      const rows=name.endsWith('.html')?data.items:data.sheets??data.files;
      ensure(Array.isArray(rows),'无法识别图集');
      for(const item of rows){
        const row=ctx.byId.get(item.id);
        if(!row?.job?.result)continue;
        const ref=/^jobs\/([A-Z0-9-]+\/v\d{3,})\/image\.png$/.exec(item.src??item.file)?.[1]??item.ticket;
        if((ref&&ref!==row.ticket)||(item.sha256&&item.sha256!==row.job.result.sha256)){
          old.push({index:name,id:item.id,used:safeText(ref??'摘要不符','旧图号'),current:row.ticket});
        }
      }
    }catch{unread.push(name);}
  }
  return {old,unread};
}
const follow={
  '05':'核对 01 展臂手势、袖口与手的遮挡、双手模型及握持动作。仅检查实际露手的画面。',
  '10':'核对 01、06、07 的侧别与挂点，复看发层、饰件拆分、模型挂点和摆动。',
  '06':'复看发际、五官、表情与脸部拆件，再看转头时的遮挡和脸型。',
  '08':'复看衣层穿着顺序、袖口与腕部、去遮挡底布和抬臂时的牵连。',
  '09':'复看鞋楦、鞋跟与接地。平足和着装高度分开核对。'
};
export function impact(ctx,id){
  ensure(ctx.byId.has(id),'本项目没有该图号 '+id);
  const row=ctx.byId.get(id),direct=[],indirect=[],seen=new Set([id]);
  for(const task of ctx.catalog.tasks){
    if(task.id===id||!ctx.byId.has(task.id)||!task.refs.some(k=>seen.has(k)))continue;
    seen.add(task.id);
    (task.refs.includes(id)?direct:indirect).push(task.id);
  }
  const references=[],extensions=[];
  for(const target of ctx.rows){
    const req=target.job?.request;
    if(!req||target===row)continue;
    const ref=req.inputs.find(i=>i.id===id);
    if(ref){
      const now=row.job?.result;
      const state=!now||row.status!=='pass'?'待核准':ref.file!==now.file||ref.sha256!==now.sha256?'版本不同':'同版';
      references.push({ticket:target.ticket,file:ref.file,state,origin:target.job.result?.origin??'pending'});
    }
    if(standardIds.includes(id)&&target.extension&&(!ctx.standard.confirmed||req.standardVersion!==ctx.standard.version))
      extensions.push(target.ticket);
  }
  return {id,ticket:row.ticket,direct,indirect,references,extensions,advice:follow[id]??'按实际部位检查拆件、模型、动作与目标端。'};
}
export function reviewSet(ctx,{data,change,previous}={}){
  const input=data??(exists(ctx.dir,'set-review.json')?getJSON(ctx.dir,'set-review.json'):draftSet(ctx));
  ensure(input.schema===schema,'设定复核单格式错误。');
  const stale=input.revision!==sheetKey(ctx);
  const current=stale?draftSet(ctx):input;
  const groups=Object.entries(current.sheets).map(([id,s])=>align(ctx,id,s)).filter(Boolean);
  const notes=Object.fromEntries(Object.keys(topics).map(k=>[k,current.notes[k]?safeText(current.notes[k],topics[k]):'']));
  ensure(Array.isArray(current.conflicts),'请按项记录冲突。');
  const conflicts=current.conflicts.map(({topic,ids,issue,action})=>{
    ensure(Object.hasOwn(topics,topic)&&Array.isArray(ids)&&ids.length&&ids.every(id=>id==='00'||ctx.byId.has(id)),'请核对冲突类别与图号。');
    return {topic,ids,issue:safeText(issue,'冲突依据'),action:safeText(action,'复查办法')};
  });
  const indexes=scanIndexes(ctx);
  const outdated=[];
  for(const r of ctx.rows){
    for(const x of r.job?.request.inputs??[]){
      const now=ctx.byId.get(x.id);
      if(!now?.job?.result||now===r)continue;
      const src=now.job.result;
      if(x.file!==src.file||x.sha256!==src.sha256)
        outdated.push({target:r.ticket,id:x.id,used:x.file,current:now.ticket,origin:r.job.result?.origin??'pending',sameBytes:x.sha256===src.sha256});
    }
  }
  const selected=change?[change]:[...new Set([...indexes.old,...outdated].map(r=>r.id))];
  const impacts=selected.map(id=>impact(ctx,id));
  const images=Object.fromEntries(ctx.rows.filter(canShow).map(r=>[r.task.id,photo(r)]));
  return {name:ctx.doc.name,source:ctx.doc.source,standard:ctx.standard,revision:sheetKey(ctx),stale,groups,notes,conflicts,
    indexes,impacts,outdated,images,previous:history(ctx,change,previous),
    statuses:ctx.rows.map(r=>({id:r.task.id,ticket:r.ticket,state:r.status,holds:r.riskStops}))};
}
export function setLines(r){
  const lines=['标准图目检 '+r.standard.passed+'/'+r.standard.required+' · '+(r.standard.confirmed?'本版已有确认':'确认待核')+'。结构复核不替代签收。'];
  if(r.stale)lines.push('观察单对应的档案或标准图已换版，旧标记与结论已停用。');
  if(!r.groups.length)lines.push('多视图待标记。按发顶与接地对齐全身，头部单用发顶至颏尖。');
  for(const g of r.groups){
    lines.push(g.image.ticket+'　相对正面的位置偏差（百分点），未知不计差值。');
    for(const v of g.views.slice(1))lines.push(names[v.name]+'　'+g.keys.slice(1,-1).map(k=>fields[k]+' '+(v.delta[k]??'—')).join(' · '));
  }
  for(const [k,title] of Object.entries(topics))lines.push(title+'　'+(r.notes[k]||'待看图'));
  for(const c of r.conflicts)lines.push(c.ids.join('、')+'　'+c.issue+'　'+c.action);
  for(const x of r.indexes.old)lines.push(x.index+'　'+x.used+' → '+x.current+'，交付前复核。');
  for(const x of r.outdated)lines.push(x.target+'　'+x.used+' → '+x.current+(x.origin==='existing'?'（仅导入时记录）':'（任务输入）'));
  for(const f of r.indexes.unread)lines.push(f+' 无法读取，需另核。');
  for(const m of r.impacts){
    lines.push((m.ticket??m.id)+'　直接依赖 '+(m.direct.join('、')||'无')+'，间接依赖 '+(m.indirect.join('、')||'无')+'。'+m.advice);
    for(const x of m.references)lines.push(x.ticket+'　'+x.file+' · '+x.state+' · '+(x.origin==='existing'?'旧图导入，仅列计划输入':'任务记录'));
    if(m.extensions.length)lines.push('扩展需核标准版本，不能据此认定用了旧图　'+m.extensions.join('、'));
  }
  return lines;
}
