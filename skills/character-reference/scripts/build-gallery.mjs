#!/usr/bin/env node
/** 从项目自己的 JSON 和本地原图生成一个离线 HTML。运行时不依赖 Node 或本地服务器。 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const templateFile = fileURLToPath(new URL('../assets/gallery.html', import.meta.url));
const marker = '<script type="application/json" id="catalog">null</script>';
const signature = '<!-- character-reference gallery v1 -->';
export const angles = ['正图', '左前 45°', '右前 45°', '左图', '右图', '背图', '顶图'];
export const filenames = ['01-正图.png', '02-左45度.png', '03-右45度.png', '04-左图.png',
  '05-右图.png', '06-背图.png', '07-顶图.png'];

function ensure(ok, message) {
  if (!ok) throw new Error(message);
}
function string(value, field) {
  ensure(typeof value === 'string' && value.trim(), '请填写 ' + field);
  return value.trim();
}
function optional(value, field) {
  return value == null || value === '' ? '' : string(value, field);
}
function identifier(value) {
  const id = string(value, 'id');
  ensure(/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(id), '图号只使用字母、数字、横线和下划线。请检查 ' + id);
  return id;
}
function childOf(root, fullPath) {
  const rel = path.relative(root, fullPath);
  return !path.isAbsolute(rel) && rel !== '..' && !rel.startsWith('..' + path.sep);
}
function readonlyHeader(file, size) {
  const fd = fs.openSync(file, 'r');
  try {
    const head = Buffer.alloc(size);
    const length = fs.readSync(fd, head, 0, head.length, 0);
    return head.subarray(0, length);
  } finally {
    fs.closeSync(fd);
  }
}
export function imageSize(file, pngOnly = false) {
  const png = /\.png$/i.test(file);
  const b = readonlyHeader(file, png ? 33 : 1024 * 1024);
  if (png && b.length === 33 && b.toString('hex', 0, 8) === '89504e470d0a1a0a' &&
      b.readUInt32BE(8) === 13 && b.toString('ascii', 12, 16) === 'IHDR') {
    return [b.readUInt32BE(16), b.readUInt32BE(20)];
  }
  if (!pngOnly && /\.jpe?g$/i.test(file) && b[0] === 255 && b[1] === 216) {
    let i = 2;
    while (i + 9 < b.length && b[i] === 255) {
      while (b[i] === 255) i++;
      const code = b[i++];
      if (code === 0xda || code === 0xd9 || i + 7 > b.length) break;
      const size = b.readUInt16BE(i);
      if (size < 2) break;
      if (code >= 0xc0 && code <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(code)) {
        return [b.readUInt16BE(i + 5), b.readUInt16BE(i + 3)];
      }
      i += size;
    }
  }
  throw new Error('无法读取图片尺寸，请检查 ' + file + (pngOnly ? '，七视角需要 PNG。' : '，母图需要 PNG 或 JPEG。'));
}

// 只将已登记字段写入 HTML，丢弃项目内部备注、工具参数等其他字段。
export function compile(configFile, htmlFile) {
  const config = path.resolve(configFile);
  const root = fs.realpathSync(path.dirname(config));
  const dst = path.dirname(path.resolve(htmlFile));
  const cfg = JSON.parse(fs.readFileSync(config, 'utf8').replace(/^\uFEFF/, ''));
  const title = string(cfg.title, 'title');
  const items = [], sets = [], ids = new Set(), files = new Set();
  ensure(Array.isArray(cfg.sheets ?? []) && Array.isArray(cfg.viewSets ?? []), 'sheets 与 viewSets 应为数组。');

  function asset(input) {
    const raw = string(input, '素材相对路径').replaceAll('\\', '/');
    ensure(!/[:\x00-\x1f]/.test(raw) && !raw.split('/').some(x => x === '..' || !x),
      '只接受项目目录里的相对路径，发现 ' + raw);
    const source = path.resolve(path.dirname(config), raw);
    ensure(fs.existsSync(source), '找不到素材 ' + raw);
    ensure(childOf(root, fs.realpathSync(source)) && fs.statSync(source).isFile(),
      '素材必须是项目目录里的文件，发现 ' + raw);
    const rel = path.relative(dst, source);
    ensure(!path.isAbsolute(rel), '图集和素材需要放在同一磁盘。');
    return { source, url: rel.split(path.sep).map(encodeURIComponent).join('/') };
  }
  function add(row, file) {
    const id = identifier(row.id);
    ensure(!ids.has(id), '图号重复 ' + id);
    const { source, url } = asset(file);
    const resolved = fs.realpathSync(source);
    const k = process.platform === 'win32' ? resolved.toLowerCase() : resolved;
    ensure(!files.has(k), '同一文件被重复登记，请核对 ' + file);
    const [w, h] = imageSize(source, !!row.set);
    ensure(w > 0 && h > 0, '图片尺寸无效 ' + file);
    files.add(k);
    ids.add(id);
    items.push({ ...row, id, src: url, w, h });
    return [w, h];
  }
  for (const s of cfg.sheets ?? []) {
    add({ id: s.id, name: string(s.name, '图名'), group: optional(s.group, 'group') || '参考图',
      compare: optional(s.compare, 'compare'), note: optional(s.note, 'note') }, s.file);
  }
  const parents = new Set(ids);
  for (const s of cfg.viewSets ?? []) {
    const id = identifier(s.id);
    ensure(!sets.some(g => g.id === id), '组号重复 ' + id);
    const name = string(s.name, id + ' 组名');
    const folder = string(s.folder, id + ' 素材目录').replace(/[\\/]+$/, '');
    const front = optional(s.front, 'front'), top = optional(s.top, 'top');
    for (const ref of [front, top]) {
      if (ref) ensure(parents.has(ref), '组 ' + id + ' 没有对应母图 ' + ref);
    }
    let zip = '';
    if (s.archive) {
      const { source, url } = asset(s.archive);
      ensure(/\.zip$/i.test(source) && readonlyHeader(source, 4).toString('hex') === '504b0304',
        '没有找到有效的 ZIP 文件头 ' + s.archive);
      zip = url;
    }
    const names = s.files ?? filenames;
    ensure(Array.isArray(names) && names.length === angles.length, id + ' 组必须提供七个按视角顺序排列的 PNG 文件名。');
    const group = { id, name, front, top, zip, views: [] };
    let resolution;
    for (let i = 0; i < angles.length; i++) {
      const view = i + 1;
      const key = id + '-' + String(view).padStart(2, '0');
      const file = string(names[i], id + ' 第 ' + view + ' 张图');
      ensure(!/[\\/]/.test(file) && /\.png$/i.test(file), id + ' 组请填写目录内的 PNG 文件名。');
      const size = add({ id: key, set: id, view, group: '七视角 · ' + name,
        name: name + ' · ' + angles[i], note: optional(s.note, 'note') }, folder + '/' + file);
      resolution ??= size.join('×');
      ensure(resolution === size.join('×'), key + ' 的分辨率与本组第一张不同，应为 ' + resolution);
      group.views.push(key);
    }
    sets.push(group);
  }
  ensure(items.length, '请登记至少一张母图或一组七视角。');
  const start = cfg.start == null ? items[0].id : identifier(cfg.start);
  ensure(ids.has(start), '默认图号不存在 ' + start);
  return { title, start, angles, sets, items };
}

export function build(config, out, { check = false, force = false } = {}) {
  const destination = path.resolve(out);
  ensure(/\.html$/i.test(destination), '输出文件名须以 .html 结尾。');
  ensure(destination !== templateFile, '请将输出放到自己的项目目录。');
  const catalog = compile(config, destination);
  const template = fs.readFileSync(templateFile, 'utf8');
  ensure(template.split(marker).length === 2, '找不到唯一的数据位置，请检查图集模板。');
  const safe = JSON.stringify(catalog).replaceAll('<', '\\u003c');
  const result = signature + '\n' + template.replace(marker, () => marker.replace('>null<', () => '>' + safe + '<'));
  if (check) return catalog;
  const existing = fs.lstatSync(destination, { throwIfNoEntry: false });
  if (existing) {
    ensure(force, '文件已存在。核对后可加 --force 更新本模板生成的 HTML。');
    ensure(existing.isFile() && existing.nlink === 1 &&
      readonlyHeader(destination, signature.length).toString() === signature, '只允许更新本模板生成的普通文件。');
  }
  fs.mkdirSync(path.dirname(destination), { recursive: true });
  const temp = destination + '.' + process.pid + '.tmp';
  fs.writeFileSync(temp, result, { flag: 'wx' });
  try {
    if (existing) fs.renameSync(temp, destination);
    else fs.copyFileSync(temp, destination, fs.constants.COPYFILE_EXCL);
  } finally {
    if (fs.existsSync(temp)) fs.unlinkSync(temp);
  }
  return catalog;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const { values } = parseArgs({ options: { config: { type: 'string' }, out: { type: 'string' },
      check: { type: 'boolean' }, force: { type: 'boolean' }, help: { type: 'boolean' } } });
    if (values.help) {
      console.log('node build-gallery.mjs --config 图集配置.json --out 图集预览.html [--check] [--force]');
      console.log('--check 只核对配置、路径和文件头。--force 更新本模板生成的页面。');
    } else {
      const data = build(string(values.config, '--config'), string(values.out, '--out'), values);
      console.log((values.check ? '检查通过' : '已生成 ' + values.out) + '，共 ' + data.items.length + ' 张，含 ' + data.sets.length + ' 组七视角。');
    }
  } catch (err) {
    console.error(err.message);
    process.exitCode = 1;
  }
}
