#!/usr/bin/env node
// Read the descriptor and its referenced files only. No SDK, directory scan, playback or network.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {parseArgs} from 'node:util';

const usage = 'node check-live2d.mjs --model <file.model3.json> [--baseline <旧版.model3.json> --texture-only] [--reopened <重开版.model3.json>] [--json] [--report 新报告.json]';
const scope = '仅核对模型描述、引用文件与 SHA-256。未验证实际播放、画面效果或人工签收。';
const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);

export function relativeName(raw) {
  if (typeof raw !== 'string' || !raw.trim()) throw Error('缺少非空文件路径');
  const pieces = raw.replaceAll('\\','/').split('/');
  // Permit ./ and forward or backward separators, but no traversal, drives, URLs or NTFS streams.
  if (pieces.at(-1) === '.' || pieces.some(s => !s || s === '..' ||
      /[\x00-\x1f:?"<>|*]/.test(s) || s !== '.' && /[. ]$/.test(s) ||
      /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(s))) {
    throw Error('路径不合法或超出模型目录 '+JSON.stringify(raw));
  }
  return pieces.filter(s => s !== '.').join('/');
}

export function localFile(dir, name) {
  let file = dir;
  for (const piece of name.split('/')) {
    file = path.join(file, piece);
    const info = fs.lstatSync(file);
    if (info.isSymbolicLink()) throw Error('不接受符号链接或目录联接');
  }
  const resolved = fs.realpathSync.native(file);
  const rel = path.relative(dir, resolved);
  if (!rel || path.isAbsolute(rel) || rel === '..' || rel.startsWith('..'+path.sep))
    throw Error('文件位于模型目录之外');
  if (!fs.statSync(resolved).isFile()) throw Error('引用目标不是普通文件');
  return resolved;
}

function references(doc, add, errors) {
  if (doc?.Version !== 3) errors.push('模型描述缺少 Version 3 或版本不受支持');
  const refs = doc?.FileReferences;
  if (!object(refs)) { errors.push('缺少 FileReferences 对象'); return; }
  add('Moc',refs.Moc);
  if (!Array.isArray(refs.Textures) || !refs.Textures.length) errors.push('缺少非空 Textures 数组');
  else refs.Textures.forEach((file,i)=>add('Textures['+i+']',file));
  function entries(key, list) {
    if (!Array.isArray(list)) { errors.push(key+' 应为数组'); return; }
    list.forEach((entry,i)=>{
      const source = key+'['+i+']';
      if (key === 'Sounds' && typeof entry === 'string') { add(source,entry); return; }
      add(source+'.File',entry?.File);
      if (object(entry) && Object.hasOwn(entry,'Sound')) add(source+'.Sound',entry.Sound);
    });
  }
  for (const [key,value] of Object.entries(refs)) {
    if (['Moc','Textures'].includes(key)) continue;
    if (['Physics','Pose','DisplayInfo','UserData','MotionSync','Sound'].includes(key)) add(key,value);
    else if (key === 'Expressions' || key === 'Sounds') entries(key,value);
    else if (key === 'Motions') {
      if (!object(value)) errors.push('Motions 应为按动作组组织的对象');
      else for (const [group,clips] of Object.entries(value)) entries('Motions.'+group,clips);
    } else errors.push('尚未支持的 FileReferences 字段 '+key);
  }
}

export async function inspect(input) {
  const out = {entry:path.basename(input),files:[],missing:[],errors:[]};
  const refs = new Map();
  function add(source, raw) {
    try {
      const name = relativeName(raw);
      if (!refs.has(name)) refs.set(name,[]);
      refs.get(name).push(source);
    } catch(e) { out.errors.push(source+' '+e.message); }
  }
  // The descriptor is part of the comparison, including its original BOM and whitespace.
  if (/^[\\/]{2}|^[a-z]+:\/\//i.test(input) || !/\.model3\.json$/i.test(input)) {
    out.errors.push('请指定本地 .model3.json 文件');
    return out;
  }
  add('model3',out.entry);
  let dir;
  try { dir=fs.realpathSync.native(path.dirname(path.resolve(input))); }
  catch(e) { out.errors.push('无法读取模型目录 '+e.code); return out; }
  // Map iteration also visits the newly registered paths; shared references are hashed once.
  for (const [name, sources] of refs) {
    try {
      const file=localFile(dir,name);
      const hash=createHash('sha256');
      let bytes=0, descriptor;
      if (sources.includes('model3')) {
        descriptor=fs.readFileSync(file);
        bytes=descriptor.length;
        hash.update(descriptor);
      } else {
        for await (const chunk of fs.createReadStream(file)) { hash.update(chunk); bytes+=chunk.length; }
      }
      out.files.push({path:name,sources,bytes,sha256:hash.digest('hex')});
      if (!bytes) { out.errors.push(name+' 为空文件'); continue; }
      if (descriptor) {
        const text = new TextDecoder('utf-8',{fatal:true}).decode(descriptor);
        references(JSON.parse(text),add,out.errors);
      }
    } catch(e) {
      if (e.code === 'ENOENT' || e.code === 'ENOTDIR') out.missing.push(name);
      out.errors.push(name+' ['+sources.join(', ')+'] '+(e.code || e.message));
    }
  }
  out.files.sort((a,b)=>a.path.localeCompare(b.path,'en'));
  return out;
}

function compare(old, current, mode) {
  const index = data => new Map(data.files.map(f=>[f.path,f]));
  const a=index(old), b=index(current);
  const added=[...b.keys()].filter(k=>!a.has(k));
  const removed=[...a.keys()].filter(k=>!b.has(k));
  const changed=[...b.keys()].filter(k=>a.has(k) && b.get(k).sha256!==a.get(k).sha256);
  const valid=!old.errors.length && !current.errors.length;
  const identical=valid && !added.length && !removed.length && !changed.length;
  const errors=[];
  if (!valid) errors.push('文件核对不完整，无法确认一致性');
  if (mode==='identical' && valid && !identical) errors.push('重开导出与当前运行文件不一致');
  if (mode==='texture-only') {
    const texture = f => f.sources.every(s=>/^Textures\[\d+\]$/.test(s));
    if (added.length || removed.length) errors.push('仅换纹理时不能增删引用文件');
    if (!changed.some(k=>texture(a.get(k)) && texture(b.get(k)))) errors.push('未发现实际改变的纹理');
    if (changed.some(k=>!texture(a.get(k)) || !texture(b.get(k)))) errors.push('纹理以外的文件发生变化');
  }
  return {mode,ok:!errors.length,identical,added,removed,changed,errors};
}

function print(result) {
  for (const [key,label] of [['model','当前'],['baseline','旧版'],['reopened','重开版']]) {
    const data=result[key]; if (!data) continue;
    console.log(label+'　'+data.entry+'　'+data.files.length+' 个文件');
    for (const f of data.files) console.log(f.sha256+'  '+f.path+'　'+f.bytes+' 字节');
    for (const file of data.missing) console.log('缺失　'+file);
    for (const e of data.errors) console.log('错误　'+e);
    const diff=result.comparisons[key]; if (!diff) continue;
    console.log(key==='baseline'?'旧版 → 当前':'当前 → 重开版');
    for (const [field,tag] of [['added','新增'],['removed','移除'],['changed','改变']])
      console.log(tag+'　'+(diff[field].join('、') || '无'));
    for (const e of diff.errors) console.log('错误　'+e);
  }
  console.log(result.ok?'文件核对通过':'文件核对失败');
  console.log(scope);
}

export async function main() {
  try {
    const {values:v}=parseArgs({options:{
      model:{type:'string'},report:{type:'string'},baseline:{type:'string'},reopened:{type:'string'},
      'texture-only':{type:'boolean'},json:{type:'boolean'},help:{type:'boolean'}
    }});
    if (v.help) { console.log(usage); process.exit(0); }
    if (!v.model || v.report==='' || v['texture-only'] && !v.baseline || v.baseline==='' || v.reopened==='') throw Error(usage);
    const result={schema:'daps.live2d.runtime.1',signoff:null,scope,comparisons:{}};
    await Promise.all(['model','baseline','reopened'].filter(k=>v[k]).map(async k=>{result[k]=await inspect(v[k]);}));
    if (v.baseline) result.comparisons.baseline=compare(result.baseline,result.model,v['texture-only']?'texture-only':'report');
    if (v.reopened) result.comparisons.reopened=compare(result.model,result.reopened,'identical');
    result.ok=!result.model.errors.length && Object.values(result.comparisons).every(c=>c.ok);
    if (v.report) fs.writeFileSync(v.report,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
    if (v.json) console.log(JSON.stringify(result,null,2));
    else print(result);
    if (!result.ok) process.exitCode=1;
  } catch(e) {
    if (process.argv.includes('--json')) console.log(JSON.stringify({ok:false,scope,errors:[e.message]}));
    else console.error(e.message);
    process.exitCode=1;
  }
}

if (process.argv[1] && path.relative(fileURLToPath(import.meta.url),path.resolve(process.argv[1]))==='') await main();
