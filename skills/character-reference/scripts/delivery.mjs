import fs from 'node:fs';
import { crc32 } from 'node:zlib';
import { build, filenames } from './build-gallery.mjs';
import { ensure, sets } from './recipes.mjs';
import { format, inside, exists, save, saveJSON, getJSON, hashObject, digest, stamp } from './project-io.mjs';
import { open, summary } from './project.mjs';

// PNG 本身已经压缩，ZIP 直接存储。所有条目均来自本地常量文件名，不解析外部 ZIP。
export function packZIP(entries) {
  ensure(entries.length===filenames.length,'只打包完整七视角。');
  const chunks=[],central=[];
  let offset=0;
  for (const [i,bytes] of entries.entries()) {
    const name=Buffer.from(filenames[i]);
    const h=Buffer.alloc(30);
    h.writeUInt32LE(0x04034b50);
    h.writeUInt16LE(20,4);
    h.writeUInt16LE(0x800,6);
    h.writeUInt16LE(33,12); // DOS 1980-01-01，确保相同输入产生相同 ZIP
    h.writeUInt32LE(crc32(bytes),14);
    h.writeUInt32LE(bytes.length,18);
    h.writeUInt32LE(bytes.length,22);
    h.writeUInt16LE(name.length,26);
    const cd=Buffer.alloc(46);
    cd.writeUInt32LE(0x02014b50);
    cd.writeUInt16LE(20,4);
    h.copy(cd,6,4,30);
    cd.writeUInt32LE(offset,42);
    chunks.push(h,name,bytes);
    central.push(cd,name);
    offset+=h.length+name.length+bytes.length;
    ensure(offset<=0xffffffff,'本组超过普通 ZIP 容量。');
  }
  const index=Buffer.concat(central),end=Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50);
  end.writeUInt16LE(entries.length,8);
  end.writeUInt16LE(entries.length,10);
  end.writeUInt32LE(index.length,12);
  end.writeUInt32LE(offset,16);
  return Buffer.concat([...chunks,index,end]);
}
function writeOnce(dir,file,data) {
  if(exists(dir,file)) ensure(digest(fs.readFileSync(inside(dir,file)))===digest(data),'已导出文件被改动，请检查 '+file);
  else save(dir,file,data);
}
function groupName(id){
  if(id.startsWith('L'))return 'Live2D';
  if(id.startsWith('M'))return '部件及换装';
  if(id.startsWith('R'))return '已完成的单图';
  if(id.startsWith('0')&&Number(id[1])<=4)return '正交设定';
  return '细节设定';
}
function sheet(row){
  const id=row.task.id;
  const compare=['01','03P','03B'].includes(id)?'four':['02','04','04P'].includes(id)?'top':'';
  return {id, name:row.task.name,file:row.job.result.file,group:groupName(id),compare};
}
export function gallery(ctx,{partial=false}={}) {
  ctx=open(ctx.dir);
  const stats=summary(ctx);
  ensure(stats.complete||partial,'还有未完成或已过期的任务。仅预览已核对图稿可用 --partial。');
  const {dir,doc}=ctx;
  const ready=ctx.rows.filter(r=>r.status==='pass');
  const current=new Map(ready.map(r=>[r.task.id,r]));
  const viewSets=[],packs=[],included=new Set(),display=new Map();
  const art={id:'00',name:'原画',group:'形象依据',file:doc.source.file};
  const files=[{id:'00',name:'原画',...doc.source,origin:'source'}];
  const cfg='图集配置.json',log='图稿清单与提示词.json',html='图集预览.html';
  for(const [f,key] of [[cfg,'gallery'],[log,'archive']]) {
    if(exists(dir,f)) {
      const prior=getJSON(dir,f);
      ensure(prior.format===format&&prior.document===key,'请保留手工文件 '+f+' 并更换输出目录。');
    }
  }
  if(exists(dir,html))ensure(fs.readFileSync(inside(dir,html),'utf8').startsWith('<!-- character-reference gallery v1 -->'),
    '拒绝覆盖自定义图集。');
  for(const set of sets){
    const rows=filenames.map((_,i)=>current.get(set.id+'-0'+(i+1)));
    if(!rows.every(Boolean))continue;
    const version=hashObject(rows.map(r=>r.job.result.sha256)).slice(0,16);
    const folder='sets/'+set.id+'/'+version;
    const archive=folder+'.zip';
    const bytes=rows.map((row,i)=>{
      const file=folder+'/'+filenames[i];
      const raw=fs.readFileSync(inside(dir,row.job.result.file));
      ensure(digest(raw)===row.job.result.sha256,'导出时单图发生变化。');
      writeOnce(dir,file,raw);
      display.set(row.task.id,file);
      included.add(row.task.id);
      return raw;
    });
    const zipped=packZIP(bytes);
    writeOnce(dir,archive,zipped);
    const entry={...set,folder,archive,note:'按鼻尖朝向区分左右。生成时只选一组。'};
    viewSets.push(entry);
    packs.push({...entry,sha256:digest(zipped),bytes:zipped.length,views:rows.map(r=>r.task.id)});
  }
  const sorted=ready.slice().sort((a,b)=>a.task.id.localeCompare(b.task.id,'en'));
  const sheets=[art,...sorted.filter(r=>!included.has(r.task.id)).map(sheet)];
  for (const row of sorted) {
    const {request,result,review}=row.job;
    files.push({id:row.task.id,name:row.task.name,...result,file:display.get(row.task.id)??result.file,
      inputs:result.origin==='existing'?[]:request.inputs, plannedRefs:row.task.refs, instructions:request.extraction,
      record:'jobs/'+row.ticket,review});
  }
  const config={format,document:'gallery',title:doc.name,start:current.has('01')?'01':sheets[1]?.id??'00',sheets,viewSets};
  saveJSON(dir,cfg,config,true);
  const data=build(inside(dir,cfg),inside(dir,html),{force:true});
  ensure(data.items.length===files.length,'图集项数与清单不一致。');
  saveJSON(dir,log,{format,document:'archive',title:doc.name,createdAt:stamp(),complete:stats.complete,
    driverAccepted:false,standard:stats.standard,profile:ctx.profile,files,viewSets:packs,pending:ctx.rows.filter(r=>r.status!=='pass').map(r=>r.task.id)},true);
  return {gallery:html,manifest:log,images:data.items.length,archives:packs.map(p=>p.archive),complete:stats.complete};
}
