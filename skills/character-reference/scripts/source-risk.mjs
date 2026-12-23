import fs from 'node:fs';
import { ensure, observationFields, profileTemplate } from './recipes.mjs';
import { getJSON, exists, hashObject, inside, safeText } from './project-io.mjs';
import { samplePNG } from './sheet-export.mjs';

const rules={
  visibility:['清晰度与遮挡',/模糊|不清|遮|裁切|未显|看不到|背面缺|低清|分辨率低/,'放大检查关键细节、遮挡和背面。涉及身份或连接结构的补全先请创作者选择。'],
  pose:['透视与姿势',/透视|俯|仰|动态|弯腰|坐姿|侧倾|屈膝|短缩/,'透视明显时先建立中性姿态参考。单张图不能确定绝对骨长。'],
  outline:['体型与外轮廓',/头饰|发饰|帽|厚衣|厚底|高跟|鞋跟|裙|宽袖|披风/,'分看着装、平足、去遮挡和顶视。头饰、发量、鞋跟和裙摆要从人体测量中分开。'],
  light:['光照与颜色',/月光|环境|光源|逆光|高光|滤镜|反光|偏色|烛光/,'记录同材质暗、中、亮的取色点。在中性光下复核，保留原画的光照说明。'],
  side:['左右与挂点',/单侧|左|右|不对称|非对称|镜像/,'以角色自身左右为准。核对正背、两侧的数量、方向、连接点和遮挡。'],
  views:['视角与结构',/冲突|侧面|正侧|不一致|侧脸|背面|后脑/,'正面核宽高，侧面核深度，斜面看转折。其他视角缺失时保留未知，冲突时注明哪个视角管哪一处。']
};
export const modes={restore:'忠实还原',correct:'结构修正',adapt:'动画或引擎适配'};
export const marks={accessory:'头饰上缘',hair:'发顶',crown:'头顶',chin:'颏尖',ankle:'踝心',ground:'接地面'};
export const labels={unchecked:'待看图',clear:'已查',watch:'需复核',ask:'待作者选择'};
const schema='daps.source-risk.1';
export function draftRisk({doc,profile}){
  return {schema,source:doc.source.sha256,profile:hashObject(profile),intent:null,
    marks:Object.fromEntries(Object.keys(marks).map(k=>[k,null])),samples:[],
    checks:Object.fromEntries(Object.keys(rules).map(k=>[k,{
      state:'unchecked',visible:'',inferred:'',decision:'',basis:'',question:'',affects:[]
    }]))};
}
const validLine=(s,k)=>s===''?'':safeText(s,k);
function exact(obj,keys,where){
  ensure(obj&&typeof obj==='object'&&!Array.isArray(obj)&&Object.keys(obj).length===keys.length&&
    keys.every(k=>Object.hasOwn(obj,k)),where+' 字段缺漏或拼写错误，请对照 risk --draft。');
}
function checkedRow(ctx,key,row,empty){
  exact(row,Object.keys(empty),key);
  const {state,affects}=row;
  ensure(typeof state==='string'&&Object.hasOwn(labels,state)&&Array.isArray(affects)&&affects.every(id=>typeof id==='string'&&ctx.catalog.byId.has(id)),
    key+' 状态或受影响图号无效。');
  const item={state,affects:[...new Set(affects)]};
  for(const field of ['visible','inferred','decision','basis','question'])item[field]=validLine(row[field],key+'.'+field);
  ensure(state==='unchecked'||item.visible,key+' 需记录看图依据或具体不可见范围。');
  ensure(Boolean(item.decision)===Boolean(item.basis),key+' 作者决定与真实依据必须成对填写。');
  if(state==='ask')ensure(item.question&&item.affects.length,key+' 请列出要问的问题与受影响图号。');
  else ensure(!item.question&&!item.affects.length,key+' 有待决问题或受影响图号时请使用 ask。');
  return item;
}
function inspectMarks(data,h){
  exact(data,Object.keys(marks),'定位');
  let last=-1;
  for(const key of ['hair','crown','chin','ankle','ground','accessory']){
    const y=data[key];
    if(y===null)continue;
    ensure(Number.isInteger(y)&&y>=0&&y<h,marks[key]+' 纵坐标越界。');
    if(key!=='accessory'){
      ensure(y>last||(key==='crown'&&y===last),'发顶、头顶、颏尖、踝心、接地面的顺序异常。');
      last=y;
    }
  }
  return data;
}
function readSamples(ctx,points){
  ensure(Array.isArray(points)&&points.length<=96,'取色点需为数组，一次最多 96 点。');
  if(!points.length)return [];
  const {w,h,file}=ctx.doc.source;
  const samples=points.map(({part,tone,x,y})=>{
    ensure(['暗','中','亮'].includes(tone)&&Number.isInteger(x)&&x>=0&&x<w&&Number.isInteger(y)&&y>=0&&y<h,'取色点越界或缺少暗、中、亮标记。');
    return {part:safeText(part,'取色部位'),tone,x,y};
  });
  let colors=[],reason='当前格式须手动取色';
  if(file.endsWith('.png')){
    try{colors=samplePNG(fs.readFileSync(inside(ctx.dir,file)),samples);reason='含透明度，需换点';}
    catch(error){reason='未取色，'+error.message;}
  }
  return samples.map((s,i)=>({...s,hex:colors[i]??null,reason:colors[i]?null:reason}));
}

// Hints come from prose, never from pixel classification or a creator receipt.
export function assessSource(ctx,input,withSamples=false){
  const empty=draftRisk(ctx);
  const data=input??empty;
  exact(data,Object.keys(empty),'母图评估');
  ensure(data.schema===schema&&data.source===empty.source,'评估单与当前 00 原画不符。');
  ensure(data.intent===null||(typeof data.intent==='string'&&Object.hasOwn(modes,data.intent)),'用途只接受 restore、correct、adapt 或 null。');
  ensure(typeof data.profile==='string'&&/^[a-f0-9]{64}$/.test(data.profile),'观察单缺少有效档案摘要。');
  exact(data.checks,Object.keys(rules),'六类检查');
  const stale=data.profile!==empty.profile;
  const {profile,doc}=ctx;
  const evidence=Object.entries(profile.observations).map(([k,v])=>[observationFields[k],v])
    .concat(profile.inferred.map(v=>['推定',v]));
  const checks=Object.entries(rules).map(([key,[title,pattern,action]])=>{
    const item=checkedRow(ctx,key,data.checks[key],empty.checks[key]);
    const hints=[...new Set(evidence.filter(([,s])=>pattern.test(s)).map(([k])=>k))];
    if(key==='visibility'&&Math.min(doc.source.w,doc.source.h)<512)hints.push('短边不足 512 px，放大复看');
    return {key,title,action,hints,...item,...(stale?{state:'unchecked',decision:'',basis:'',visible:'',inferred:''}:{})};
  });
  const holds=checks.filter(c=>c.question).map(c=>({ids:c.affects,reason:(stale?'旧问题待重核 · ':'')+c.question}));
  const pose=checks.find(c=>c.key==='pose');
  if(profile.landmarks&&(pose.state==='watch'||pose.state==='ask'||(stale&&['watch','ask'].includes(data.checks.pose.state))))
    holds.push({ids:['01'],reason:'透视或姿势影响量取。先重核中性姿态，或将不可靠的 landmarks 设为 null。'});
  const choices=Object.entries(profile.choices).filter(([k,v])=>v.trim()&&v!==profileTemplate.choices[k]).map(([,v])=>v);
  const points=inspectMarks(data.marks,doc.source.h);
  if(profile.landmarks&&!stale&&['hair','chin','ankle','ground'].some(k=>
    points[k]!==null&&points[k]!==profile.landmarks[k==='hair'?'top':k]))
    holds.push({ids:['01'],reason:'观察单与原档案的定位坐标不一致，请核对发顶、颏尖、踝心和接地面。'});
  return {name:doc.name,source:doc.source,profileHash:empty.profile,stale,recorded:!!input,
    intent:stale?null:data.intent,checks,holds,choices,observations:profile.observations,inferred:profile.inferred,
    marks:stale?empty.marks:points,samples:withSamples&&!stale?readSamples(ctx,data.samples):[],
    height:null,scale:'只记录画面位置。实际身高未知，不用发顶、头饰或鞋底推算。'};
}
export function projectRisk(ctx,withSamples=false){
  const file='source-risk.json';
  return assessSource(ctx,exists(ctx.dir,file)?getJSON(ctx.dir,file):null,withSamples);
}
export function riskLines(r){
  const facts=r.checks.map(c=>c.title+' · '+labels[c.state]+(c.hints.length?'　档案线索 '+c.hints.join('、'):'')+
    '\n  '+[c.visible,c.inferred&&'推定　'+c.inferred,c.decision&&'作者决定　'+c.decision+'（'+c.basis+'）',c.action].filter(Boolean).join('　'));
  return ['00 母图评估　'+r.source.w+' × '+r.source.h+'　'+(modes[r.intent]??'用途未指定'),
    r.stale?'档案已变，旧评估需复核。':r.recorded?'来自看图记录与档案线索。':'尚无看图记录。档案提示只用于定位，不能代替目检。',
    ...r.holds.map(h=>'暂缓 '+h.ids.join('、')+'　'+h.reason),...facts,
    '定位（纵坐标 px）　'+Object.entries(marks).map(([k,v])=>v+' '+(r.marks[k]??'未知')).join(' · '),r.scale,
    ...r.samples.map(s=>s.part+' '+s.tone+' ('+s.x+', '+s.y+') '+(s.hex??s.reason))];
}
