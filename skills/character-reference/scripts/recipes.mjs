import fs from 'node:fs';
import { angles, filenames } from './build-gallery.mjs';

const read = name => JSON.parse(fs.readFileSync(new URL('../assets/prompts/' + name + '.json', import.meta.url), 'utf8'));
export const profileTemplate = read('profile');
export const observationFields = {
  style:'画风、用线、材质与明暗', face:'脸型、眼型和五官', build:'头身比、肢段与体态',
  hair:'发型、发际和主要发束', colors:'肤色、主辅色与光照偏色',
  costume:'原装轮廓、层级和连接', footwear:'原鞋与接地', asymmetry:'角色自身左右及非对称标记'
};
const choices = {features:'角色指定特征',outfit:'着装修改', footwear:'鞋履修改', flat:'平足组设计', clearance:'去遮挡差分'};
export const sets = [
  {id:'R06', name:'着装', front:'01', top:'02'},
  {id:'R07', name:'平足', front:'03B', top:'04'}
];
const viewIds = s => angles.map((_,i)=> s.id + '-0' + (i+1));
// These are release batches, independent of the drawing's direct image inputs.
const standardBatches = [
  ['01','06'], ['08','10'], ['05','07'], ['09','12'],
  ['09S','11'], ['02','03B'], ['03P','04'], ['04P']
];
export const standardIds = standardBatches.flat();
const batches = [...standardBatches, ['L01','L02'], ['L03','L04'], ['L05'],
  ['M01','M06'], ['M01H','M07'],
  ...sets.flatMap(s=>[[1,4],[5,6],[7,2],[3]].map(group=>group.map(v=>s.id+'-0'+v)))];
const sequence = batches.flat();
export const batchOf = id => batches.findIndex(group=>group.includes(id))+1;
export const routes = {
  full: null,
  standard: standardIds,
  '3d': [...standardIds,...sets.flatMap(viewIds)],
  live2d: ['05','10','12','L01','L02','L03','L04','L05'],
  layers: ['M01','M01H','M06','M07'],
  views: sets.flatMap(viewIds),
  formal: viewIds(sets[0]),
  flat: viewIds(sets[1])
};
const columns = {1:1,4:3,5:2,6:4};
const unique = values => new Set(values).size === values.length;
const text = value => typeof value === 'string' && value.trim().length > 0;
export function ensure(ok, message) {
  if (!ok) throw new Error(message);
}
export function makeCatalog() {
  const prompts = [...read('core'), ...read('layers'), ...read('views')];
  const repairs = read('repairs');
  for (const r of [...prompts,...repairs]) {
    ensure(text(r.name) && text(r.brief) && Array.isArray(r.checks) && r.checks.length >= 2 &&
      r.checks.every(text), '模板缺少名称、指令或目检项 ' + r.id);
  }
  for (const r of prompts) {
    ensure(/^[A-Z0-9-]+$/.test(r.id) && r.id !== '00' && text(r.canvas) && Array.isArray(r.refs)
      && r.refs[0] === '00' && unique(r.refs), '检查首稿输入 ' + r.id);
  }
  ensure(unique(repairs.map(r=>r.id)) && repairs.every(r => /^[a-z][a-z0-9-]*$/.test(r.id) &&
    text(r.when) && ['local','redraw'].includes(r.mode)), '返修编号、模式或适用条件错误');
  const tasks = prompts.map(r=>({...r,kind:'render'}));
  for (const set of sets) {
    for (let view=1;view<=7;view++) {
      const id = set.id + '-0' + view;
      const attrs = {set:set.id,view,filename:filenames[view-1]};
      if (view === 2 || view === 3) {
        const row = tasks.find(r => r.id === id);
        ensure(row,'缺少斜视模板 ' + id);
        Object.assign(row,attrs);
        continue;
      }
      const top = view === 7, col = columns[view];
      const from = top ? set.top : set.front;
      tasks.push({id, ...attrs,kind:'extract', canvas:'1:1',name:set.name+' · '+angles[view-1],
        refs:top ? [from,set.id+'-01'] : [from], source:from, column:col ?? null,
        brief:top ? '从 '+from+' 的垂直顶视取图，保留发旋与全部指尖。按本组正图的两指尖跨度等比排版，人物面向画面下方。'
          : '从 '+from+' 的左起第 '+col+' 列取出'+angles[view-1]+'。沿真实人物边界分离邻列，去掉图注和辅助线。按发顶与足底等比缩放、居中补白。',
        checks:['单人单视角。检查衣物、指尖、脚尖、发尾和配件均完整，没有邻图、标签、背景线或投影。',
          top ? '正图与顶图指尖跨度一致，拇指和人物朝向均向画面下方。'
            : '核对鼻尖朝向、装束、发顶、地线与本组比例。不能拉伸。']});
    }
  }
  ensure(unique(tasks.map(t=>t.id)), '图号重复');
  const byId = new Map(tasks.map(t=>[t.id,t]));
  const levels = new Map([['00',0]]);
  const visiting = new Set();
  function visit(id) {
    if (levels.has(id)) return levels.get(id);
    const row=byId.get(id);
    ensure(row,'缺少上游图 ' + id);
    ensure(!visiting.has(id),'出现循环依赖 ' + id);
    visiting.add(id);
    const n = Math.max(...row.refs.map(visit))+1;
    visiting.delete(id);
    levels.set(id,n);
    row.level=n;
    return n;
  }
  for(const row of tasks) visit(row.id);
  tasks.sort((a,b)=>a.level-b.level||a.id.localeCompare(b.id,'en'));
  return {tasks, byId, repairs};
}
export function select(catalog, route='full', only=[]) {
  ensure(Object.hasOwn(routes,route),'未知路线 '+route);
  ensure(Array.isArray(only),'only 应为图号数组');
  const ids = new Set();
  function add(id) {
    if (id === '00' || ids.has(id)) return;
    const task = catalog.byId.get(id);
    ensure(task,'没有图号 '+id);
    ids.add(id);
    task.refs.forEach(add);
  }
  (only.length ? only : routes[route] ?? catalog.tasks.map(t=>t.id)).forEach(add);
  if([...ids].some(id=>!standardIds.includes(id)))standardIds.forEach(add);
  ensure(ids.size && [...ids].every(id=>batchOf(id)>0),'任务缺少生产批次');
  return sequence.filter(id=>ids.has(id)).map(id=>{
    const task=catalog.byId.get(id);
    ensure(task.refs.every(ref=>ref==='00'||batchOf(ref)<batchOf(id)),'批次必须晚于输入图 '+id);
    return task;
  });
}

export function profileMissing(profile) {
  return Object.keys(observationFields).filter(k=>!text(profile.observations?.[k]));
}
export function ratios(m, height = Infinity) {
  const {top,chin,ankle,ground}=m;
  ensure([top,chin,ankle,ground].every(Number.isFinite) && 0<=top && top<chin && chin<ankle &&
    ankle<ground && ground<height,'请按本图像素填写从上至下的发顶、下巴、踝心和地线，越界或遮挡明显时不填。');
  const pct=distance=>Number(((chin-top)*100/distance).toFixed(1));
  return {headToFull:pct(ground-top),headToAnkle:pct(ankle-top)};
}
export function fullBody(id) {
  return ['01','03B','03P','M07'].includes(id) || /^R0[67]-0[123456]$/.test(id);
}
function layoutNote(landmarks) {
  const r=ratios(landmarks);
  const chin=(4+85*r.headToFull/100).toFixed(1);
  const heads=(100/r.headToFull).toFixed(2);
  return '先按画幅纵向位置排四个相同身高的人物。以画布顶边为 0%，发顶约在 4%，颏尖约在 '+chin+'%，鞋底或接地线约在 89%，最下方单独留给两行图注。发顶至颏尖为一个头高，全身约 '+heads+' 个头高。四个头大小完全一致，先画对头脸宽高和下巴位置，再接肩颈与躯干。不要换成默认的修长比例。鞋型改变时以同骨长为先，辅助百分比只作构图依据，不印在图里。';
}
export function validateProfile(profile, catalog) {
  ensure(profile && typeof profile.observations==='object' && profile.observations &&
    Array.isArray(profile.inferred) && profile.inferred.every(text),'角色档案需要 observations 和 inferred，推定内容逐条写入数组。');
  for(const [field, allowed] of [['observations',observationFields],['choices',choices],['notes',null]]){
    const obj=profile[field];
    ensure(obj && typeof obj==='object' && !Array.isArray(obj),'档案结构错误 '+field);
    for(const [k,v] of Object.entries(obj)) {
      ensure(typeof v==='string' && (allowed ? Object.hasOwn(allowed,k) : catalog.byId.has(k)),
        '请检查档案字段或图号 '+field+'.'+k);
    }
  }
}
function scopedDesign(id, values) {
  const keys = ['features'];
  if (['01','02','08','09','09S','10','12','M01','M06','M07','L04','L05'].includes(id) || id.startsWith('R06-')) keys.push('outfit');
  if (['01','02','09','09S','12','M01','M07'].includes(id) || id.startsWith('R06-')) keys.push('footwear');
  if (['03B','04','M07'].includes(id) || id.startsWith('R07-')) keys.push('flat');
  if (['03P','04P','M07'].includes(id)) keys.push('clearance');
  return keys.filter(k=>text(values[k])).map(k=>choices[k]+'　'+values[k].trim());
}
export function compose(task, profile, byId, repair=null) {
  if(task.kind==='extract') return null;
  const lines = ['请制作一张'+task.name+'，画幅 '+task.canvas+'。图号用于识别输入，不要把流程说明印到画面上。'];
  if(task.id==='01' && profile.landmarks)lines.push(layoutNote(profile.landmarks));
  task.refs.forEach((ref,i)=>{
    lines.push('图'+(i+1)+'（'+ref+'）'+(ref==='00'?'是唯一角色原画，决定身份、线条和上色。'+(task.refs.length>1?'其余参考只确定已定稿的结构、空间、衣装状态和构图。':'')
       : '为'+byId.get(ref).name+'。'));
  });
  lines.push('保持原画中的年龄感、画风、肤色和比例。不要把原画背景、透视或动作照搬进设定图。以角色自身区分左右，视角名称按鼻尖在画面里的朝向。对称的身体结构与单侧饰物分开校对。');
  for (const [key,label] of Object.entries(observationFields)) {
    const value = profile.observations[key];
    if (text(value)) lines.push(label+'　'+value.trim());
  }
  lines.push('上面记录的是原画特征。只按本张指定的装束、部件和姿态出图。隐藏部分沿用已确认结构，其余做最小延续，不加无依据的装饰。');
  if(profile.inferred.length) lines.push('下列为待核实的遮挡区或补绘假设。仅处理本张可见的相关部分，已确立的参考图优先。\n'+profile.inferred.map(s=>'· '+s.trim()).join('\n'));
  lines.push(task.brief);
  if(['01','03B','03P'].includes(task.id)){
    lines.push('正背两面始终水平展臂，左右肩、肘、腕在同一水平线，掌心朝地。两张纯侧面保持同一 T 姿，近臂垂直画面，指尖在肩高处朝向镜头，手掌自然短缩且掌心仍朝地，远臂被挡住，切勿垂臂或改成向前平举。');
    lines.push('采用统一制图版式。正背面各留约三分之一宽度，两个侧面平分中间区域。手指完整，画框两边各空出至少一个指节。头顶、下巴、肩、腰、膝、踝和接地线分别用细浅灰水平线对齐，线只画在人物外。每列脚下居中印两行无衬线小黑字。第一行四列分别写 FRONT VIEW、RIGHT SIDE VIEW、LEFT SIDE VIEW、BACK VIEW。另起第二行，在对应的英文正下方分别写 正视图、右视图、左视图、后视图。禁止将中英文排成一行，不写其他文字。');
  }
  if(['02','04','04P'].includes(task.id)) lines.push('只在下方留白居中标注 TOP VIEW 顶视图，两行小黑字，标签与手臂和头发轮廓分离。');
  if(profile.landmarks && fullBody(task.id)) {
    const r=ratios(profile.landmarks);
    lines.push('优先保留头身比例。原画发顶到颏尖约占发顶到踝心距离的 '+r.headToAnkle+'%，约占含鞋全高的 '+r.headToFull+'%。沿用相同头部体量和肩颈关系。换鞋时以前一比例校准，不通过加长腿或缩小头来迁就画框。仅在人物姿态可比时参考，不把数字印在图上。');
  }
  const overrides = scopedDesign(task.id,profile.choices);
  if(overrides.length) lines.push('以下定稿要求优先于原画中对应的旧款式。',...overrides);
  if(text(profile.notes[task.id])) lines.push('本图已指定的调整　'+profile.notes[task.id].trim());
  if(repair){
    if(repair.mode==='local') lines.push('最后一张输入图'+(task.refs.length+1)+'是唯一待修图。以上是正确目标，保持该图其他区域及画幅、标记、透明区和位置不变。');
    else lines.push('依据上述原画和本次列出的结构输入，按以下纠偏要求整张重画。');
    lines.push('观察到的问题　'+repair.issue,repair.brief);
  }
  return lines.join('\n\n');
}
