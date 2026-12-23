/** 检查单层 PNG 的实际透明度和非全透明像素边界。仅使用 Node.js 内置模块。 */
import { crc32, inflateSync } from 'node:zlib';

const MAGIC = Buffer.from('89504e470d0a1a0a', 'hex');
const MAX_FILE = 64 * 1024 * 1024;
const MAX_PIXELS = 24_000_000;
const MAX_SIDE = 16_384;
const fail = message => { throw new Error(message); };
const requireValid = (condition, message) => { if (!condition) fail(message); };

/**
 * @param {Buffer} bytes PNG 文件内容
 * @param {{rgba?:boolean}} [options] 需要完整的 RGBA8 像素时指定 rgba。
 * @returns {{rgba?:Buffer,width:number,height:number,nonTransparent:number,transparent:number,partial:number,bounds:[number,number,number,number]|null}}
 */
export function layerPNG(bytes, { rgba = false } = {}) {
  requireValid(Buffer.isBuffer(bytes) && bytes.length >= 45 && bytes.length <= MAX_FILE &&
    bytes.subarray(0, 8).equals(MAGIC), '输入必须是不超过 64 MiB 的 PNG Buffer。');

  let offset = 8;
  let width, height, channels, colorType;
  let seenIHDR = false, seenIDAT = false, seenIEND = false, closedIDAT = false;
  const parts = [];
  while (offset < bytes.length) {
    requireValid(offset + 12 <= bytes.length, 'PNG 数据块不完整。');
    const length = bytes.readUInt32BE(offset);
    const end = offset + 12 + length;
    requireValid(length <= MAX_FILE && end <= bytes.length, 'PNG 数据块长度无效或文件不完整。');
    const type = bytes.toString('ascii', offset + 4, offset + 8);
    requireValid(/^[A-Za-z]{4}$/.test(type), 'PNG 数据块类型无效。');
    requireValid(crc32(bytes.subarray(offset + 4, offset + 8 + length)) ===
      bytes.readUInt32BE(offset + 8 + length), `PNG 数据块校验失败：${type}。`);
    const body = bytes.subarray(offset + 8, offset + 8 + length);

    if (!seenIHDR) requireValid(type === 'IHDR', 'PNG 文件头必须是第一个数据块。');
    if (type === 'IHDR') {
      requireValid(!seenIHDR && length === 13, 'PNG 文件头无效或重复。');
      seenIHDR = true;
      width = body.readUInt32BE(0);
      height = body.readUInt32BE(4);
      colorType = body[9];
      channels = colorType === 0 ? 1 : colorType === 2 ? 3 : colorType === 4 ? 2 : colorType === 6 ? 4 : 0;
      requireValid(body[8] === 8 && channels && body[10] === 0 && body[11] === 0 && body[12] === 0,
        '仅支持 8 位、非交错的灰度、RGB、灰度加透明度或 RGBA PNG。');
      requireValid(width > 0 && height > 0 && width <= MAX_SIDE && height <= MAX_SIDE &&
        width * height <= MAX_PIXELS, 'PNG 尺寸过大：最多 2400 万像素且单边不超过 16384。');
    } else if (type === 'IDAT') {
      requireValid(!closedIDAT && !seenIEND, 'PNG 图像数据块顺序无效。');
      seenIDAT = true;
      parts.push(body);
    } else if (type === 'IEND') {
      requireValid(seenIDAT && length === 0 && !seenIEND, 'PNG 结束块无效。');
      seenIEND = true;
      offset = end;
      break;
    } else {
      if (seenIDAT) closedIDAT = true;
      if (type === 'tRNS') fail('不支持使用 tRNS 透明色的 PNG；请转换为 RGBA。');
      if (type === 'PLTE') {
        requireValid((colorType === 2 || colorType === 6) && length > 0 &&
          length <= 768 && length % 3 === 0 && !seenIDAT, 'PNG 调色板数据块无效。');
      } else if (type[0] === type[0].toUpperCase()) {
        fail(`不支持 PNG 关键数据块：${type}。`);
      }
    }
    offset = end;
  }
  requireValid(seenIHDR && seenIDAT && seenIEND && offset === bytes.length,
    'PNG 缺少图像数据或结束块，或结尾有多余内容。');

  if (rgba) requireValid(colorType === 6, '分层组装需要 8 位 RGBA PNG。');
  const pixels = rgba ? Buffer.alloc(width * height * 4) : null;
  const stride = width * channels;
  const expected = (stride + 1) * height;
  let raw;
  try {
    raw = inflateSync(Buffer.concat(parts), { maxOutputLength: expected + 1 });
  } catch {
    fail('PNG 压缩数据损坏或解压尺寸超出限制。');
  }
  requireValid(raw.length === expected, 'PNG 像素数据长度不符。');

  let previous = Buffer.alloc(stride);
  let row = Buffer.allocUnsafe(stride);
  let nonTransparent = 0, transparent = 0, partial = 0;
  let left = width, top = height, right = 0, bottom = 0;
  for (let y = 0; y < height; y++) {
    const start = y * (stride + 1);
    const filter = raw[start];
    requireValid(filter <= 4, 'PNG 行滤镜无效。');
    for (let i = 0; i < stride; i++) {
      const a = i >= channels ? row[i - channels] : 0;
      const b = previous[i];
      const c = i >= channels ? previous[i - channels] : 0;
      let predictor = 0;
      if (filter === 1) predictor = a;
      else if (filter === 2) predictor = b;
      else if (filter === 3) predictor = (a + b) >>> 1;
      else if (filter === 4) {
        const p = a + b - c;
        const da = Math.abs(p - a), db = Math.abs(p - b), dc = Math.abs(p - c);
        predictor = da <= db && da <= dc ? a : db <= dc ? b : c;
      }
      row[i] = (raw[start + 1 + i] + predictor) & 255;
    }
    for (let x = 0; x < width; x++) {
      const alpha = colorType === 4 || colorType === 6 ? row[x * channels + channels - 1] : 255;
      if (alpha === 0) {
        transparent++;
      } else {
        nonTransparent++;
        if (alpha < 255) partial++;
        if (x < left) left = x;
        if (y < top) top = y;
        if (x + 1 > right) right = x + 1;
        bottom = y + 1;
      }
    }
    if (pixels) pixels.set(row, y * stride);
    [previous, row] = [row, previous];
  }
  return { ...(pixels ? { rgba: pixels } : {}), width, height, nonTransparent, transparent, partial,
    bounds: nonTransparent ? [left, top, right, bottom] : null };
}
