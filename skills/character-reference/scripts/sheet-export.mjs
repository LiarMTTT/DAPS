/** 从观察过的排版框提取单人视角。只使用 Node.js 内置模块。 */
import { crc32, deflateSync, inflateSync } from 'node:zlib';

const MAGIC = Buffer.from('89504e470d0a1a0a', 'hex');
const MAX_PIXELS = 24_000_000;
const MAX_FILE = 64 * 1024 * 1024;
const MAX_RAW = MAX_PIXELS * 4 + 16_384;
const ensure = (ok, message) => { if (!ok) throw new Error(message); };

function decode(input, sample) {
  ensure(Buffer.isBuffer(input) && input.length <= MAX_FILE && input.length >= 45 &&
    input.subarray(0, 8).equals(MAGIC), '输入应为不超过 64 MiB 的 PNG Buffer。');
  let offset = 8, width, height, channels, seenIHDR = false, seenIEND = false;
  const idat = [];
  while (offset + 12 <= input.length) {
    const length = input.readUInt32BE(offset);
    const end = offset + 12 + length;
    ensure(length <= MAX_FILE && end <= input.length, 'PNG 数据块长度无效或文件不完整。');
    const type = input.toString('ascii', offset + 4, offset + 8);
    const body = input.subarray(offset + 8, offset + 8 + length);
    ensure(crc32(input.subarray(offset + 4, offset + 8 + length)) === input.readUInt32BE(offset + 8 + length),
      'PNG 数据块校验失败：' + type);
    if (type === 'IHDR') {
      ensure(!seenIHDR && offset === 8 && length === 13, 'PNG 文件头无效。');
      seenIHDR = true;
      width = body.readUInt32BE(0); height = body.readUInt32BE(4);
      channels = body[9] === 2 ? 3 : body[9] === 6 ? 4 : 0;
      ensure(body[8] === 8 && channels && body[10] === 0 && body[11] === 0 && body[12] === 0,
        '仅支持 8 位、非交错的 RGB 或 RGBA PNG。');
      ensure(width > 0 && height > 0 && width <= 16_384 && height <= 16_384 &&
        width * height <= MAX_PIXELS, 'PNG 尺寸过大；最多 2400 万像素且单边不超过 16384。');
    } else if (type === 'IDAT') {
      ensure(seenIHDR && !seenIEND, 'PNG 数据块顺序无效。');
      idat.push(body);
    } else if (type === 'IEND') {
      ensure(length === 0, 'PNG 结束块无效。');
      seenIEND = true;
      break;
    } else if (type === 'tRNS') {
      ensure(false, '暂不支持带 tRNS 透明色的 PNG，请转为 RGBA。');
    } else if (type[0] === type[0]?.toUpperCase()) {
      ensure(false, '不支持 PNG 数据块：' + type);
    }
    offset = end;
  }
  ensure(seenIHDR && seenIEND && idat.length, 'PNG 缺少图像数据或结束块。');
  const stride = width * channels, expected = (stride + 1) * height;
  ensure(expected <= MAX_RAW, 'PNG 解压尺寸超出限制。');
  let raw;
  try { raw = inflateSync(Buffer.concat(idat), { maxOutputLength: expected + 1 }); }
  catch { throw new Error('PNG 压缩数据损坏或解压尺寸超出限制。'); }
  ensure(raw.length === expected, 'PNG 像素数据长度不符。');
  const rgb = Buffer.allocUnsafe(width * height * 3);
  let previous = Buffer.alloc(stride), row = Buffer.allocUnsafe(stride);
  let clearPixels=0, visiblePixels=0;
  for (let y = 0; y < height; y++) {
    const start = y * (stride + 1), filter = raw[start];
    ensure(filter <= 4, 'PNG 行过滤器无效。');
    for (let x = 0; x < stride; x++) {
      const a = x >= channels ? row[x - channels] : 0, b = previous[x];
      const c = x >= channels ? previous[x - channels] : 0;
      let p = 0;
      if (filter === 1) p = a;
      if (filter === 2) p = b;
      if (filter === 3) p = (a + b) >>> 1;
      if (filter === 4) {
        const q = a + b - c, da = Math.abs(q - a), db = Math.abs(q - b), dc = Math.abs(q - c);
        p = da <= db && da <= dc ? a : db <= dc ? b : c;
      }
      row[x] = (raw[start + 1 + x] + p) & 255;
    }
    for (let x = 0; x < width; x++) {
      const src = x * channels, dst = (y * width + x) * 3;
      const alpha = channels === 4 ? row[src + 3] : 255;
      if(sample)sample(x,y,alpha);
      if(alpha===0)clearPixels++;
      if(alpha>0)visiblePixels++;
      for (let k = 0; k < 3; k++) rgb[dst + k] = Math.round((row[src + k] * alpha + 255 * (255 - alpha)) / 255);
    }
    [previous, row] = [row, previous];
  }
  return { width, height, rgb, channels, clearPixels, visiblePixels };
}

// Read the original opaque pixel only. The white composite used for crops is not a swatch.
export function samplePNG(input,points){
  const selected=new Map(points.map(({x,y})=>[y*16384+x,null]));
  const {rgb,width,height}=decode(input,(x,y,a)=>{
    const key=y*16384+x;
    if(selected.has(key))selected.set(key,a);
  });
  return points.map(({x,y})=>{
    ensure(Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&x<width&&y>=0&&y<height,'取色点越界。');
    if(selected.get(y*16384+x)!==255)return null;
    const i=3*(width*y+x);
    return '#'+rgb.toString('hex',i,i+3).toUpperCase();
  });
}

function chunk(type, data) {
  const tag = Buffer.from(type, 'ascii'), out = Buffer.allocUnsafe(12 + data.length);
  out.writeUInt32BE(data.length, 0); tag.copy(out, 4); data.copy(out, 8);
  out.writeUInt32BE(crc32(out.subarray(4, 8 + data.length)), 8 + data.length);
  return out;
}
function encode(rgb, size) {
  const head = Buffer.alloc(13);
  head.writeUInt32BE(size, 0); head.writeUInt32BE(size, 4); head[8] = 8; head[9] = 2;
  const raw = Buffer.allocUnsafe((size * 3 + 1) * size);
  for (let y = 0; y < size; y++) {
    const pos = y * (size * 3 + 1);
    raw[pos] = 0;
    rgb.copy(raw, pos + 1, y * size * 3, (y + 1) * size * 3);
  }
  return Buffer.concat([MAGIC, chunk('IHDR', head), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}

function bounds(rgb, width, height, threshold = 254) {
  let x0 = width, y0 = height, x1 = 0, y1 = 0;
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const i = (y * width + x) * 3;
    if (rgb[i] < threshold || rgb[i + 1] < threshold || rgb[i + 2] < threshold) {
      x0 = Math.min(x0, x); y0 = Math.min(y0, y);
      x1 = Math.max(x1, x + 1); y1 = Math.max(y1, y + 1);
    }
  }
  return x1 > x0 ? [x0, y0, x1, y1] : null;
}

/** 已完成白底单图的非白轮廓；右下角坐标不含。 */
export function subjectBounds(buffer) {
  const { rgb, width, height } = decode(buffer);
  return bounds(rgb, width, height);
}

export function inspectPNG(buffer) {
  const {width,height,rgb,channels,clearPixels,visiblePixels}=decode(buffer);
  return {width,height,channels,clearPixels,visiblePixels,bounds:bounds(rgb,width,height)};
}

function insidePolygon(x, y, polygon) {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [xi, yi] = polygon[i], [xj, yj] = polygon[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// 只处理白纸上的近白底噪和两侧有白底的水平细线，避免用全图颜色替换误伤衣饰。
function cleanPaper(rgb,w,h,src,sourceWidth,y0) {
  const n=w*h, light=new Uint8Array(n), neutral=new Uint8Array(n);
  for(let i=0;i<n;i++){
    const a=rgb[3*i], b=rgb[3*i+1], c=rgb[3*i+2];
    const low=Math.min(a,b,c);
    if(low>=244)light[i]=1;
    else if(low>=134 && Math.max(a,b,c)-low<=52)neutral[i]=1;
  }
  // 浅色参考线可能穿过多个空白区域。要求同一行有一段足够长的连续证据。
  const band=Math.max(4,Math.min(7,Math.round(h/220)));
  const guide=new Uint8Array(h);
  // 侧视图的肩线在指尖外可能只剩几像素，用整幅母图确认同一高度的长线。
  const range=sourceWidth*3*band;
  const white=i=>src[i]>=240 && src[i+1]>=240 && src[i+2]>=240;
  for(let y=band;y<h-band;y++){
    let run=0;
    for(let x=0,i=(y+y0)*sourceWidth*3;x<sourceWidth;x++,i+=3){
      const low=Math.min(src[i],src[i+1],src[i+2]);
      run=low>=134 && low<244 && Math.max(src[i],src[i+1],src[i+2])-low<=52 &&
        white(i-range) && white(i+range)?run+1:0;
      if(run>=Math.max(16,sourceWidth*.04)){
        guide[y-1]=guide[y]=guide[y+1]=1;
        break;
      }
    }
  }
  for(let y=band;y<h-band;y++)if(guide[y]){
    for(let p=y*w;p<(y+1)*w;p++) {
      if(neutral[p] && light[p-w*band] && light[p+w*band])light[p]=2;
    }
  }
  // 只洗白从纸边能走到的背景。角色内部被轮廓包住的白色高光保留。
  const queue=new Int32Array(n);
  let count=0;
  function add(i) {
    if(light[i]) {light[i]=0;queue[count++]=i}
  }
  for(let x=0;x<w;x++){ add(x);add((h-1)*w+x) }
  for(let y=0;y<h;y++){ add(y*w);add(y*w+w-1) }
  for(let pos=0;pos<count;pos++) {
    const i=queue[pos];
    rgb[3*i]=rgb[3*i+1]=rgb[3*i+2]=255;
    if(i%w>0)add(i-1);
    if(i%w<w-1)add(i+1);
    if(i>=w)add(i-w);
    if(i<n-w)add(i+w);
  }
}

/** 排版拆图；box 与 polygon 使用源图整数坐标，所有返回边界均为右下不含。 */
export function exportView(buffer, { box, size = 1536, span, polygon, cleanup = true } = {}) {
  const { width, height, rgb } = decode(buffer);
  ensure(Array.isArray(box) && box.length === 4 && box.every(Number.isInteger) &&
    box[0] >= 0 && box[1] >= 0 && box[2] <= width && box[3] <= height &&
    box[2] > box[0] && box[3] > box[1], 'box 应为图内非空整数矩形 [左, 上, 右, 下]，右下不含。');
  ensure(Number.isInteger(size) && size >= 1 && size <= 4096, 'size 应为 1 至 4096 的整数。');
  ensure(span === undefined || Number.isInteger(span) && span > 0 && span <= size,
    'span 应为不超过 size 的正整数目标宽度。');
  ensure(polygon === undefined || Array.isArray(polygon) && polygon.length >= 3 &&
    polygon.every(p => Array.isArray(p) && p.length === 2 && p.every(Number.isInteger) &&
      p[0] >= 0 && p[0] <= width && p[1] >= 0 && p[1] <= height),
    'polygon 应为源图坐标的至少三个整数顶点。');
  const [bx0, by0, bx1, by1] = box, w = bx1 - bx0, h = by1 - by0;
  const crop = Buffer.alloc(w * h * 3, 255);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (polygon && !insidePolygon(bx0 + x + .5, by0 + y + .5, polygon)) continue;
    rgb.copy(crop, (y * w + x) * 3, ((by0 + y) * width + bx0 + x) * 3,
      ((by0 + y) * width + bx0 + x) * 3 + 3);
  }
  if (cleanup) cleanPaper(crop,w,h,rgb,width,by0);
  const local = bounds(crop, w, h);
  ensure(local, '选定区域没有可见人物；请检查 box、polygon 或源图。');
  const sourceBounds = [local[0] + bx0, local[1] + by0, local[2] + bx0, local[3] + by0];
  const sw = local[2] - local[0], sh = local[3] - local[1];
  const scale = span === undefined ? size * 11 / 12 / sh : span / sw;
  const dw = Math.max(1, Math.round(sw * scale)), dh = Math.max(1, Math.round(sh * scale));
  ensure(dw <= size && dh <= size, span === undefined
    ? '人物等高缩放后超出画布宽度；请检查单人框或改用更宽画布，不能裁脚或压扁人物。'
    : '顶视图按 span 缩放后超出画布高度；请减小 span 或检查单人框。');
  const out = Buffer.alloc(size * size * 3, 255);
  const left = Math.floor((size - dw) / 2), top = Math.floor((size - dh) / 2);
  for (let y = 0; y < dh; y++) for (let x = 0; x < dw; x++) {
    const fx = (x + .5) / scale - .5 + local[0], fy = (y + .5) / scale - .5 + local[1];
    const x0 = Math.floor(fx), y0 = Math.floor(fy), ax = fx - x0, ay = fy - y0;
    const dst = ((top + y) * size + left + x) * 3;
    for (let k = 0; k < 3; k++) {
      const sample = (sx, sy) => sx < local[0] || sx >= local[2] || sy < local[1] || sy >= local[3]
        ? 255 : crop[(sy * w + sx) * 3 + k];
      const upper = sample(x0, y0) * (1 - ax) + sample(x0 + 1, y0) * ax;
      const lower = sample(x0, y0 + 1) * (1 - ax) + sample(x0 + 1, y0 + 1) * ax;
      out[dst + k] = Math.round(upper * (1 - ay) + lower * ay);
    }
  }
  return { png: encode(out, size), bounds: bounds(out, size, size), sourceBounds };
}
