import fs from 'node:fs';
import path from 'node:path';
import { createHash, randomUUID } from 'node:crypto';
import { imageSize } from './build-gallery.mjs';
import { ensure } from './recipes.mjs';

export const digest = data => createHash('sha256').update(data).digest('hex');
export const hashObject = value => digest(JSON.stringify(value));
export const readJSON = file => JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
export const stamp = () => new Date().toISOString();
export const format = 'character-reference/1';
export const nonempty = v => typeof v === 'string' && v.trim().length > 0;

export function inside(dir,rel) {
  ensure(nonempty(rel) && !/[:\\\x00-\x1f]/.test(rel),'项目相对路径不合法。');
  let absolute = dir;
  for(const part of rel.split('/')) {
    ensure(part && part!=='.' && part!=='..','不能跳出项目目录。');
    absolute=path.join(absolute,part);
    const info=fs.lstatSync(absolute,{throwIfNoEntry:false});
    ensure(!info?.isSymbolicLink(),'请使用项目内的实际文件，发现链接 '+rel);
  }
  return absolute;
}
export function getJSON(dir,name) {
  return readJSON(inside(dir,name));
}
export function exists(dir,name) {
  return fs.existsSync(inside(dir,name));
}
export function save(dir,rel,content,replace=false) {
  const target=inside(dir,rel);
  fs.mkdirSync(path.dirname(target),{recursive:true});
  if(!replace){
    fs.writeFileSync(target,content,{flag:'wx'});
    return;
  }
  const tmp=target+'.'+randomUUID()+'.tmp';
  try {
    fs.writeFileSync(tmp,content,{flag:'wx'});
    fs.renameSync(tmp,target);
  } finally {
    if(fs.existsSync(tmp))fs.unlinkSync(tmp);
  }
}
export function saveJSON(dir,rel,value,replace=false) {
  if(replace && exists(dir,rel)) {
    const old=getJSON(dir,rel);
    ensure(old.format===format && old.document===value.document,'拒绝覆盖已有的自定义文件 '+rel);
  }
  save(dir,rel,JSON.stringify(value,null,2)+'\n',replace);
}
export function safeText(value,label) {
  ensure(nonempty(value), '请填写 '+label);
  ensure(!/(?:\b[a-z]:[\\/]|file:\/\/\/|[a-z]+:\/\/\S+@|github_pat_|-----BEGIN .*PRIVATE KEY|(?:api[_-]?key|secret|password|access_token)\s*[:=]|(?:sk-|ghp_)[\da-z_-]{16})/i.test(value),
    label+' 可能含本地路径或凭据，请去掉后再运行。');
  return value.trim();
}
export function fileInfo(file,pngOnly=false) {
  ensure(fs.statSync(file).isFile(),'请输入图片文件。');
  const [w,h]=imageSize(file,pngOnly);
  ensure(w>0 && h>0,'图片尺寸无效。');
  const raw=fs.readFileSync(file);
  const ext=path.extname(file).toLowerCase();
  if(ext==='.png') {
    ensure(raw.length>44 && raw.subarray(-12).toString('hex')==='0000000049454e44ae426082',
      'PNG 末尾不完整，请检查导出的文件。');
  }
  return {ext,w,h,bytes:raw.length,sha256:digest(raw)};
}
export function snapshot(dir,rel,source,pngOnly=false) {
  const info=fileInfo(source,pngOnly);
  const file=rel+info.ext;
  const target=inside(dir,file);
  fs.mkdirSync(path.dirname(target),{recursive:true});
  fs.copyFileSync(source,target,fs.constants.COPYFILE_EXCL);
  ensure(digest(fs.readFileSync(target))===info.sha256,'复制期间原图发生变化。');
  return {file,...info};
}
export function matches(dir,entry) {
  const full=inside(dir,entry.file);
  return fs.existsSync(full) && fs.statSync(full).size===entry.bytes && digest(fs.readFileSync(full))===entry.sha256;
}
export function docText(dir,name,marker,text) {
  const file=inside(dir,name);
  if(fs.existsSync(file))ensure(fs.readFileSync(file,'utf8').startsWith(marker),'已有自定义文件 '+name+'，请改名后再继续。');
  save(dir,name,marker+'\n'+text+'\n',true);
}
