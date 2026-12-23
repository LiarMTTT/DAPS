// Local handoff only. The host/user runs the chosen image workflow separately.
import fs from 'node:fs';
import path from 'node:path';
import { ensure } from './recipes.mjs';
import { digest, exists, format, getJSON, hashObject, inside, matches, readJSON, safeText, save, saveJSON } from './project-io.mjs';

const config='drawing-workflow.json';
const document='drawing-workflow';
export const workflowKeys=['kind','model','entry','version','instructions'];
const preferred={kind:'default',model:'GPT Image',entry:'宿主内置生图'};
const secret=/(?:https?:\/\/|(?:api[_-]?key|access[_-]?token|password|authorization|secret|credential|cookie)["']?\s*[:=]|bearer\s+\S+|comfyui-[a-z0-9]{20,}|(?:[a-z]:[\\/]|\\\\)[^ ]+)/i;
function clean(value,label){
  const str=safeText(value,label);
  ensure(!secret.test(str)&&!/[<>\r\n]/.test(str),label+' 只写单行说明，不含地址或凭据。');
  return str;
}
export function workflow({kind,model,entry,version,instructions}){
  ensure(['default','custom','comfyui'].includes(kind),'工作流用 --kind default、custom 或 comfyui。');
  if(kind==='default'){
    ensure([model,entry,version,instructions].every(v=>v===undefined),'恢复默认时只需 --kind default。');
    return {...preferred};
  }
  return {kind,model:clean(model??'随工作流','--model 模型名称'),
    entry:clean(entry??(kind==='comfyui'?'ComfyUI':undefined),'--entry 实际入口'),
    ...(version!==undefined?{version:clean(version,'模型版本')}:{}),
    ...(instructions!==undefined?{instructions:clean(instructions,'工作流说明')}:{})};
}
export function readWorkflow(dir){
  if(!exists(dir,config))return {...preferred};
  const data=getJSON(dir,config);
  ensure(data.format===format&&data.document===document,'出图配置格式错误。');
  return workflow(data.selection);
}
export function configure(dir,opts){
  if(!workflowKeys.some(k=>opts[k]!==undefined))return readWorkflow(dir);
  const selection=workflow(opts);
  saveJSON(dir,config,{format,document,selection:selection.kind==='default'?{kind:'default'}:selection},true);
  return selection;
}
export function label(w){
  return (w.kind==='default'?'默认推荐':'指定工作流')+' · '+[w.model,w.version,w.entry,w.instructions].filter(Boolean).join(' · ');
}

// Bind explicit placeholders in the user's API graph. Never infer a node by its ID.
function bindGraph(template,req,inputs){
  const graph=readJSON(template);
  const object=v=>v && typeof v==='object'&&!Array.isArray(v);
  ensure(object(graph)&&Object.keys(graph).length&&!Array.isArray(graph.nodes),'请导出 ComfyUI API 格式的节点图。');
  function validate(value){
    if(typeof value==='string'){
      ensure(!secret.test(value)&&!/^\/(?!\/)/.test(value),'请先从模板移除凭据、服务地址和本地绝对路径。');
      if(value.trim())safeText(value,'工作流');
    }else if(value&&typeof value==='object'){
      for(const [key,child] of Object.entries(value)){
        ensure(!/^(api[_-]?key[\w-]*|(?:[\w-]+[_-])?token|password|secret|credential|authorization|cookie)$/i.test(key),'模板含凭据字段。');
        validate(child);
      }
    }
  }
  validate(graph);
  const values=new Map([['{{DAPS_PROMPT}}',req.prompt],
    ...inputs.map(({name},i)=>['{{DAPS_IMAGE_'+(i+1)+'}}',name])]);
  const used=new Set();
  for(const node of Object.values(graph)){
    ensure(object(node)&&typeof node.class_type==='string'&&object(node.inputs),'需要含 class_type 和 inputs 的 API 节点。');
    for(const [key,value] of Object.entries(node.inputs)){
      if(typeof value!=='string'||!values.has(value))continue;
      node.inputs[key]=values.get(value);
      used.add(value);
    }
  }
  for(const token of values.keys())ensure(used.has(token),'模板缺少独立输入槽 '+token);
  ensure(!/\{\{DAPS_/.test(JSON.stringify(graph)),'模板含多余或未替换的 DAPS 输入槽。');
  return graph;
}

export function exportDrawing(dir,request,{out,template}){
  ensure(request.kind==='render'&&request.workflow,'仅交接新版绘图任务，机械拆图沿用原流程。');
  ensure(out?.trim(),'--out 指定新目录。');
  const comfy=request.workflow.kind==='comfyui';
  ensure(comfy===Boolean(template),comfy?'ComfyUI 需 --template 指定 API 模板。':'只有 ComfyUI 工作流可使用 --template。');
  const dest=path.resolve(out);
  const parent=path.dirname(dest);
  ensure(fs.realpathSync.native(parent)===parent,'请使用现有实际目录，避免经链接写入。');
  ensure(!fs.lstatSync(dest,{throwIfNoEntry:false}),'交接目录已存在，请换新目录。');
  const inputs=request.inputs.map(({id,file,sha256,bytes},i)=>{
    ensure(matches(dir,{file,sha256,bytes}),'输入图变化 '+id);
    return {id,name:'daps_'+request.ticket.replace('/','_')+'_'+(i+1)+'_'+sha256.slice(0,12)+path.extname(file),sha256};
  });
  const graph=comfy?bindGraph(template,request,inputs):null;
  const data={schema:'daps.drawing.1',ticket:request.ticket,requestHash:hashObject(request),
    workflow:request.workflow,inputs,canvas:request.canvas,transparent:request.transparent,
    prompt:request.prompt,checks:request.checks,...(graph?{graphHash:hashObject(graph)}:{})};
  fs.mkdirSync(dest);
  for(const [i,row] of inputs.entries()){
    const raw=fs.readFileSync(inside(dir,request.inputs[i].file));
    ensure(digest(raw)===row.sha256,'导出期间输入变化。');
    save(dest,'input/'+row.name,raw);
  }
  save(dest,'prompt.txt',request.prompt);
  if(graph)saveJSON(dest,'workflow-api.json',graph);
  saveJSON(dest,'job.json',data);
  return data;
}
