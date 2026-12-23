#!/usr/bin/env node
// Pack registered RGBA PNG artwork into a layered PSD and an in-place PNG preview.
// Node 22+, built-in modules only. Input order is top to bottom.
import fs from 'node:fs';
import path from 'node:path';
import { deflateSync, crc32 } from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { relativeName, localFile } from './check-live2d.mjs';
import { layerPNG } from './layer-png.mjs';

const fail = message => { throw new Error(message); };
const check = (condition, message) => { if (!condition) fail(message); };
const cat = (...parts) => Buffer.concat(parts);
const ascii = value => Buffer.from(value, 'ascii');
const u16 = value => { const b = Buffer.alloc(2); b.writeUInt16BE(value); return b; };
const i16 = value => { const b = Buffer.alloc(2); b.writeInt16BE(value); return b; };
const u32 = value => { const b = Buffer.alloc(4); b.writeUInt32BE(value); return b; };
const i32 = value => { const b = Buffer.alloc(4); b.writeInt32BE(value); return b; };
const field = value => cat(u32(value.length), value);
const integer = (value, label) => check(Number.isSafeInteger(value), `${label} must be an integer`);

function cropRGBA(source, sourceWidth, rect) {
  const [x, y, width, height] = rect;
  const out = Buffer.alloc(width * height * 4);
  for (let row = 0; row < height; row++)
    source.copy(out, row * width * 4, ((y + row) * sourceWidth + x) * 4,
      ((y + row) * sourceWidth + x + width) * 4);
  return out;
}

function channels(rgba, width, height) {
  const planes = Array.from({ length: 4 }, () => Buffer.alloc(width * height));
  for (let pixel = 0; pixel < width * height; pixel++)
    for (let channel = 0; channel < 4; channel++) planes[channel][pixel] = rgba[pixel * 4 + channel];
  return planes;
}

function blend(canvas, canvasWidth, layer) {
  const { left, top, width, height, rgba } = layer;
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const src = (y * width + x) * 4;
    const dst = ((top + y) * canvasWidth + left + x) * 4;
    const sa = rgba[src + 3] / 255;
    if (sa === 0) continue;
    const da = canvas[dst + 3] / 255;
    const oa = sa + da * (1 - sa);
    for (let channel = 0; channel < 3; channel++)
      canvas[dst + channel] = Math.round((rgba[src + channel] * sa + canvas[dst + channel] * da * (1 - sa)) / oa);
    canvas[dst + 3] = Math.round(oa * 255);
  }
}

function pngChunk(type, data) {
  const body = cat(ascii(type), data);
  return cat(u32(data.length), body, u32(crc32(body)));
}
function previewPNG(rgba, width, height) {
  const stride = width * 4;
  const scanlines = Buffer.alloc((stride + 1) * height);
  for (let y = 0; y < height; y++) rgba.copy(scanlines, y * (stride + 1) + 1, y * stride, (y + 1) * stride);
  return cat(Buffer.from('89504e470d0a1a0a', 'hex'),
    pngChunk('IHDR', cat(u32(width), u32(height), Buffer.from([8, 6, 0, 0, 0]))),
    pngChunk('IDAT', deflateSync(scanlines)), pngChunk('IEND', Buffer.alloc(0)));
}

function nameExtra(name) {
  const fallback = Buffer.from(name.replace(/[^\x20-\x7e]/g, '_'), 'ascii').subarray(0, 255);
  const pascal = cat(Buffer.from([fallback.length]), fallback);
  const padded = cat(pascal, Buffer.alloc((4 - pascal.length % 4) % 4));
  const codeUnits = Buffer.from(name, 'utf16le');
  const utf16be = Buffer.alloc(codeUnits.length);
  for (let i = 0; i < codeUnits.length; i += 2) {
    utf16be[i] = codeUnits[i + 1]; utf16be[i + 1] = codeUnits[i];
  }
  const unicode = cat(u32(codeUnits.length / 2), utf16be);
  return cat(u32(0), u32(0), padded, ascii('8BIMluni'), field(unicode));
}

function makePSD(layers, composite, width, height) {
  const records = [], imageData = [];
  // PSD records run from background to foreground, opposite to the manifest.
  for (const layer of [...layers].reverse()) {
    const { left, top, width: w, height: h, name, visible, rgba } = layer;
    const plane = channels(rgba, w, h);
    const ids = [0, 1, 2, -1];
    const pad = Buffer.alloc((w*h) % 2);
    records.push(cat(i32(top), i32(left), i32(top + h), i32(left + w), u16(4),
      ...ids.map(id => cat(i16(id), u32(w * h + 2 + pad.length))),
      ascii('8BIMnorm'), Buffer.from([255, 0, visible ? 0 : 2, 0]), field(nameExtra(name))));
    for (const id of ids) imageData.push(u16(0), plane[id < 0 ? 3 : id], pad);
  }
  const compositePlanes = channels(composite, width, height);
  const layerInfo = cat(i16(-layers.length), ...records, ...imageData);
  const layerAndMask = cat(field(layerInfo), u32(0));
  const psd = cat(ascii('8BPS'), u16(1), Buffer.alloc(6), u16(4), u32(height), u32(width),
    u16(8), u16(3), u32(0), u32(0), field(layerAndMask), u16(0), ...compositePlanes);
  check(psd.length < 0x80000000, 'PSD would exceed the 2 GiB classic PSD limit');
  return psd;
}

export function pack(manifestPath, outputDir) {
  const source = path.resolve(manifestPath);
  const destination = path.resolve(outputDir);
  const root = fs.realpathSync.native(path.dirname(source));
  const manifest = JSON.parse(fs.readFileSync(source, 'utf8').replace(/^\uFEFF/, ''));
  check(manifest && typeof manifest === 'object' && !Array.isArray(manifest), 'Manifest must be an object');
  const width = manifest.canvas?.width, height = manifest.canvas?.height;
  integer(width, 'canvas.width'); integer(height, 'canvas.height');
  check(width > 0 && height > 0 && width <= 16384 && height <= 16384 && width * height <= 24_000_000,
    'Canvas must be positive, at most 16384 per side and 24 million pixels');
  check(Array.isArray(manifest.layers) && manifest.layers.length > 0 && manifest.layers.length <= 32767,
    'layers must contain 1 to 32767 entries in top-to-bottom order');
  const layers = [];
  let totalPixels = 0;
  for (const [index, entry] of manifest.layers.entries()) {
    const label = `layers[${index}]`;
    check(entry && typeof entry === 'object' && !Array.isArray(entry), `${label} must be an object`);
    check(typeof entry.name === 'string' && entry.name.trim() === entry.name && entry.name.length > 0 &&
      Buffer.byteLength(entry.name, 'utf16le') <= 510, `${label}.name must contain 1 to 255 UTF-16 code units`);
    check(typeof entry.file === 'string' && entry.file.length > 0, `${label}.file is required`);
    integer(entry.left, `${label}.left`); integer(entry.top, `${label}.top`);
    check(entry.left >= 0 && entry.top >= 0, `${label} origin must be on the canvas`);
    check(entry.visible === undefined || typeof entry.visible === 'boolean', `${label}.visible must be boolean`);
    const bytes = fs.readFileSync(localFile(root, relativeName(entry.file)));
    const info = layerPNG(bytes, { rgba: true });
    const rect = entry.sourceRect ?? [0, 0, info.width, info.height];
    check(Array.isArray(rect) && rect.length === 4, `${label}.sourceRect must be [x,y,width,height]`);
    rect.forEach((value, n) => integer(value, `${label}.sourceRect[${n}]`));
    const [x, y, w, h] = rect;
    check(x >= 0 && y >= 0 && w > 0 && h > 0 && x + w <= info.width && y + h <= info.height,
      `${label}.sourceRect is outside the PNG`);
    check(entry.left + w <= width && entry.top + h <= height, `${label} extends outside the canvas`);
    totalPixels += w * h;
    check(totalPixels <= 24_000_000, 'Total layer area exceeds 24 million pixels');
    const rgba = cropRGBA(info.rgba, info.width, rect);
    layers.push({ name: entry.name, left: entry.left, top: entry.top, width: w, height: h,
      visible: entry.visible !== false, rgba });
  }
  const composite = Buffer.alloc(width * height * 4);
  for (const layer of [...layers].reverse()) if (layer.visible) blend(composite, width, layer);
  const psd = makePSD(layers, composite, width, height);
  const preview = previewPNG(composite, width, height);
  check(!fs.existsSync(destination), 'Output directory already exists; choose a new directory');
  fs.mkdirSync(destination, { recursive: false });
  fs.writeFileSync(path.join(destination, 'layers.psd'), psd, { flag: 'wx' });
  fs.writeFileSync(path.join(destination, 'composite.png'), preview, { flag: 'wx' });
  return { psd: path.join(destination, 'layers.psd'), preview: path.join(destination, 'composite.png') };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    check(process.argv.length === 4, 'Usage: node pack-layers.mjs <manifest.json> <new-output-dir>');
    const result = pack(process.argv[2], process.argv[3]);
    console.log(JSON.stringify(result));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
