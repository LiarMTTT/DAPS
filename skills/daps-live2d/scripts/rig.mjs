#!/usr/bin/env node
// Plan keyforms from the current mesh. Never contacts or writes an editor.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';

const check = (ok,message) => {if (!ok) throw Error(message);};
const finite = Number.isFinite;
const validId = x => typeof x === 'string' && /^[A-Za-z][A-Za-z0-9_]*$/.test(x);
const hash = x => createHash('sha256').update(JSON.stringify(x)).digest('hex');
const point = p => Array.isArray(p) && p.length===2 && p.every(finite);
function area([i,j,k],p) {
  const [a,b]=p[i], [x,y]=p[j], [u,v]=p[k];
  return (x-a)*(v-b)-(y-b)*(u-a);
}

// For linearly moving vertices the signed area is quadratic in t. Check the
// interior minimum too. Two valid endpoints can hide a collapsed eyelid.
function sweep(triangles,base,from,to,where) {
  const mid=from.map(([x,y],i)=>[(x+to[i][0])/2,(y+to[i][1])/2]);
  let worst={ratio:Infinity};
  for (const [i,triangle] of triangles.entries()) {
    const r=base[i], start=area(triangle,from)/r, end=area(triangle,to)/r;
    const a=2*(end+start-2*area(triangle,mid)/r), b=end-start-a;
    check([start,end,a,b].every(finite),where+' 面积计算超出范围');
    const t=a>0 ? Math.max(0,Math.min(1,-b/(2*a))) : (start<=end?0:1);
    const ratio=t===0?start:t===1?end:(a*t+b)*t+start;
    check(ratio>1e-10,where+' 三角面 '+i+' 翻面或退化，插值位置 '+t);
    if (ratio<worst.ratio) worst={triangle:i,t,ratio};
  }
  return worst;
}

// Each edit round uses the current, not the original, keyform bounds.
function shifts(target,key,points,goal) {
  const bins=new Map();
  const active=points.map(([x,y],i)=>{
    const d=[goal[i][0]-x,goal[i][1]-y];
    if (d.some(v=>v!==0)) {
      const id=JSON.stringify(d);
      if (!bins.has(id)) bins.set(id,{d,indices:[]});
      bins.get(id).indices.push(i);
    }
    return [x,y];
  });
  const changes=[], rows=[...bins.values()];
  for (let i=0;i<rows.length;i+=16) {
    let l=Infinity,t=Infinity,r=-Infinity,b=-Infinity;
    for (const [x,y] of active) {
      l=Math.min(l,x); r=Math.max(r,x); t=Math.min(t,y); b=Math.max(b,y);
    }
    check(r>l && b>t && finite(r-l) && finite(b-t),target+' 位移基准框退化');
    const operations=rows.slice(i,i+16).map(({d,indices})=>{
      const delta=[d[0]/(r-l),d[1]/(b-t)];
      check(delta.every(finite),target+' 位移超出计算范围');
      for (const n of indices) active[n]=goal[n];
      return {type:'translate',selection:{indices},delta};
    });
    changes.push({target,key,operations});
  }
  return changes;
}

export function plan(source) {
  const {revision,parameters,meshes}=source;
  check(typeof revision==='string' && revision.trim(),'缺少工程版本 revision');
  check(Array.isArray(parameters) && parameters.length && Array.isArray(meshes) && meshes.length,'缺少参数或网格');
  const axes=new Map(), targets=new Set();
  for (const {id,min,max,neutral} of parameters) {
    check(validId(id) && !axes.has(id) && [min,max,neutral].every(finite) && min<max &&
      min<=neutral && neutral<=max,'参数编号重复或范围无效 '+id);
    axes.set(id,{min,max,neutral});
  }
  const jobs=meshes.map(({target,points,triangles,forms,locked=[]})=>{
    check(typeof target==='string' && /^mesh:[^\s]+$/.test(target) && !targets.has(target),'缺失或重复的 mesh 目标');
    targets.add(target);
    check(Array.isArray(points) && points.length>=3 && points.every(point),target+' 顶点格式错误');
    const index=i=>Number.isInteger(i) && i>=0 && i<points.length;
    check(Array.isArray(locked) && locked.every(index),target+' 锁定点越界');
    check(Array.isArray(triangles) && triangles.length,target+' 缺少三角面');
    const seen=new Set();
    const base=triangles.map((tri,i)=>{
      check(Array.isArray(tri) && tri.length===3 && tri.every(index),target+' 三角面索引错误 '+i);
      const key=[...tri].sort((a,b)=>a-b).join(',');
      const a=area(tri,points);
      check(!seen.has(key) && finite(a) && a!==0,target+' 重复或退化的原始面 '+i);
      seen.add(key);
      return a;
    });
    check(Array.isArray(forms) && forms.length,target+' 缺少目标关键形');
    const lattice=new Map(), paths=[];
    let ids,neutral;
    const changes=forms.map(({key,points:goal},n)=>{
      const tag=target+' 关键形 '+n;
      check(key && typeof key==='object' && !Array.isArray(key),tag+' 需要参数对象');
      const names=Object.keys(key).sort();
      if (!ids) {
        ids=names;
        check(ids.length && ids.every(id=>axes.has(id)),tag+' 参数未定义');
        neutral=ids.map(id=>axes.get(id).neutral);
        lattice.set(JSON.stringify(neutral),{values:neutral,points,name:'neutral'});
      }
      check(names.join(',')===ids.join(',') && names.every(id=>axes.has(id)),tag+' 同一网格的参数集合必须一致');
      const values=ids.map(id=>key[id]);
      check(values.every((v,i)=>finite(v) && v>=axes.get(ids[i]).min && v<=axes.get(ids[i]).max),tag+' 参数越界');
      const k=JSON.stringify(values);
      check(!lattice.has(k),tag+' 关键形重复或覆盖中性位');
      check(Array.isArray(goal) && goal.length===points.length && goal.every(point),tag+' 目标点数量或坐标错误');
      for (const i of locked) check(points[i].every((v,j)=>v===goal[i][j]),tag+' 改动锁定点 '+i);
      lattice.set(k,{values,points:goal,name:n});
      return {seed:{op:'seed',target,key},deform:shifts(target,key,points,goal),goal};
    });
    for (const [n,form] of forms.entries()) {
      paths.push({from:'neutral',to:n,...sweep(triangles,base,points,form.points,target+' neutral → '+n)});
    }
    // Also examine neighboring keys on each axis of combination shapes.
    for (let d=0;d<ids.length;d++) {
      const lines=new Map();
      for (const pose of lattice.values()) {
        const key=JSON.stringify(pose.values.filter((_,i)=>i!==d));
        if (!lines.has(key)) lines.set(key,[]);
        lines.get(key).push(pose);
      }
      for (const row of lines.values()) {
        row.sort((a,b)=>a.values[d]-b.values[d]);
        for (let i=1;i<row.length;i++) {
          const a=row[i-1], b=row[i];
          if (a.name==='neutral'||b.name==='neutral') continue;
          paths.push({from:a.name,to:b.name,axis:ids[d],
            ...sweep(triangles,base,a.points,b.points,target+' '+a.name+' → '+b.name)});
        }
      }
    }
    return {target,topology:hash({points,triangles}),changes,paths};
  });
  return {schema:'daps.live2d.rig.1',revision,input:hash(source),jobs,parameters,
    state:'plan_only',signoff:null,scope:'线性点位与相邻单轴插值。未试装，未验证多轴混合、遮罩、渲染或目标端。'};
}

if (process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  try {
    const {values:v}=parseArgs({options:{spec:{type:'string'},out:{type:'string'},help:{type:'boolean'}}});
    const usage='node scripts/rig.mjs --spec rig.json [--out edits.json]';
    if (v.help) console.log(usage);
    else {
      check(v.spec,usage);
      const result=plan(JSON.parse(fs.readFileSync(v.spec,'utf8').replace(/^\uFEFF/,'')));
      const json=JSON.stringify(result,null,2)+'\n';
      if (v.out!==undefined) fs.writeFileSync(v.out,json,{flag:'wx'});
      else process.stdout.write(json);
    }
  } catch(e) {console.error(e.message);process.exitCode=1;}
}
