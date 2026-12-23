#!/usr/bin/env node
// Build a Cubism motion3.json and an independent numeric sampling sheet.
import fs from 'node:fs';
import path from 'node:path';

function fail(message) { throw new Error(message); }
function finite(value, label) {
  if (typeof value !== 'number' || !Number.isFinite(value)) fail(`${label}: 必须是有限数`);
  return value;
}
function object(value, label) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) fail(`${label}: 必须是对象`);
  return value;
}
function keysOnly(value, allowed, label) {
  for (const key of Object.keys(value)) if (!allowed.includes(key)) fail(`${label}: 未知字段 ${key}`);
}
function args(argv) {
  if (argv.length === 1 && argv[0] === '--help') return {help:true};
  const out = {};
  for (let i = 0; i < argv.length; i += 2) {
    const key = argv[i];
    if (!['--spec','--out','--samples'].includes(key) || !argv[i+1] || out[key])
      fail('用法: node motion.mjs --spec input.json --out output.motion3.json --samples samples.json');
    out[key] = argv[i+1];
  }
  if (!out['--spec'] || !out['--out'] || !out['--samples']) fail('缺少 --spec、--out 或 --samples');
  if (new Set(Object.values(out).map(p=>path.resolve(p))).size !== 3) fail('输入、动作和采样路径必须不同');
  return out;
}
function normalize(raw) {
  const s = object(raw, '输入');
  keysOnly(s,['name','duration','fps','loop','fadeInTime','fadeOutTime','requireNeutralEnds','parameters','sampleTimes'],'输入');
  if (typeof s.name !== 'string' || !s.name.trim()) fail('name 必须是非空字符串');
  const duration = finite(s.duration,'duration');
  const fps = finite(s.fps,'fps');
  if (duration <= 0 || duration > 3600 || fps <= 0 || fps > 240) fail('duration 须在 (0,3600] 秒，fps 须在 (0,240]');
  if (Math.ceil(duration*fps) > 120000) fail('采样帧数超过 120000');
  for (const [field,value] of [['fadeInTime',s.fadeInTime ?? 0],['fadeOutTime',s.fadeOutTime ?? 0]])
    if (finite(value,field) < 0) fail(`${field} 不能为负`);
  if (s.loop !== undefined && typeof s.loop !== 'boolean') fail('loop 必须是布尔值');
  if (s.requireNeutralEnds !== undefined && typeof s.requireNeutralEnds !== 'boolean') fail('requireNeutralEnds 必须是布尔值');
  if (!Array.isArray(s.parameters) || !s.parameters.length) fail('parameters 不能为空');
  const ids = new Set();
  const parameters = s.parameters.map((entry,index) => {
    const label = `parameters[${index}]`, p = object(entry,label);
    keysOnly(p,['id','min','max','neutral','keys'],label);
    if (typeof p.id !== 'string' || !/^[A-Za-z][A-Za-z0-9_]*$/.test(p.id)) fail(`${label}.id 无效`);
    if (ids.has(p.id)) fail(`参数重复: ${p.id}`);
    ids.add(p.id);
    const min=finite(p.min,`${p.id}.min`), max=finite(p.max,`${p.id}.max`), neutral=finite(p.neutral,`${p.id}.neutral`);
    if (!(min < max && neutral >= min && neutral <= max)) fail(`${p.id}: 范围或中性值无效`);
    if (!Array.isArray(p.keys) || p.keys.length < 2) fail(`${p.id}: 至少两个关键点`);
    const keys=p.keys.map((entry,j) => {
      const label=`${p.id}.keys[${j}]`, k=object(entry,label);
      keysOnly(k,['time','value','curve'],label);
      const time=finite(k.time,`${label}.time`), value=finite(k.value,`${label}.value`);
      if (time < 0 || time > duration) fail(`${label}: 时间超出动作范围`);
      if (value < min || value > max) fail(`${label}: 值 ${value} 超出 [${min}, ${max}]`);
      if (k.curve !== undefined && !['linear','bezier','step'].includes(k.curve)) fail(`${label}.curve 无效`);
      if (j && time <= p.keys[j-1].time) fail(`${p.id}: 关键点时间必须严格递增`);
      return {time,value,curve:k.curve ?? 'linear'};
    });
    if (keys[0].time !== 0 || keys.at(-1).time !== duration) fail(`${p.id}: 首尾关键点必须分别位于 0 和 duration`);
    if (p.keys.at(-1).curve !== undefined) fail(`${p.id}: 末关键点不应指定片段插值`);
    if (s.requireNeutralEnds !== false && (keys[0].value !== neutral || keys.at(-1).value !== neutral))
      fail(`${p.id}: 首尾未回中性值 ${neutral}`);
    return {id:p.id,min,max,neutral,keys,tangents:slopes(keys)};
  });
  if (s.loop === true && s.requireNeutralEnds === false)
    for (const p of parameters) if (p.keys[0].value !== p.keys.at(-1).value) fail(`${p.id}: 循环接点数值不一致`);
  const sampleTimes = s.sampleTimes ?? [];
  if (!Array.isArray(sampleTimes)) fail('sampleTimes 必须是数组');
  for (let i=0;i<sampleTimes.length;i++) if (finite(sampleTimes[i],`sampleTimes[${i}]`) < 0 || sampleTimes[i] > duration)
    fail(`sampleTimes[${i}] 超出动作范围`);
  return {name:s.name,duration,fps,loop:s.loop ?? false,fadeInTime:s.fadeInTime ?? 0,
    fadeOutTime:s.fadeOutTime ?? 0,parameters,sampleTimes};
}
function slopes(keys) {
  const delta=keys.slice(1).map((k,i)=>(k.value-keys[i].value)/(k.time-keys[i].time));
  return keys.map((_,i) => {
    if (i===0 || i===keys.length-1 || delta[i-1]*delta[i] <= 0) return 0;
    const left=keys[i].time-keys[i-1].time, right=keys[i+1].time-keys[i].time;
    // Weighted harmonic mean preserves monotonic segments without overshoot.
    const a=(2*right+left)/(left+right), b=(right+2*left)/(left+right);
    return 3/(a/delta[i-1]+b/delta[i]);
  });
}
function buildCurve(p) {
  const {keys}=p, m=p.tangents, segments=[keys[0].time,keys[0].value];
  let points=1;
  for (let i=0;i<keys.length-1;i++) {
    const a=keys[i], b=keys[i+1], dt=b.time-a.time;
    if (a.curve==='bezier') {
      segments.push(1,a.time+dt/3,a.value+m[i]*dt/3,
        b.time-dt/3,b.value-m[i+1]*dt/3,b.time,b.value);
      points+=3;
    } else {
      segments.push(a.curve==='step' ? 2 : 0,b.time,b.value);
      points++;
    }
  }
  return {curve:{Target:'Parameter',Id:p.id,Segments:segments},segments:keys.length-1,points};
}
function sample(p,time) {
  const {keys}=p;
  if (time >= keys.at(-1).time) return keys.at(-1).value;
  let i=0, end=keys.length-1;
  while (end-i>1) {
    const mid=(i+end)>>>1;
    if (keys[mid].time<time) i=mid; else end=mid;
  }
  const a=keys[i], b=keys[i+1], u=(time-a.time)/(b.time-a.time);
  if (a.curve==='step') return time < b.time ? a.value : b.value;
  if (a.curve==='linear') return a.value+(b.value-a.value)*u;
  const m=p.tangents, dt=b.time-a.time;
  const p1=a.value+m[i]*dt/3, p2=b.value-m[i+1]*dt/3, q=1-u;
  return q*q*q*a.value+3*q*q*u*p1+3*q*u*u*p2+u*u*u*b.value;
}
function compile(s) {
  const built=s.parameters.map(buildCurve);
  if (built.some(c=>!c.curve.Segments.every(Number.isFinite))) fail("曲线控制点不是有限数");
  const motion={Version:3,Meta:{Duration:s.duration,Fps:s.fps,FadeInTime:s.fadeInTime,
    FadeOutTime:s.fadeOutTime,Loop:s.loop,AreBeziersRestricted:true,
    CurveCount:built.length,TotalSegmentCount:built.reduce((n,c)=>n+c.segments,0),
    TotalPointCount:built.reduce((n,c)=>n+c.points,0),UserDataCount:0,TotalUserDataSize:0},
    Curves:built.map(x=>x.curve),UserData:[]};
  const times=new Set([0,s.duration,...s.sampleTimes]);
  for (const p of s.parameters) for (const k of p.keys) times.add(k.time);
  for (let i=0;i<Math.ceil(s.duration*s.fps);i++) times.add(Math.min(s.duration,i/s.fps));
  const rows=[...times].sort((a,b)=>a-b).map(time=>{
    const values={};
    for (const p of s.parameters) {
      const value=sample(p,time);
      if (!Number.isFinite(value) || value < p.min-1e-9 || value > p.max+1e-9)
        fail(`${p.id}: 插值在 ${time}s 越界`);
      values[p.id]=value;
    }
    return {time,values};
  });
  return {motion,comparison:{name:s.name,scope:'数值采样；尚未验证 Cubism Editor 或实际宿主播放、物理、遮挡和美术效果',
    duration:s.duration,fps:s.fps,parameters:s.parameters.map(({id,min,max,neutral})=>({id,min,max,neutral})),
    samples:rows}};
}
try {
  const a=args(process.argv.slice(2));
  if (a.help) {
    console.log('node motion.mjs --spec input.json --out output.motion3.json --samples samples.json');
  } else {
    const raw=JSON.parse(fs.readFileSync(a['--spec'],'utf8').replace(/^\uFEFF/,''));
    const {motion,comparison}=compile(normalize(raw));
    // Validate everything before creating either output. The caller chooses directories.
    const files=[a['--out'],a['--samples']];
    if (files.some(file=>fs.lstatSync(file,{throwIfNoEntry:false}))) fail('输出已存在，请选择新文件名');
    const created=[];
    try {
      for (const file of files) {
        const fd=fs.openSync(file,'wx');
        created.push({file,fd});
      }
      fs.writeFileSync(created[0].fd,JSON.stringify(motion,null,2)+'\n');
      fs.writeFileSync(created[1].fd,JSON.stringify(comparison,null,2)+'\n');
    } catch (e) {
      for (const {fd,file} of created) {
        const stat=fs.fstatSync(fd,{bigint:true});
        fs.closeSync(fd);
        const current=fs.lstatSync(file,{throwIfNoEntry:false,bigint:true});
        if (current?.isFile() && current.ino===stat.ino &&
            (current.dev===stat.dev || (process.platform==='win32' && current.dev===0n))) fs.unlinkSync(file);
      }
      throw e;
    }
    for (const {fd} of created) fs.closeSync(fd);
    console.log(JSON.stringify({ok:true,curves:motion.Meta.CurveCount,samples:comparison.samples.length,
      motion:a['--out'],comparison:a['--samples']}));
  }
} catch (error) {
  console.error(`motion: ${error.message}`);
  process.exitCode=1;
}
