import fs from 'node:fs';
import { inspect, localFile, relativeName } from './check-live2d.mjs';
import { layerPNG } from './layer-png.mjs';
import { createHash } from 'node:crypto';
const digest = data => createHash('sha256').update(data).digest('hex');
const hashObject = value => digest(JSON.stringify(value));
const nonempty = v => typeof v === 'string' && v.trim().length > 0;

const stages=['native-reopen','editor-open','editor-edit','editor-reopen','editor-export','playback','clean-playback'];
const unique = a => Array.isArray(a) && a.every(nonempty) && new Set(a).size===a.length;
const pairs = ['left','right'];
const positive = x => Number.isInteger(x) && x>0;
const exists = s => s==='submitted';
const revisionMatch = (c,m) => c.revision===m.revision && nonempty(m.revision);
export const local = (root,file) => localFile(root,relativeName(file));

// No filesystem writes, inferred visibility or implicit approval.
export async function audit(root,m,standard=null) {
  root=fs.realpathSync.native(root);
  if(m?.format!=='live2d-assets/1'||!nonempty(m.revision)||!positive(m.canvas?.width)||!positive(m.canvas.height)
    ||!Array.isArray(m.items)||!m.items.length||!Array.isArray(m.inputs)||!Array.isArray(m.checks))
    throw Error('请核对清单格式、版本、画布、部件、输入和证据数组。');
  const problems=[], rows=new Map(), owners=new Map(), variants=new Map(), pixels=new Map();
  const problem=(code,item,detail,severity='error')=>{
    problems.push({code,item,detail,severity});
    if(rows.has(item))rows.get(item).issues.push(code);
  };
  if(standard && (!standard.confirmed || standard.version!==m.standardVersion))
    problem('standard',null,'回标准集核对当前确认版本，禁止制作扩展。');
  if(!unique(m.requiredIds)||!m.requiredIds.length)problem('no-plan',null,'缺少独立应有部件表，只能按现有实例统计。','gap');
  const files=new Map();
  function read(file,png=false) {
    const name=relativeName(file);
    let value=files.get(name);
    if(!value || png&&!value.alpha){
      const bytes=fs.readFileSync(local(root,name));
      if(!bytes.length)throw Error('空文件 '+file);
      value={sha256:digest(bytes),...(png?{alpha:layerPNG(bytes)}:{})};
      files.set(name,value);
    }
    return value;
  }
  for(const i of m.items){
    if(!nonempty(i.id)||rows.has(i.id))throw Error('重复或缺失部件编号 '+i.id);
    const row={id:i.id,name:i.name,group:i.group,side:i.side,file:i.file,sourceLayer:i.sourceLayer,
      disposition:i.disposition??'use',active:i.active??true,meshes:i.meshes,issues:[],present:false,mapped:false,
      visible:'untested',art:'untested',poses:[],version:i.sourceVersion??m.revision};
    rows.set(i.id,row);
    if(!nonempty(i.group)||!nonempty(i.name)||!nonempty(i.sourceLayer)||!nonempty(row.version)
       ||!['left','right','center','unknown'].includes(i.side)||!['use','reuse','retired'].includes(row.disposition)
       ||typeof row.active!=='boolean'||!Array.isArray(i.meshes))throw Error('部件元数据不完整 '+i.id);
    if(row.disposition==='retired'){
      if(i.meshes.length)problem('retired-bound',i.id,'未采用件仍挂接');
      continue;
    }
    if(i.side==='unknown')problem('unknown-side',i.id,'核实侧别和镜像约定','gap');
    if(i.variantGroup && row.active){
      if(variants.has(i.variantGroup))problem('conflict',i.id,'同时启用 '+variants.get(i.variantGroup));
      variants.set(i.variantGroup,i.id);
    }
    try{
      const {sha256,alpha}=read(i.file,true);
      row.alpha=alpha; row.sha256=sha256;
      const r=i.rect;
      if(!r||![r.left,r.top].every(Number.isInteger)||alpha.width!==r.width||alpha.height!==r.height)
        problem('rect',i.id,'核对原位和 PNG 尺寸');
      else if(r.left+r.width<=0||r.top+r.height<=0||r.left>=m.canvas.width||r.top>=m.canvas.height)
        problem('outside',i.id,'部件完全在画布外');
      if(!alpha.nonTransparent)problem('empty',i.id,'全透明，回源层补绘');
      if(sha256!==i.sha256)problem('stale-source',i.id,'源图已变，重新核对绑定、补绘和姿势');
      row.present=!!alpha.nonTransparent;
      if(!pixels.has(sha256))pixels.set(sha256,[]);
      pixels.get(sha256).push(i.id);
    }catch(e){problem('missing-source',i.id,i.file+' '+e.message);}
    if(!i.meshes.length)problem('unbound',i.id,'返回绑定，核对源层到网格的映射','gap');
    for(const mesh of i.meshes){
      if(!nonempty(mesh.id)||owners.has(mesh.id))throw Error('重复或缺失网格编号 '+mesh.id);
      owners.set(mesh.id,i);
      if(!unique(mesh.drivers)||!(mesh.parent===null||nonempty(mesh.parent))||!(mesh.order===null||Number.isFinite(mesh.order)))
        problem('binding',i.id,'核实父级、顺序、驱动 '+mesh.id);
      if(mesh.masks===null)problem('mask-unknown',i.id,'缺对象记录 '+mesh.id,'gap');
      else if(!unique(mesh.masks))throw Error('遮罩表错误 '+mesh.id);
    }
    row.mapped=i.meshes.length>0;
  }
  const planned=unique(m.requiredIds)?m.requiredIds:[];
  for(const id of planned)if(!rows.has(id)||rows.get(id).disposition==='retired'){
    problem('missing-item',id,'应有表中的部件缺失或已停用');
    if(!rows.has(id))rows.set(id,{id,group:m.requiredGroups?.[id]??'unassigned',disposition:'missing',
      meshes:[],present:false,mapped:false,poses:[],art:'untested',visible:'untested',issues:['missing-item']});
  }
  const edges=new Map();
  for(const i of m.items.filter(x=>x.disposition!=='retired')){
    for(const key of ['underlayIds','poses'])if(i[key]!=null&&!unique(i[key]))throw Error('核对 '+i.id+' '+key);
    for(const id of i.underlayIds??[])if(id===i.id||!rows.get(id)?.present)problem('underlay',i.id,'缺遮挡补绘 '+id);
    for(const mesh of i.meshes){
      edges.set(mesh.id,mesh.masks??[]);
      for(const mask of mesh.masks??[]){
        const target=owners.get(mask);
        if(!target)problem('mask-missing',i.id,mesh.id+' → '+mask);
        else if(pairs.includes(i.side)&&pairs.includes(target.side)&&i.side!==target.side)
          problem('mask-side',i.id,mesh.id+' → '+mask+'，修正后复测单侧动作和回程');
      }
    }
  }
  const seen=new Set(), path=new Set();
  function walk(id){
    if(path.has(id)){problem('mask-cycle',owners.get(id).id,'循环遮罩 '+id);return;}
    if(seen.has(id))return;
    seen.add(id);path.add(id);
    for(const next of edges.get(id)??[])walk(next);
    path.delete(id);
  }
  for(const id of edges.keys())walk(id);
  const inputs=[];
  if(!m.inputs.length)problem('no-inputs',null,'缺来源版本依据','gap');
  for(const input of m.inputs){
    try{
      const sha=read(input.file).sha256;
      inputs.push([input.file,sha]);
      if(sha!==input.sha256)problem('stale-input',null,input.file);
    }catch(e){problem('missing-input',null,input.file+' '+e.message);}
  }
  let runtime;
  try{runtime=await inspect(local(root,m.model));}
  catch(e){runtime={files:[],errors:[e.message]};}
  for(const msg of runtime.errors)problem('runtime',null,msg);
  const base={revision:m.revision,standard:m.standardVersion,canvas:m.canvas,model:m.model,
    runtime:runtime.files.map(f=>[f.path,f.sha256]),inputs:inputs.filter(([f])=>!f.toLowerCase().endsWith('.png'))};
  const hash=hashObject({...base,items:m.items,inputs,planned});
  const byId=new Map(m.items.map(i=>[i.id,i]));
  for(const i of m.items){
    const refs=new Set([i.id,...(i.underlayIds??[])]);
    for(const mesh of i.meshes)for(const id of mesh.masks??[])refs.add(owners.get(id)?.id);
    rows.get(i.id).hash=hashObject({...base,refs:[...refs].map(id=>[byId.get(id),rows.get(id)?.sha256])});
  }
  const stagesByKey=new Map(), evidence=[];
  for(const c of m.checks){
    if(c.code&&c.severity==='warning'){problem(c.code,c.item,c.message,'gap');continue;}
    const item=['visible','art-review'].includes(c.kind);
    const row=item?rows.get(c.itemId):null;
    if(item?(!row||!row.hash||row.disposition==='retired'):!stages.includes(c.kind))throw Error('未知证据类型或部件 '+c.kind+' '+c.itemId);
    const visible=c.kind==='visible';
    if(visible&&(!nonempty(c.pose)||owners.get(c.meshId)?.id!==c.itemId))throw Error('姿势或目标网格错误 '+c.itemId);
    const key=JSON.stringify([c.kind,row?.id,visible?c.meshId:null,visible?c.pose:null]);
    if(stagesByKey.has(key))throw Error('同一检查有多条当前结果，请将旧证据留在历史记录 '+key);
    let state='submitted';
    try{
      const sha=read(c.file).sha256;
      if(!revisionMatch(c,m)||c.hash!==(row?.hash??hash)||sha!==c.sha256)state='stale';
      else if(!['pass','fail'].includes(c.result)||!nonempty(c.reviewer)||!nonempty(c.note))state='incomplete';
      else if(c.result==='fail')state='failed';
    }catch{state='missing';}
    if(state!=='submitted')problem('evidence-'+state,row?.id??null,[c.kind,c.meshId,c.pose,c.file].filter(Boolean).join(' '));
    evidence.push({...c,state});
    stagesByKey.set(key,state);
    if(visible)row.poses.push({mesh:c.meshId,pose:c.pose,state});
    if(c.kind==='art-review')row.art=state;
  }
  const stagesResult=Object.fromEntries(stages.map(k=>[k,stagesByKey.get(JSON.stringify([k,null,null,null]))??'untested']));
  for(const [k,v] of Object.entries(stagesResult))if(v==='untested')problem('untested',null,k,'gap');
  const groups=new Map();
  for(const row of rows.values()){
    const i=byId.get(row.id)??{};
    if(row.disposition==='retired')continue;
    for(const mesh of row.meshes)for(const pose of i.poses??[]){
      if(!row.poses.some(p=>p.mesh===mesh.id&&p.pose===pose))row.poses.push({mesh:mesh.id,pose,state:'untested'});
    }
    if(!i.poses?.length)problem('no-poses',row.id,'补指定动作和回程','gap');
    if(row.poses.length)row.visible=row.poses.find(p=>!exists(p.state))?.state??'submitted';
    if(!exists(row.visible)||!exists(row.art))problem('review',row.id,'补同姿独显、合成与人工复核','gap');
    if(!groups.has(row.group))groups.set(row.group,{expected:0,present:0,mapped:0,visible:0,art:0,missing:0,untested:0,stale:0,failed:0});
    const t=groups.get(row.group);
    t.expected++;t.present+=+row.present;t.mapped+=+row.mapped;
    t.visible+=+exists(row.visible);t.art+=+exists(row.art);t.missing+=+!row.present;
    t.untested+=+([row.visible,row.art].includes('untested')||row.issues.includes('no-poses'));
    t.stale+=+row.issues.some(k=>k.includes('stale'));t.failed+=+row.issues.includes('evidence-failed');
  }
  return {format:m.format,revision:m.revision,mode:standard?'cap':'retrospective',standard,hash,
    ok:!problems.some(x=>x.severity==='error'),complete:!!standard && !problems.length,driverAccepted:false,
    scope:'只读核对。submitted 仅指提交记录与版本相符，画面、实机和签收需另验。',runtime,
    groups:Object.fromEntries(groups),stages:stagesResult,items:[...rows.values()],uniquePixels:pixels.size,
    shared:[...pixels.values()].filter(a=>a.length>1),evidence,problems};
}
