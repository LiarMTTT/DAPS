import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const own = (object, key) => Object.prototype.hasOwnProperty.call(object, key);
const validString = value => typeof value === 'string' && value.length > 0;

function reader(root) {
  if (!path.isAbsolute(root)) throw new Error('Inventory root must be an absolute path');
  const base = path.resolve(root);
  if (fs.lstatSync(base).isSymbolicLink()) throw new Error(`Symbolic link is not allowed as inventory root: ${base}`);
  const inputs = [];
  const cache = new Map();

  function resolve(relative) {
    if (!validString(relative) || path.isAbsolute(relative) || path.win32.isAbsolute(relative)) {
      throw new Error(`Unsafe inventory path: ${String(relative)}`);
    }
    const parts = relative.replaceAll('\\', '/').split('/');
    if (parts.some(part => !part || part === '.' || part === '..' || part.includes(':'))) {
      throw new Error(`Unsafe inventory path: ${relative}`);
    }
    let current = base;
    for (const part of parts) {
      current = path.join(current, part);
      let stat;
      try { stat = fs.lstatSync(current); }
      catch (error) { throw new Error(`Missing inventory input ${relative}: ${error.message}`); }
      if (stat.isSymbolicLink()) throw new Error(`Symbolic link is not allowed: ${relative}`);
    }
    const absolute = path.join(base, ...parts);
    const local = path.relative(base, absolute);
    if (!local || local.startsWith('..') || path.isAbsolute(local)) {
      throw new Error(`Unsafe inventory path: ${relative}`);
    }
    if (!fs.statSync(absolute).isFile()) throw new Error(`Inventory input is not a file: ${relative}`);
    return { absolute, file: parts.join('/') };
  }

  function read(relative) {
    const { absolute, file } = resolve(relative);
    if (cache.has(file)) return cache.get(file);
    const bytes = fs.readFileSync(absolute);
    const result = { file, bytes, sha256: sha256(bytes) };
    inputs.push({ file, sha256: result.sha256 });
    cache.set(file, result);
    return result;
  }

  function json(relative) {
    const input = read(relative);
    try { return { data: JSON.parse(input.bytes.toString('utf8')), input }; }
    catch (error) { throw new Error(`Invalid JSON in ${input.file}: ${error.message}`); }
  }
  return { read, json, inputs };
}

function groupOf(layer) {
  const tags = Array.isArray(layer.tags) ? layer.tags.filter(validString).map(x => x.toLowerCase()) : [];
  const name = `${layer.name ?? ''} ${layer.id ?? ''}`.toLowerCase();
  const has = (...words) => words.some(word => tags.includes(word) || new RegExp(`\\b${word}\\b`, 'i').test(name.replaceAll('_', ' ')));
  if (has('ornament', 'accessory', 'hairpin', 'bow', 'ribbon', 'charm', 'jewel', 'pendant', '饰', '发饰')) return 'ornament';
  if (has('brow', 'eyebrow', '眉')) return 'brow';
  if (has('mouth', 'lip', 'tooth', 'teeth', 'tongue', 'cavity', '口', '唇', '牙', '舌')) return 'mouth';
  if (has('eye', 'eyewhite', 'iris', 'irides', 'pupil', 'lash', 'eyelash', 'glint', 'crease', '眼', '睫')) return 'eye';
  if (has('hair', 'bangs', 'curl', '发')) return 'hair';
  if (has('neck', 'shoulder', '颈', '肩')) return 'neck';
  if (has('face', 'nose', 'ear', 'ears', '脸', '鼻', '耳')) return 'face';
  return 'other';
}

function sideOf(layer, matches) {
  const explicit = [...(Array.isArray(layer.tags) ? layer.tags : []), ...matches.map(x => x.side)]
    .filter(validString).map(x => x.toLowerCase());
  const left = explicit.includes('left');
  const right = explicit.includes('right');
  if (left !== right) return left ? 'left' : 'right';
  if (left && right) return 'unknown';
  const name = `${layer.name ?? ''} ${layer.id ?? ''}`.replaceAll('_', ' ').toLowerCase();
  if (/\bleft\b/.test(name)) return 'left';
  if (/\bright\b/.test(name)) return 'right';
  return matches.some(x => String(x.side).toUpperCase() === 'NONE') ? 'center' : 'unknown';
}

function objectRecords(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('Objects JSON must be a keyed object');
  const records = [];
  for (const [key, value] of Object.entries(data)) {
    for (const object of Array.isArray(value) ? value : [value]) {
      if (object && typeof object === 'object') records.push({ key, object });
    }
  }
  return records;
}

function meshFrom(id, record) {
  const object = record?.object;
  const rawMasks = object?.static?.masked_by;
  const masks = Array.isArray(rawMasks) && rawMasks.every(validString) ? [...rawMasks] : null;
  const drivers = object
    ? [...new Set([
        ...Object.keys(object.axes ?? {}),
        ...(Array.isArray(object.channels) ? object.channels.flatMap(channel => Object.keys(channel.axes ?? {})) : []),
        ...(Array.isArray(object.inherited) ? object.inherited.flatMap(parent => Array.isArray(parent.parameters) ? parent.parameters : []) : []),
      ])]
    : [];
  const parent = validString(object?.parent) ? object.parent : null;
  const order = typeof object?.static?.draw_order === 'number' && Number.isFinite(object.static.draw_order)
    ? object.static.draw_order : null;
  return { id, masks, parent, drivers, order };
}

/** Read a PSD2Live layout and optional local object evidence without modifying the source tree. */
export function inventory(root, {
  assets = 'assets/model.json',
  mapping = 'export/runtime/model.psd2live.json',
  objects,
  model = 'export/runtime/model.model3.json',
  revision,
} = {}) {
  const io = reader(root);
  const layout = io.json(assets).data;
  const mapped = io.json(mapping).data;
  io.json(model);
  const objectData = objects === undefined ? null : io.json(objects).data;
  if (!layout || !Array.isArray(layout.layers) || !layout.canvas) throw new Error('Assets JSON has no layers or canvas');
  if (!mapped || !Array.isArray(mapped.layers)) throw new Error('PSD2Live mapping JSON has no layers');
  const { width, height } = layout.canvas;
  if (![width, height].every(x => Number.isFinite(x) && x > 0)) throw new Error('Invalid asset canvas');
  const checks = [];
  if (mapped.canvas && (mapped.canvas.width !== width || mapped.canvas.height !== height)) {
    checks.push({ code: 'canvas-mismatch', severity: 'warning', message: 'Asset and mapping canvas dimensions differ' });
  }
  const sourceCount = new Map();
  for (const layer of layout.layers) {
    if (validString(layer?.name)) sourceCount.set(layer.name, (sourceCount.get(layer.name) ?? 0) + 1);
  }
  const bySource = new Map();
  for (const entry of mapped.layers) {
    if (!validString(entry?.source)) continue;
    if (!bySource.has(entry.source)) bySource.set(entry.source, []);
    bySource.get(entry.source).push(entry);
  }
  const records = objectData === null ? [] : objectRecords(objectData);
  const byTarget = new Map();
  for (const record of records) {
    const target = record.object.target;
    if (!validString(target) || !target.startsWith('mesh:')) continue;
    const id = target.slice(5);
    if (!byTarget.has(id)) byTarget.set(id, []);
    byTarget.get(id).push(record);
  }

  const ids = new Set();
  const items = layout.layers.map((layer, index) => {
    if (!validString(layer?.id) || !validString(layer.name)) throw new Error(`Invalid asset layer at index ${index}`);
    if (ids.has(layer.id)) throw new Error(`Duplicate asset layer ID: ${layer.id}`);
    ids.add(layer.id);
    const rect = layer.rect;
    if (!rect || ![rect.left, rect.top, rect.width, rect.height].every(Number.isFinite)
      || rect.width <= 0 || rect.height <= 0) throw new Error(`Invalid rectangle for ${layer.id}`);
    const source = layer.name;
    const ambiguous = sourceCount.get(source) !== 1;
    const matches = ambiguous ? [] : bySource.get(source) ?? [];
    if (ambiguous) checks.push({ code: 'ambiguous-source', severity: 'warning', item: layer.id, message: `Source name occurs more than once: ${source}` });
    else if (!matches.length) checks.push({ code: 'unmapped-source', severity: 'warning', item: layer.id, message: `No PSD2Live mapping for ${source}` });
    const meshIds = [...new Set(matches.map(entry => entry.drawable).filter(validString))];
    const meshes = meshIds.map(id => {
      const candidates = (byTarget.get(id) ?? []).filter(record => record.object.name === source || record.key === source);
      if (candidates.length > 1) {
        checks.push({ code: 'ambiguous-object', severity: 'warning', item: layer.id, message: `Multiple object records for ${source} / ${id}` });
        return meshFrom(id, null);
      }
      if (objectData !== null && candidates.length === 0) checks.push({ code: 'missing-object', severity: 'warning', item: layer.id, message: `No object record for ${source} / ${id}` });
      return meshFrom(id, candidates[0]);
    });
    const image = layer.image?.path;
    if (!validString(image) || !/\.png$/i.test(image)) throw new Error(`Invalid PNG path for ${layer.id}`);
    const imageParts = image.replaceAll('\\', '/').split('/');
    if (imageParts.some(part => !part || part === '.' || part === '..' || part.includes(':'))) {
      throw new Error(`Unsafe PNG path for ${layer.id}: ${image}`);
    }
    const assetDir = path.posix.dirname(io.read(assets).file);
    const pngPath = path.posix.join(assetDir, ...imageParts);
    const png = io.read(pngPath);
    return {
      id: layer.id,
      name: source,
      group: groupOf(layer),
      side: sideOf(layer, matches),
      tags: Array.isArray(layer.tags) ? layer.tags.filter(validString) : [],
      file: png.file,
      sha256: png.sha256,
      rect: { left: rect.left, top: rect.top, width: rect.width, height: rect.height },
      sourceLayer: source,
      meshes,
    };
  });
  io.inputs.sort((a, b) => a.file.localeCompare(b.file, 'en'));
  return { format: 'live2d-assets/1', revision: revision ?? null, model: io.read(model).file,
    canvas: { width, height }, items, inputs: io.inputs, checks };
}
