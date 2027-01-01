const slider = document.querySelector('.compare input');
function compare() {
  slider.parentElement.querySelector('.tag').hidden = slider.value < 31;
  slider.parentElement.querySelector('.right').hidden = slider.value > 69;
  slider.parentElement.style.setProperty('--split', slider.value + '%');
}
slider.addEventListener('input', compare);
compare();

const slides = [
  ['lighting.jpg', '夏菲 · 三种光向', '正面主光、侧光和逆光下的夏菲'],
  ['character-hair-front.png', '桐敷沙子 · 发型建模', '正面设定图与 Blender 发型模型并排展示'],
  ['mesh.png', '网格检查 · 腰饰与包边', 'Tripo 与混元的贴图定位和网格交线对比'],
  ['expression.png', 'Live2D · 表情试作', '包括单眨、笑闭与张口的六组表情'],
  ['library.png', '离线知识库 · 工序检索', '按阶段、关键词和专项检索操作卡与测试方案']
];
let current = 0;
const frame = document.querySelector('.screen');
const image = frame.querySelector('img');
const meter = document.querySelector('.caption svg');
const [, fill, shine] = meter.children;
function updateMeter() {
  const fraction = (current + 1) / slides.length;
  const width = 453.74 * fraction;
  const scale = width / 115.17;
  const slope = -21 / 443;
  for (const layer of [fill, shine]) {
    const x = layer === fill ? 4.83 : 10;
    const y = 95;
    layer.setAttribute('transform', 'matrix(' + [scale, slope * (scale - 1), 0, 1, x, y].join(' ') + ')');
  }
}
updateMeter();

function move(step) {
  current = (current + step + slides.length) % slides.length;
  const [file, title, description] = slides[current];
  frame.href = image.src = file;
  image.alt = description;
  document.querySelector('figcaption b').textContent = title;
  document.querySelector('#count').textContent = [current + 1, slides.length]
    .map(n => String(n).padStart(2, '0')).join(' / ');
  updateMeter();
  renderCase();
}
document.querySelectorAll('figcaption button').forEach((button, i) => {
  button.addEventListener('click', () => move(i ? 1 : -1));
});

let start;
frame.addEventListener('touchstart', event => {
  start = event.touches.length === 1 ? event.touches[0] : null;
}, { passive: true });
frame.addEventListener('touchcancel', () => { start = null; });
frame.addEventListener('touchend', event => {
  if (!start) return;
  const dx = event.changedTouches[0].clientX - start.clientX;
  const dy = event.changedTouches[0].clientY - start.clientY;
  start = null;
  if (Math.abs(dx) > 40 && Math.abs(dx) > 1.5 * Math.abs(dy)) {
    event.preventDefault();
    move(dx < 0 ? 1 : -1);
  }
}, { passive: false });

const tasks = [
  ['制作规划','daps','我有一张正面立绘，想做半身角色。请列出制作顺序和缺少的视图。'],
  ['角色设定','character-reference','从立绘整理头部六视图。标出无法从正面确定的后发和耳饰结构。'],
  ['角色建模','character-modeling','对照正背面设定拆分刘海、鬓发和后发，先检查大轮廓。'],
  ['网格评估','daps-mesh-assessment','评估腰饰和包边的网格，区分能沿用的部分和需要重建的部分。'],
  ['素体拟合','daps-base-mesh-fitting','保持表情和骨架不变，对比素体与目标角色的下颌和眼线。'],
  ['通用建模','daps-general-modeling','用基础形体搭出耳机，先确认正面和侧面比例。'],
  ['拓扑优化','daps-topology-optimization','检查肩部布线，给出抬臂变形需要的四边面走向。'],
  ['网格纠错','daps-mesh-repair','扫描交穿和断边，先区分设计开口和意外破洞。'],
  ['UV 与纹理','daps-uv-texture','袖口图案在屈肘时拉伸。请区分几何变形与纹理滑移。'],
  ['技术美术','daps-technical-art','固定机位，对比正面光、侧光和逆光，检查暗部眼神与发丝高光。'],
  ['骨骼蒙皮','daps-rigging','抬手时袖口跟着胸口移动，请检查袖子和躯干的跨层权重。'],
  ['角色控件','daps-character-controls','切换 IK/FK 时手腕跳变。请只读检查切换前后的手腕、肘部和极向，核对能否复位。'],
  ['三维动作','daps-animation','迁移动作后手腕够不到道具，请按臂长检查接触点。'],
  ['物理调试','daps-physics-tuning','转头时发尾穿过衣领。保持动骨全开，逐链检查碰撞、骨骼回写和急停后的回稳。'],
  ['Live2D','daps-live2d','检查单眨、闭眼和张口之间的中间关键形，找出穿帮的帧。']
];
const studies = [
  ['材质试光',9,'换个光向，眼神还在吗？','保持同一个正面机位，依次切换主光、侧光和逆光。先看阴影里的眼睛，再检查耳机与发丝的高光有没有连成一片。'],
  ['发型建模',2,'先看轮廓，再分发束','对照桐敷沙子的设定图和 Blender 模型，沿着额头检查刘海的落点，再看两侧发束有没有改变脸型。'],
  ['网格评估',3,'哪些细节值得保留？','先借贴图找到腰饰与包边，再隔离网格看交线。把需要重建的结构标出来，保留可用的部分。'],
  ['表情试作',14,'闭眼时，眉眼怎么动？','对照单眨、笑闭和张口的六组试作。放大检查眼皮与嘴角，再回到参数中间值复查。Live2D 分支仍在试验中。'],
  ['离线知识库',0,'从问题找到操作卡','遇到袖口纹样变形，可以从 UV 与纹理开始查。沿着操作卡查看检查方法、参数和出处，查阅时无需启动 Blender。']
];
const get = id => document.getElementById(id);
const docs = id => 'https://github.com/LiarMTTT/DAPS/blob/v1.4.0/skills/' + id + '/SKILL.md';
function addChoice(parent, label, action) {
  const button = document.createElement('button');
  button.textContent = label;
  button.addEventListener('click', action);
  parent.append(button);
  return button;
}
function select(buttons, index) {
  buttons.forEach((button, i) => button.setAttribute('aria-pressed', i === index));
}
function chooseTask(index) {
  select(skills, index);
  const [name, key, prompt] = tasks[index];
  get('manual').href = docs(key);
  const lessons = get('control-links');
  if (lessons) lessons.hidden = key !== 'daps-character-controls';
  get('manual').textContent = name + ' ↗';
  get('prompt').textContent = '$daps ' + name + '，' + prompt;
  get('copy').textContent = '复制提问 ⧉';
}
const skills = tasks.map(([label], i) => addChoice(get('choices'), label, () => chooseTask(i)));
const guide = document.createElement('a');
guide.href = 'https://github.com/LiarMTTT/DAPS/blob/v1.4.0/README.md#按任务选-skill';
guide.textContent = '完整指南 ↗';
get('choices').append(guide);
document.querySelector('.try').addEventListener('click', () => chooseTask(studies[current][1]));
const tabs = studies.map(([label], i) => {
  const button = addChoice(document.querySelector('.selector'), label, () => move(i - current));
  button.style.setProperty('--thumb', 'url(' + slides[i][0] + ')');
  button.dataset.index = '0' + (i + 1);
  return button;
});
function renderCase() {
  select(tabs, current);
  const [, task, question, answer] = studies[current];
  get('question').textContent = question;
  get('answer').textContent = answer;
  get('category').textContent = tasks[task][1].toUpperCase();
  get('doc').href = docs(tasks[task][1]);
  chooseTask(task);
}
renderCase();
get('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(get('prompt').textContent);
    get('copy').textContent = '已复制 ✓';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(get('prompt'));
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
    get('copy').textContent = '已选中，请手动复制';
  }
});
