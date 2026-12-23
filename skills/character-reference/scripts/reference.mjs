#!/usr/bin/env node
import { parseArgs } from 'node:util';
import path from 'node:path';
import { ensure, makeCatalog, routes } from './recipes.mjs';
import { init, open, prepare, record, review, savePlan, summary, states, confirmStandard, handoff } from './project.mjs';
import { configure, label, workflowKeys } from './drawing.mjs';
import { assessSource, draftRisk, projectRisk, riskLines } from './source-risk.mjs';
import { readJSON } from './project-io.mjs';
import { exportRiskPage } from './source-risk-page.mjs';
import { draftSet, reviewSet, setLines } from './set-review.mjs';
import { exportSetPage } from './set-page.mjs';
import { gallery } from './delivery.mjs';
const usage = [
  'node scripts/reference.mjs <命令> --project <角色目录>',
  'init     --source <原画.png 或 .jpg> [--name 名称] [--route '+Object.keys(routes).join('|')+'] [--only 01,02] [--size 1536]',
  'plan     写入出图工作单与 plan.json。status 只读查看进度。',
  'risk     只读核对 00 和档案。[--draft | --file 观察单.json] [--out 新评估页.html]。默认读取项目内 source-risk.json。',
  'set-review  复核设定集、叠图与版本影响。[--draft | --file 复核单.json] [--change 05 [--previous 05/v007]] [--out 新复核页.html]',
  'workflow 查看新任务入口。设置用 --kind custom|comfyui [--model 模型名] [--entry 入口] [--version 版本] [--instructions 说明]，custom 需入口。恢复用 --kind default。',
  'prepare  --id 01 [--repair five-finger-hands --issue 具体问题]，可加 workflow 的选项仅指定本张。',
  'handoff  --ticket 01/v001 --out 新目录 [--template ComfyUI-API模板.json]，只导出本地工作单和有序输入。',
  'record   --ticket 01/v001 --file <成图.png> (--tool <实际工具> | --existing) [--prompt-file <实际提示词.txt>] [--settings <参数摘要>] [--normalize]',
  'record   --ticket R06-01/v001 --box x0,y0,x1,y1 [--polygon 多边形坐标JSON] [--keep-lines]',
  'review   --ticket 01/v001 --result pass|revise --note <目检依据> [--reviewer 复核者] [--marks 顶,颏,踝,地]',
  'confirm-standard  --reviewer <确认人> --note <实际确认依据> 仅在用户确认本版标准集后登记。',
  'gallery  [--partial] 生成一页图集并打包完整七视角。',
  'repairs  查看修订模板，无需项目目录。',
  '可加 --json 获取机器可读输出。命令只处理本地文件，视觉分析和实际出图由执行者在宿主中完成。'
].join('\n');

function printSummary(s) {
  if(s.risk.stale)console.log('角色档案已变，母图评估待重核。');
  if(s.risk.unchecked.length)console.log('母图有 '+s.risk.unchecked.length+' 类待看图，可用 risk 查看。');
  for(const h of s.risk.holds)console.log('母图暂缓 '+h.ids.join('、')+'　'+h.reason);
  console.log('新绘图任务　'+label(s.workflow));
  for(const t of s.pending)console.log('待出图 '+t.ticket+'　'+(t.workflow?label(t.workflow):'旧单未注明入口'));
  console.log(s.name+' · 共 '+s.images+' 张，含 1 张原画、'+s.render+' 项绘制与 '+s.extract+' 项拆图。');
  if(s.missing.length)console.log('先查看 '+s.source+'，根据画面补齐 profile.json 的 '+s.missing.join('、')+'，再运行 plan。');
  if(s.batch)console.log('当前批次 '+s.batch.number+'　'+s.batch.ids.join('、')+'　'+s.batch.reason);
  if(s.standard.ready&&!s.standard.confirmed)console.log('等待用户确认完整标准设定集，扩展尚未放行。');
  for(const [key,list] of Object.entries(s.groups))if(list.length)console.log(states[key]+'（'+list.length+'）　'+list.join('、'));
}
const flags={
  init:['source','name','route','only','size'],
  plan:[],status:[],repairs:[],'confirm-standard':['reviewer','note'],
  risk:['draft','file','out'],'set-review':['draft','file','change','previous','out'],workflow:workflowKeys,prepare:['id','repair','issue',...workflowKeys],
  handoff:['ticket','template','out'],
  record:['ticket','file','tool','existing','note','prompt-file','settings','box','polygon','keep-lines','normalize'],
  review:['ticket','result','note','reviewer','marks'],
  gallery:['partial']
};
const booleans=['help','json','existing','keep-lines','normalize','partial','draft'];
const keys=[...new Set(['project',...booleans,...Object.values(flags).flat()])];
function run() {
  const {values:v,positionals}=parseArgs({
    allowPositionals:true,options:Object.fromEntries(keys.map(k=>[k,{type:booleans.includes(k)?'boolean':'string'}]))
  });
  if(v.help||!positionals.length){console.log(usage);return}
  const [cmd]=positionals;
  ensure(positionals.length===1 && Object.hasOwn(flags,cmd),'请按 --help 使用命令。');
  for(const k of Object.keys(v))ensure(['json','project',...flags[cmd]].includes(k),cmd+' 不支持 --'+k);
  if(cmd==='repairs'){
    const rules=makeCatalog().repairs;
    console.log(v.json?JSON.stringify(rules,null,2):rules.map(r=>r.id+'　'+r.name+'（'+(r.mode==='local'?'局部':'重出')+'）　'+r.when).join('\n'));
    return;
  }
  ensure(v.project?.trim(),'请提供 --project 项目目录。');
  ensure(!v.only || !v.route,'--only 已自动选择上游，请勿同时指定 --route。');
  const root=path.resolve(v.project);
  if(cmd==='risk'){
    const ctx=open(root,{skipRisk:true});
    ensure(!v.draft||(!v.file&&!v.out),'空白观察单请单独使用 --draft。');
    if(v.draft){console.log(JSON.stringify(draftRisk(ctx),null,2));return;}
    const report=v.file?assessSource(ctx,readJSON(v.file),true):projectRisk(ctx,true);
    if(v.out)exportRiskPage(ctx,report,v.out);
    console.log(v.json?JSON.stringify(report,null,2):riskLines(report).join('\n'));
    return;
  }
  const ctx=cmd==='init'?init({...v,size:v.size==null?undefined:Number(v.size),
    only:v.only?.split(',').map(x=>x.trim())}):open(root);
  if(cmd==='set-review'){
    if(v.draft){
      ensure(!v.file&&!v.change&&!v.previous&&!v.out,'生成空白复核单请单独使用 --draft。');
      console.log(JSON.stringify(draftSet(ctx),null,2));return;
    }
    const report=reviewSet(ctx,{data:v.file?readJSON(v.file):undefined,change:v.change,previous:v.previous});
    if(v.out)exportSetPage(ctx,report,v.out);
    console.log(v.json?JSON.stringify(report,null,2):setLines(report).join('\n'));
    return;
  }
  let data;
  switch(cmd){
    case 'init': case 'plan': data=savePlan(ctx);break;
    case 'status': data=summary(ctx);break;
    case 'workflow': data=configure(ctx.dir,v);break;
    case 'handoff': data=handoff(ctx,v);break;
    case 'prepare': data=prepare(ctx,v);break;
    case 'record': {
      if(v.box)ensure(/^\d+,\d+,\d+,\d+$/.test(v.box),'--box 需要四个以英文逗号分隔的整数。');
      const opts={...v,box:v.box?.split(',').map(Number),polygon:v.polygon?JSON.parse(v.polygon):undefined,
        promptFile:v['prompt-file'],keepLines:v['keep-lines']};
      data=record(ctx,opts);break;
    }
    case 'review':
      if(v.marks)ensure(/^\d+,\d+,\d+,\d+$/.test(v.marks),'--marks 需要发顶、下巴、踝心、地线四个整数纵坐标。');
      data=review(ctx,{...v,marks:v.marks?.split(',').map(Number)});break;
    case 'confirm-standard':data=confirmStandard(ctx,v);break;
    case 'gallery':data=gallery(ctx,v);break;
  }
  if(v.json)console.log(JSON.stringify(data,null,2));
  else if(['init','plan','status'].includes(cmd))printSummary(data);
  else if(cmd==='workflow')console.log('新绘图任务　'+label(data));
  else if(cmd==='handoff')console.log(data.ticket+'　已导出到 '+v.out+'，未调用模型。');
  else if(cmd==='confirm-standard')console.log('已登记本版标准集确认 '+data.version);
  else if(cmd==='prepare'){
    if(data.workflow)console.log(label(data.workflow));
    console.log('任务 '+data.ticket+'　'+data.title+'　'+data.canvas+'　'+(data.transparent?'透明背景':'白底'));
    console.log(data.inputs.map((s,i)=>(i+1)+'. '+s.id+'　'+s.file).join('\n'));
    console.log('\n'+(data.prompt??data.extraction)+'\n');
    console.log('目检\n'+data.checks.map(s=>'- '+s).join('\n'));
  } else if(cmd==='record')console.log(data.ticket+' 已登记 '+data.file+'，待目检。');
  else if(cmd==='review')console.log(data.ticket+'　'+states[data.result]);
  else console.log(data.gallery+'　'+data.images+' 张，'+data.archives.length+' 组 ZIP。');
}
try{run()}catch(err){console.error(err.message);process.exitCode=1}
