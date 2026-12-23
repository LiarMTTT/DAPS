import fs from 'node:fs';
import path from 'node:path';
import { ensure } from './recipes.mjs';
import { inside, save } from './project-io.mjs';
import { fields, names, topics } from './set-review.mjs';

export function exportSetPage(ctx,report,out){
  const file=path.resolve(out),dir=path.dirname(file);
  ensure(/\.html$/i.test(file)&&fs.realpathSync.native(dir)===dir,'请在实际目录另存新的 .html 文件。');
  const link=photo=>{
    const rel=path.relative(dir,inside(ctx.dir,photo.file));
    ensure(!path.isAbsolute(rel),'请把复核页放在与图稿相同的驱动器。');
    return rel.split(path.sep).map(encodeURIComponent).join('/');
  };
  const urls={'00':link(report.source)};
  for(const [id,photo] of Object.entries(report.images))urls[id]=link(photo);
  if(report.previous)urls.old=link(report.previous);
  const template=fs.readFileSync(new URL('../assets/set-review.html',import.meta.url),'utf8');
  const json=JSON.stringify({report,fields,names,topics,urls}).replaceAll('<','\\u003c');
  save(dir,path.basename(file),template.replace('/*SET_DATA*/null',()=>json));
}
