import fs from 'node:fs';
import path from 'node:path';
import { makeCatalog, batchOf, standardIds, ensure, profileTemplate, profileMissing, validateProfile, select, compose, ratios, fullBody } from './recipes.mjs';
import { inside, getJSON, exists, saveJSON, docText, format, nonempty, stamp, safeText, matches, snapshot, hashObject, save, digest, fileInfo } from './project-io.mjs';
import { exportView, subjectBounds, inspectPNG } from './sheet-export.mjs';
import { exportDrawing, label, readWorkflow, workflow, workflowKeys } from './drawing.mjs';
import { projectRisk, riskLines } from './source-risk.mjs';
import { reviewSet, setLines } from './set-review.mjs';

const frameId = ticket => ticket.split('/')[0];
const dateFmt = /^([A-Z0-9-]+)\/v(\d{3,})$/;
export const rendered = state => state === 'pass';
export const states = {
  profile:'待读原画',blocked:'等待上游',ready:'可开工',prepared:'已备好输入',review:'待目检',
  revise:'待返修',pass:'目检通过',stale:'上游或模板已变',broken:'归档异常'
};
function recipeKey(task,prompt,doc,standardVersion) {
  return hashObject({task,prompt,viewSize:task.set?doc.viewSize:null,standardVersion});
}
function inputOf(id,data) {
  const {file,sha256,w,h,bytes}=data;
  return {id,file,sha256,w,h,bytes};
}
function latest(dir,id) {
  const base='jobs/'+id;
  if(!exists(dir,base))return null;
  const rev=fs.readdirSync(inside(dir,base)).filter(x=>/^v\d{3,}$/.test(x))
    .sort((a,b)=>Number(b.slice(1))-Number(a.slice(1)))[0];
  return rev ? id+'/'+rev : null;
}
function readJob(dir,ticket) {
  const root='jobs/'+ticket+'/';
  if(!exists(dir,root+'request.json'))return null;
  const request=getJSON(dir,root+'request.json');
  ensure(request.format===format && request.ticket===ticket,'任务编号不符 '+ticket);
  const readIf=name=>exists(dir,root+name)?getJSON(dir,root+name):null;
  return {request,result:readIf('result.json'),review:readIf('review.json')};
}
function why(row, original, dir) {
  if(original && (!row.job || !row.job.request))return 'broken';
  if(row.job?.result && !matches(dir,row.job.result))return 'broken';
  // 自己的排版原图损坏时修当前任务。拆图使用的母图归上游核验，衍生图只标过期。
  const raw=row.job?.result?.processing?.original;
  if(raw && !raw.id && !matches(dir,raw))return 'broken';
  if(row.wait.length)return original?'stale':'blocked';
  if(!original)return 'ready';
  const {request,result,review}=row.job;
  if(request.recipeKey!==row.recipeKey || hashObject(request.upstream)!==hashObject(row.upstream))return 'stale';
  if(!result)return 'prepared';
  if(result.requestHash!==hashObject(request) || result.ticket!==row.ticket)return 'broken';
  if(!review)return 'review';
  if(!['pass','revise'].includes(review.result) || review.ticket!==row.ticket ||
    review.resultHash!==hashObject(result))return 'broken';
  return review.result;
}
export function init({project,source,name,route='full',only=[],size=1536}) {
  ensure(nonempty(source),'init 需要 --source 指向唯一的全身原画。');
  const src=path.resolve(source);
  const title=safeText(name||path.parse(src).name,'名称');
  const catalog=makeCatalog();
  select(catalog,route,only);
  ensure(Number.isSafeInteger(size) && size>=256 && size<=4096,'七视角边长应在 256–4096 像素之间。');
  const dir=path.resolve(project);
  ensure(!fs.existsSync(dir)||fs.readdirSync(dir).length===0,'请使用新目录或空目录，已有项目请用 plan 或 status。');
  const image=snapshot(dir,'source/00',src);
  const doc={format,document:'project',name:title,createdAt:stamp(),source:image,route,only,viewSize:size};
  saveJSON(dir,'project.json',doc);
  saveJSON(dir,'profile.json',profileTemplate);
  return open(dir);
}
// Only the explicit confirmation command can write this receipt. A standard edit
// changes its fingerprint even if the updated PNG happens to reuse the same bytes.
const approvalFile='standard-confirmation.json';
function standardState(dir,doc,profile,byId) {
  const rows=standardIds.map(id=>byId.get(id));
  const ready=rows.every(r=>r?.status==='pass');
  const version=ready?hashObject({source:doc.source.sha256,profile,items:rows.map(r=>[
    r.ticket,r.job.result.sha256,r.job.review.resultHash
  ])}):null;
  const receipt=exists(dir,approvalFile)?getJSON(dir,approvalFile):null;
  const confirmed=ready&&receipt?.format===format&&receipt.document==='standard-confirmation'&&
    receipt.version===version&&nonempty(receipt.reviewer)&&nonempty(receipt.note);
  return {ready,version,confirmed,required:standardIds.length,
    passed:rows.filter(r=>r?.status==='pass').length};
}
export function confirmStandard(ctx,{reviewer,note}) {
  const current=open(ctx.dir);
  ensure(!current.risk.holds.some(h=>h.ids.some(id=>standardIds.includes(id))),'标准集仍有待决母图问题。');
  ensure(current.standard.ready&&current.standard.version===ctx.standard.version,
    '请先完成并逐张目检全部标准设定图，确认版本没有变化。');
  const receipt={format,document:'standard-confirmation',version:current.standard.version,
    reviewer:safeText(reviewer,'标准集确认人'),note:safeText(note,'实际确认依据'),confirmedAt:stamp()};
  saveJSON(ctx.dir,approvalFile,receipt,true);
  return receipt;
}
function applyBatch(rows,standard) {
  const first=rows.find(r=>r.status!=='pass');
  if(!first)return null;
  const number=first.batch, group=rows.filter(r=>r.batch===number);
  const approval=first.extension&&!standard.confirmed;
  const repairs=group.filter(r=>['revise','broken','stale'].includes(r.status)||
     (['prepared','review'].includes(r.status)&&r.job?.request?.repairFirst));
  // A batch is a review boundary. Finish the active ticket before starting its sibling.
  const active=(repairs.length?repairs:group).find(r=>['prepared','review'].includes(r.status));
  for(const r of rows){
    const pause=approval||r.batch!==number||(active&&r!==active)||(repairs.length&&!repairs.includes(r));
    r.released=!pause&&r.status!=='pass'&&r.status!=='profile';
    if(pause&&r.status==='ready')r.status='blocked';
  }
  return {number,ids:group.map(r=>r.task.id),repairFirst:repairs.map(r=>r.task.id),
    reason:approval?'等待标准集确认':active?'先完成并复核 '+active.task.id:
      repairs.length?'先修正并复核 '+repairs.map(r=>r.task.id).join('、'):'本批逐张目检通过后再开下批'};
}
function checkRelease(ctx,row,earlierRepair=false){
  ensure(!row.riskStops.length,'母图待复核 '+row.task.id+'　'+row.riskStops.join('、'));
  if(row.extension)ensure(ctx.standard.confirmed,'等待完整标准设定集通过并由用户确认，不能直接制作扩展。');
  const backtrack=earlierRepair&&row.status==='pass'&&(!ctx.batch||row.batch<ctx.batch.number||
    (row.batch===ctx.batch.number&&!ctx.batch.repairFirst.length&&!ctx.rows.some(r=>r.batch===row.batch&&['prepared','review'].includes(r.status))));
  ensure(row.released||backtrack,'等待当前批次放行。'+(ctx.batch?.reason??''));
}
export function open(project,{skipRisk=false}={}) {
  const dir=fs.realpathSync(path.resolve(project));
  const doc=getJSON(dir,'project.json');
  ensure(doc.format===format && doc.document==='project','项目格式不匹配。');
  safeText(doc.name,'名称');
  ensure(Number.isSafeInteger(doc.viewSize)&&doc.viewSize>=256&&doc.viewSize<=4096,'七视角尺寸无效。');
  ensure(/^source\/00\.(png|jpg|jpeg)$/.test(doc.source.file)&&matches(dir,doc.source),
    '00 原画缺失或字节有变化，请还原存档。替换角色请新建项目。');
  const catalog=makeCatalog();
  const profile=getJSON(dir,'profile.json');
  validateProfile(profile,catalog);
  if(profile.landmarks!=null)ratios(profile.landmarks,doc.source.h);
  safeText(JSON.stringify(profile),'角色档案');
  const missing=profileMissing(profile);
  const tasks=select(catalog,doc.route,doc.only);
  const rows=[], byId=new Map();
  let standard;
  for(const task of tasks) {
    const extension=!standardIds.includes(task.id);
    if(extension)standard??=standardState(dir,doc,profile,byId);
    const upstream=[],wait=[];
    for (const id of task.refs) {
      if(id==='00')upstream.push(inputOf('00',doc.source));
      else {
        const parent=byId.get(id);
        if(rendered(parent.status))upstream.push(inputOf(id,parent.job.result));
        else wait.push(id);
      }
    }
    const ticket=latest(dir,task.id);
    const job=ticket && readJob(dir,ticket);
    const first=compose(task,profile,catalog.byId);
    const row={task,extension,batch:batchOf(task.id),released:false,upstream,wait,ticket,job,first,
      recipeKey:recipeKey(task,first,doc,extension?standard.version:undefined)};
    row.status=missing.length?'profile':why(row,ticket,dir);
    if(extension&&!standard.confirmed&&!missing.length)row.status=ticket?'stale':'blocked';
    rows.push(row);
    byId.set(task.id,row);
  }
  standard??=standardState(dir,doc,profile,byId);
  const batch=applyBatch(rows,standard);
  const ctx={dir,doc,profile,missing,catalog,rows,byId,standard,batch};
  if(skipRisk)return ctx;
  ctx.risk=projectRisk(ctx);
  for(const row of rows){
    row.riskStops=ctx.risk.holds.filter(h=>h.ids.includes(row.task.id)).map(h=>h.reason);
    if(!row.riskStops.length)continue;
    row.released=false;
    if(row.status==='ready')row.status='blocked';
  }
  if(batch&&batch.ids.some(id=>byId.get(id).riskStops.length))
    batch.reason+='。本批有母图待决项，先看对应图号。';
  return ctx;
}
export function summary(ctx) {
  const {doc,rows,missing}=ctx;
  const counter=Object.fromEntries(Object.keys(states).map(k=>[k,rows.filter(r=>r.status===k).map(r=>r.task.id)]));
  const pending=rows.filter(r=>r.status==='prepared'&&r.job.request.kind==='render')
    .map(r=>({ticket:r.ticket,workflow:r.job.request.workflow??null}));
  const {recorded,stale,holds,checks}=ctx.risk;
  const risk={recorded,stale,holds,unchecked:checks.filter(c=>c.state==='unchecked').map(c=>c.key)};
  return {name:doc.name,workflow:readWorkflow(ctx.dir),pending,risk,standard:ctx.standard,batch:ctx.batch,source:doc.source.file,missing,images:1+rows.length,
    render:rows.filter(r=>r.task.kind==='render').length,extract:rows.filter(r=>r.task.kind==='extract').length,
    groups:counter,complete:missing.length===0&&rows.every(r=>rendered(r.status)&&!r.riskStops.length)};
}
// Runtime checks are an unfilled handoff. They do not enter the art prompt,
// change the recipe key of a stored drawing or imply a model has been tested.
function live2dHandoff(tasks) {
  const rows=tasks.filter(t=>/^L0[1-5]$/.test(t.id));
  if(!rows.length)return [];
  const rules=JSON.parse(fs.readFileSync(new URL('../assets/live2d-review.json',import.meta.url),'utf8'));
  return rows.map(({id,name})=>{
    const rule=rules[id];
    ensure([rule?.action,rule?.evidence,rule?.returnIf].every(nonempty),'实机复测项不完整 '+id);
    return {id,name,action:rule.action,evidence:rule.evidence,returnIf:rule.returnIf};
  });
}
export function savePlan(ctx) {
  const sum=summary(ctx);
  const sourceReview=projectRisk(ctx,true);
  const setReview=reviewSet(ctx);
  const tasks=ctx.rows.map(row=>{
    const {task:t,first,status,wait,ticket,job}=row;
    return {...t,status,wait,ticket,batch:row.batch,released:row.released,riskStops:row.riskStops,firstPrompt:row.released?first:null,transparent:['M01H','M06'].includes(t.id),
      ...(job?.request.workflow?{workflow:job.request.workflow}:{}),
      activeFile:job?.result?.file??null,review:job?.review??null};
  });
  const live2dReview=live2dHandoff(tasks);
  saveJSON(ctx.dir,'plan.json',{format,document:'plan',profileHash:hashObject(ctx.profile),...sum,sourceReview,setReview,tasks,
    ...(live2dReview.length?{live2dReview,assetReview:{skill:'daps-live2d',format:'live2d-assets/1',standardVersion:sum.standard.version,
      standardConfirmed:sum.standard.confirmed,command:'node scripts/check-assets.mjs --project <素材目录> --manifest inventory.json --cap <角色目录> --strict --json'}}:{})},true);
  const lines=['# '+ctx.doc.name+' · 设定集工作单','',
    '原画 [00]('+sum.source+')　·　首稿 '+sum.render+' 张　·　拆图 '+sum.extract+' 张　·　共 '+sum.images+' 张','',
    sum.missing.length?'请先由执行者查看 00，填写 profile.json 后重新运行 plan。下列为尚未代入人物特征的草稿。':
    '严禁整套连发。只处理当前批次，每批至多两张，出现问题先修正并复核。每批结束重新运行 plan。','',
    sum.batch?'批次 '+sum.batch.number+' · '+sum.batch.ids.join('、')+' · '+sum.batch.reason:'本路线图稿已目检。','',
    '标准集 '+sum.standard.passed+'/'+sum.standard.required+' · '+(sum.standard.confirmed?'已登记确认':'尚未确认，不能制作扩展。'),'',
    '新绘图任务使用 '+label(sum.workflow)+'。已有任务保留原入口，按实际出图工具登记。','',
    '工作流由创作者指定。默认路线不可用时保留任务，未经同意不换模型、不上传、不消费。','',
    '任务和实图分别留档在 jobs 目录。更新档案后请运行 plan 重新核对。目检仅表示本环节可以继续。','',
    '## 开工前核对','',...riskLines(sourceReview).map(s=>'- '+s),'',
    '## 设定集复核','',...setLines(setReview).map(s=>'- '+s),'','## 生产批次','',
    '| 生产批次 | 图号 | 任务 | 类型 | 输入顺序 | 状态 |','| --- | --- | --- | --- | --- | --- |'];
  for(const t of tasks)lines.push('| '+[t.batch,t.id,t.name,t.kind==='extract'?'拆图':'出图',t.refs.join(' → '),states[t.status]].join(' | ')+' |');
  for(const t of tasks){
    lines.push('','## '+t.id+'　'+t.name,'',
      ...(t.riskStops.length?['母图待复核　'+t.riskStops.join('、'),'']:[]),
      [t.canvas,states[t.status],t.wait.length?'等待 '+t.wait.join('、'):'',t.activeFile?'[最近版本]('+t.activeFile+')':''].filter(Boolean).join('　·　'),'',
      t.status==='pass'?'沿用已通过目检的图稿。':!t.released?'未开放新任务。':t.kind==='extract'?'从 '+t.refs.join('、')+' 取图。'+t.brief:'### 首稿提示词','');
    if(t.workflow)lines.push('任务 '+t.ticket+'　'+label(t.workflow),'');
    if(t.firstPrompt)lines.push(...t.firstPrompt.split('\n').map(l=>'    '+l),'');
    lines.push('### 目检','',...t.checks.map(x=>'- '+x));
  }
  if(live2dReview.length) {
    lines.push('','## Live2D 素材逐件核对','',
      '标准版本 '+(sum.standard.version||'待定')+'。确认标准后，在 daps-live2d 目录执行下列命令，按《Live2D素材清单与核对》登记部件、补绘、遮罩与姿势。旧工程只读回顾不登记为通过。','',
      '    node scripts/check-assets.mjs --project <素材目录> --manifest inventory.json --cap <角色目录> --strict --json','',
      '分别留存原生工程重开、官方编辑器往返、运行实播与人工美术意见。检查程序不会登记签收。','',
      '## Live2D 实机复测交接','',
      '静态目检只覆盖图稿。复制下表到项目记录，另填版本、驱动、最差帧、证据和未测端。刷新工作单会重写本页。','',
      '| 来源 | 模型操作 | 留证 | 退回条件 | 结果 |',
      '| --- | --- | --- | --- | --- |');
    for(const q of live2dReview)lines.push('| '+[q.id+' '+q.name,q.action,q.evidence,q.returnIf,'待测'].join(' | ')+' |');
    lines.push('','交付前核对实际挂接的素材、图层 BOM 与恢复帧，重开源工程再导出，独立解压实播。分别记录目标端与美术确认。头肩范围不覆盖全身。');
  }
  docText(ctx.dir,'出图工作单.md','<!-- character-reference plan v1 -->',lines.join('\n'));
  return sum;
}

export function prepare(ctx,options) {
  const {id,repair,issue}=options;
  const override=workflowKeys.some(k=>options[k]!==undefined)?workflow(options):null;
  ctx=open(ctx.dir);
  ensure(!ctx.missing.length,'执行者需先从 00 填好 profile.json 的 '+ctx.missing.join('、'));
  const row=ctx.byId.get(id);
  ensure(row,'项目中没有该任务 '+id);
  const {task,upstream,wait,status,ticket,job,recipeKey:key}=row;
  ensure(!wait.length,id+' 等待目检通过的输入 '+wait.join('、'));
  checkRelease(ctx,row,nonempty(issue));
  if(status==='prepared'&&!repair&&!issue){
    ensure(!override||hashObject(override)===hashObject(job.request.workflow??null),'该任务已确定入口。切换请用 --issue 另开任务，保留原单。');
    return job.request;
  }
  if(ticket && !['stale','broken'].includes(status))ensure(nonempty(issue),'保留原任务，重做请用 --issue 说明原因。');
  if(issue)safeText(issue,'返修原因');
  let rule=null;
  if(repair) {
    const entry=ctx.catalog.repairs.find(r=>r.id===repair);
    ensure(entry && nonempty(issue),'请提供已有的 --repair 编号与 --issue 问题描述。');
    ensure(job?.result && status!=='broken' && (entry.mode==='redraw'||status!=='stale'),
      '局部修订需有基于当前上游的可用结果。若上游已变，请按新输入重出。');
    ensure(task.kind==='render' || entry.id==='single-image-cleanup','拆图应重选取图框。重画请回对应母图。');
    rule={...entry,issue};
  }
  const rev=ticket?Number(ticket.split('/v')[1])+1:1;
  const next=id+'/v'+String(rev).padStart(3,'0');
  // Changing the executor of an open ticket must preserve a pending local repair.
  if(status==='prepared'&&issue&&!repair){
    ensure(job.request.kind==='render','机械拆图沿用原任务。');
    const req={...job.request,ticket:next,createdAt:stamp(),workflow:override??readWorkflow(ctx.dir),
      replaces:ticket,changeNote:safeText(issue,'换用工作流的原因')};
    saveJSON(ctx.dir,'jobs/'+next+'/request.json',req);
    return req;
  }
  const inputs=[...upstream];
  if(rule?.mode==='local')inputs.push(inputOf(ticket,job.result));
  const correction=rule??(issue && job?.result && task.kind==='render' ? {mode:'redraw',issue,brief:'仅按已确认设计修正上述问题，保留正确细节。'}:null);
  let prompt=compose(task,ctx.profile,ctx.catalog.byId,correction);
  if(task.kind==='extract' && rule)prompt='图1为结构来源，最后一张为待清理的单张图。只对最后一张做清理。保留完整尺寸和视角。\n'+issue+'\n'+rule.brief;
  ensure(prompt||!override,'机械拆图无需出图工作流。');
  const req={format,ticket:next,id,createdAt:stamp(),kind:prompt?'render':'extract',title:task.name,
    ...(prompt?{workflow:override??readWorkflow(ctx.dir)}:{}),
    canvas:task.canvas,transparent:['M01H','M06'].includes(id),viewSize:task.set?ctx.doc.viewSize:null,
    batch:row.batch,repairFirst:!!(issue||repair||['revise','stale','broken'].includes(status)),
    ...(row.extension?{standardVersion:ctx.standard.version}:{}),
    recipeKey:key,profile:ctx.profile,upstream,inputs,prompt,extraction:prompt?null:task.brief,
    repair:rule?.id??null,issue:issue??null,checks:[...task.checks,...(rule?.checks??[])]};
  saveJSON(ctx.dir,'jobs/'+next+'/request.json',req);
  return req;
}
function active(ctx, ticket, expected) {
  ensure(nonempty(ticket)&&dateFmt.test(ticket),'请填写 --ticket，例如 01/v001。');
  const row=ctx.byId.get(frameId(ticket));
  ensure(row && row.ticket===ticket,'这不是该图最新的任务单，请先查看 status。');
  ensure(row.status===expected,'任务当前为'+states[row.status]+'，此操作需要'+states[expected]+'。');
  return row;
}
export function handoff(ctx,options) {
  ctx=open(ctx.dir);
  const row=active(ctx,options.ticket,'prepared');
  checkRelease(ctx,row);
  return exportDrawing(ctx.dir,row.job.request,options);
}
export function record(ctx,{ticket,file,tool,existing=false,note,promptFile,settings,box,polygon,keepLines=false,normalize=false}) {
  ctx=open(ctx.dir);
  const row=active(ctx,ticket,'prepared');
  checkRelease(ctx,row);
  const {task,job}=row;
  const {request}=job;
  for(const input of request.inputs)ensure(matches(ctx.dir,input),'输入图已变化 '+input.id);
  const derived=request.kind==='extract';
  const splitting=derived && !file;
  const processing=splitting || normalize || box || polygon;
  ensure(!processing || task.set,'只有七视角单图可以拆图或排版。');
  ensure(!splitting || box,'请按已确认母图填写 --box 左,上,右,下，右下不含。');
  ensure(!splitting || !existing,'导入已有成图需要 --file。');
  ensure(splitting || nonempty(file),'请填写 --file 实际图片路径。');
  ensure(!existing || !promptFile,'已有素材不能补填虚构调用记录。');
  ensure(!derived || !promptFile,'机械拆图没有生图提示词。');
  const origin=existing?'existing':derived?'extracted':'generated';
  const actualPrompt=existing||derived?null:promptFile?safeText(fs.readFileSync(promptFile,'utf8'),'实际提示词'):request.prompt;
  const method=existing?'已有图导入':splitting?'内置 PNG 拆图':safeText(tool,'--tool 实际工具');
  if(note)safeText(note,'备注');
  if(settings)safeText(settings,'工具设置');
  const dest='jobs/'+ticket+'/';
  let info, transform=null;
  if(processing){
    const source=splitting?inside(ctx.dir,request.inputs[0].file):path.resolve(file);
    const raw=fileInfo(source,true);
    const options={box:box??[0,0,raw.w,raw.h],size:ctx.doc.viewSize,polygon,cleanup:!keepLines};
    if(task.view===7) {
      const front=request.inputs.find(ref=>ref.id===task.set+'-01');
      const span=subjectBounds(fs.readFileSync(inside(ctx.dir,front.file)));
      ensure(span,'正图没有可用的臂展。');
      options.span=span[2]-span[0];
    }
    const {png,bounds,sourceBounds}=exportView(fs.readFileSync(source),options);
    const original=splitting?request.inputs[0]:snapshot(ctx.dir,dest+'raw',source,true);
    transform={original,options,bounds,sourceBounds,coordinates:'左上为原点，右下不含'};
    save(ctx.dir,dest+'image.png',png);
    info={file:dest+'image.png',ext:'.png',w:ctx.doc.viewSize,h:ctx.doc.viewSize,bytes:png.length,sha256:digest(png)};
  }else{
    const inputFile=path.resolve(file);
    const entry=fileInfo(inputFile,true);
    if(task.set)ensure(entry.w===ctx.doc.viewSize && entry.h===ctx.doc.viewSize,
      '单图尺寸不符。请按需要用 --normalize 或 --box 等比排版后再登记。');
    info=snapshot(ctx.dir,dest+'image',inputFile,true);
  }
  const result={format,ticket,...info,recordedAt:stamp(),origin,tool:method,actualPrompt,
    requestHash:hashObject(request),note:note??'',settings:settings??'',processing:transform};
  saveJSON(ctx.dir,dest+'result.json',result);
  return result;
}
export function review(ctx,{ticket,result,note,reviewer='执行者',marks}) {
  ctx=open(ctx.dir);
  const row=active(ctx,ticket,'review');
  if(result==='pass')checkRelease(ctx,row);
  ensure(['pass','revise'].includes(result),'--result 仅支持 pass 或 revise。');
  const output=row.job.result;
  let raster=null;
  if(result==='pass'){
    raster=inspectPNG(fs.readFileSync(inside(ctx.dir,output.file)));
    ensure(raster.visiblePixels && (raster.bounds||raster.clearPixels),'整幅透明或纯白，不能放行。');
    if(row.job.request.transparent)ensure(raster.channels===4 && raster.clearPixels>0,
      '该拆件图要求真实透明空隙。未检出透明像素，需返修。');
    if(row.task.set){
      ensure(output.w===ctx.doc.viewSize && output.h===ctx.doc.viewSize,'单图需先排版为本组要求的正方形尺寸。');
      ensure(raster.channels===3 && raster.bounds,'七视角输入要求 RGB 白底，必要时使用 --normalize。');
      ensure(!ctx.rows.some(r=>r.task.id!==row.task.id && r.task.set===row.task.set &&
        r.status==='pass' && r.job.result.sha256===output.sha256),'这一组已有字节相同的单图，请核对视角。');
    }
  }
  let comparison=null;
  if(marks){
    ensure(fullBody(row.task.id) && ctx.profile.landmarks,'仅全身立姿且原画已有 landmarks 时可核对比例。');
    const [top,chin,ankle,ground]=marks;
    const observed={top,chin,ankle,ground};
    const sourceRatio=ratios(ctx.profile.landmarks,ctx.doc.source.h);
    const observedRatio=ratios(observed,output.h);
    comparison={source:ctx.profile.landmarks,observed,sourceRatio,observedRatio,
      headToAnkleDeltaPoints:Number((observedRatio.headToAnkle-sourceRatio.headToAnkle).toFixed(1))};
  }
  const data={format,ticket,result,comparison,raster,note:safeText(note,'--note 目检依据'),reviewer:safeText(reviewer,'复核者'),
    reviewedAt:stamp(),resultHash:hashObject(output)};
  saveJSON(ctx.dir,'jobs/'+ticket+'/review.json',data);
  return data;
}
