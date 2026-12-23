#!/usr/bin/env node
import fs from 'node:fs';
import { parseArgs } from 'node:util';
import { inventory } from './live2d-inventory.mjs';
import { audit, local } from './live2d-assets.mjs';

const readJSON = file => JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
async function standardFor(dir) {
  const entry = new URL('../../character-reference/scripts/project.mjs',import.meta.url);
  if (!fs.existsSync(entry)) throw Error('--cap 需要相邻的 character-reference 工具来复核标准集。可省去 --cap 做只读检查。');
  const {open} = await import(entry);
  return open(dir).standard;
}

const usage='node scripts/check-assets.mjs --project <素材目录> (--revision <版本> [--assets 路径 --mapping 路径 --objects 路径 --model 路径] | --manifest 清单路径) [--print-manifest | --cap 角色目录 --strict --json]';
try {
  const options={};
  for(const key of ['project','revision','manifest','assets','mapping','objects','model','cap'])options[key]={type:'string'};
  for(const key of ['print-manifest','strict','json','help'])options[key]={type:'boolean'};
  const {values:v}=parseArgs({options});
  if(v.help){console.log(usage);process.exit(0);}
  if(!v.project||(!v.manifest&&!v.revision)||v.manifest&&[v.assets,v.mapping,v.model,v.objects,v.revision].some(Boolean)
    ||v['print-manifest']&&(v.strict||v.cap||v.manifest)||v.cap&&!v.manifest)throw Error(usage);
  const root=fs.realpathSync.native(v.project);
  const m=v.manifest?readJSON(local(root,v.manifest)):inventory(root,v);
  if(v['print-manifest']){
    m.requiredIds=m.items.map(i=>i.id);
    m.requiredGroups=Object.fromEntries(m.items.map(i=>[i.id,i.group]));
    console.log(JSON.stringify(m,null,2));
  }else{
    const r=await audit(root,m,v.cap?await standardFor(v.cap):null);
    if(v.json)console.log(JSON.stringify(r,null,2));
    else{
      console.log(r.revision,r.items.length+' 件',r.uniquePixels+' 种 PNG 内容',r.runtime.files.length+' 个运行文件');
      console.table(r.groups);
      console.log(r.stages);
      for(const p of r.problems)console.log(p.severity,p.code,p.item??'-',p.detail);
      console.log(r.scope);
    }
    if(!r.ok||v.strict&&!r.complete)process.exitCode=1;
  }
}catch(e){
  if(process.argv.includes('--json'))console.log(JSON.stringify({ok:false,complete:false,errors:[e.message]}));
  else console.error(e.message);
  process.exitCode=1;
}
