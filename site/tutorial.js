(() => {
  'use strict';
  const $ = (sel, el=document) => el.querySelector(sel);
  const $$ = (sel, el=document) => Array.from(el.querySelectorAll(sel));
  const icon = id => '<svg class="ico" aria-hidden="true"><use href="#i-'+id+'"/></svg>';
  const tag = (name, cls, content) => {
    const el = document.createElement(name);
    if (cls) el.className = cls;
    if (content) el.textContent = content;
    return el;
  };
  const button = (cls, label, action) => {
    const b = tag('button',cls,label);
    b.addEventListener('click',action);
    return b;
  };
  const two = n => String(n).padStart(2,'0');
  const root = 'https://github.com/LiarMTTT/DAPS/blob/v1.4.0/';
  const groups = window.dapsLessons;
  const controlGuide=window.dapsControlGuide;
  const lessonCount=groups.reduce((sum,chapter)=>sum+chapter.lessons.length,0);
  const controlsId='daps-character-controls';
  // Read-only bus plans, checked against the 1.1.0 source tree.
  const plans = {
    'start-1':['project-scope','DAPS · 数字艺术生产管线'],
    'start-4':['reference','Character Reference Sheets · 角色设定集'],
    'start-5':['character-start --start image','Character Modeling · 角色建模'],
    'start-6':['pick','DAPS · 数字艺术生产管线'],
    'shape-1':['assess','Mesh Assessment · 网格体评估'],
    'shape-2':['base-fit --fit-target head','Base Mesh Fitting · 素体拟合'],
    'shape-3':['base-fit --fit-target body','Base Mesh Fitting · 素体拟合'],
    'shape-4':['model','Character Modeling · 角色建模'],
    'shape-5':['hair-model','Character Modeling · 角色建模'],
    'shape-6':['mesh','General Modeling · 通用建模'],
    'finish-1':['topology-plan','Retopology · 拓扑优化'],
    'finish-2':['mesh-check','Mesh Repair · 网格纠错'],
    'finish-3':['unwrap','UV & Textures · UV 与纹理'],
    'finish-4':['verify','UV & Textures · UV 与纹理'],
    'finish-5':['ta','Technical Art · 技术美术'],
    'finish-6':['delivery-review','DAPS · 数字艺术生产管线'],
    'motion-1':['rig','Rigging & Skinning · 骨骼与蒙皮'],
    'motion-2':['rig-check','Rigging & Skinning · 骨骼与蒙皮'],
    'motion-3':['character-review','Character Modeling · 角色建模'],
    'motion-4':['retarget','3D Animation · 三维动作'],
    'motion-5':['physics','Physics Tuning · 物理调试'],
    'motion-6':['live2d','Live2D · 二维角色制作']
  };
  const labels = [
    ['入门与设定','QUICK START','#ffd494','#c17822'],
    ['角色建模','MODELING','#a6e2d0','#35967c'],
    ['网格与材质','SURFACING','#ffb4a2','#d86954'],
    ['绑定与动作','MOTION','#c2cbff','#6e7eca'],
    ['三维基础','BASICS','#ffe98f','#b59219'],
    ['Poly 多边形','POLYGON','#d6c4ff','#9075ce'],
    ['SubD 细分','SUBDIVISION','#a9dcff','#398bca'],
    ['NURBS 曲面','SPLINES','#94e4cf','#239c86'],
    ['角色控件','CONTROLS','#a3e8dd','#208875'],
    ['表演与变形','POSING','#ffcf9a','#c47727']
  ];
  const manual = {
    start:['skills/daps/SKILL.md','README.md#插件安装','README.md#知识库与制作台','character-reference#register','character-modeling#camera','skills/daps/references/blender.md'],
    shape:['daps-mesh-assessment#accept','daps-base-mesh-fitting#face','daps-base-mesh-fitting#stature','character-modeling#mouth','character-modeling#strand','daps-general-modeling#block'],
    finish:['daps-topology-optimization#flow','daps-mesh-repair#scan','daps-uv-texture#seam','daps-uv-texture#verify','daps-technical-art#same','character-modeling#roundtrip'],
    motion:['daps-rigging#center','daps-rigging#layer','character-modeling#expression','daps-animation#reach','daps-physics-tuning#isolate','daps-live2d#runtime']
  };
  const skills = {
    start:['DAPS','DAPS','DAPS','角色设定集','角色建模','DAPS'],
    shape:['网格体评估','素体拟合','素体拟合','角色建模','角色建模','通用建模'],
    finish:['拓扑优化','网格纠错','UV 与纹理','UV 与纹理','技术美术','角色建模'],
    motion:['骨骼与蒙皮','骨骼与蒙皮','角色建模','三维动作','物理调试','Live2D']
  };
  const pics = {
    'start-3':['library.png','离线知识库 · 从问题定位工序'],
    'shape-5':['character-hair-front.png','发型建模 · 正面设定与 Blender 模型'],
    'finish-2':['mesh.png','网格检查 · 腰饰与包边'],
    'finish-5':['lighting.jpg','同一个角色在三种光向下的表现'],
    'motion-6':['expression.png','Live2D · 眨眼、闭眼与张口试作']
  };
  const links = {
    ...Object.fromEntries(Object.entries(controlGuide.readings).map(([id,key])=>[id,controlGuide.sources[key]])),
    basics:['Blender · 网格结构','https://docs.blender.org/manual/zh-hans/latest/modeling/meshes/structure.html'],
    poly:['Blender · 网格建模','https://docs.blender.org/manual/zh-hans/latest/modeling/meshes/index.html'],
    subd:['Wolfram MathWorld · Catmull–Clark','https://mathworld.wolfram.com/Catmull-ClarkSubdivision.html'],
    nurbs:['McNeel · NURBS 几何','https://developer.rhino3d.com/guides/opennurbs/nurbs-geometry-overview/'],
    'nurbs-2':['Michigan Tech · 节点与连续性','https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/B-spline/bspline-curve-prop.html'],
    'nurbs-3':['Michigan Tech · 有理圆弧','https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/NURBS/RB-circles.html'],
    'nurbs-4':['McNeel · 参数曲线与曲面','https://developer.rhino3d.com/guides/general/essential-mathematics/parametric-curves-surfaces/'],
    'nurbs-5':['Rhino · 几何连续性','https://docs.mcneel.com/rhino/mac/help/zh-cn/popup_moreinformation/continuity_descriptions.htm'],
    'nurbs-6':['Rhino · 曲面转网格','https://docs.mcneel.com/rhino/7mac/help/en-us/commands/mesh.htm']
  };
  const clients = [
    ['Codex','codex','$daps'],['Claude Code','claude','/daps:daps'],
    ['Antigravity','agy','/daps'],['DSH','dsh','使用 daps Skill']
  ];
  const hub = { id:'overview',title:'角色制作与建模',tone:'#ffed39',line:'#948116',num:'DAPS',
    intro:'第一次用 DAPS，从「入门与设定」开始。有模型要修改，先做网格体评估。学角色建模，先从三维基础入门，再重点练 Poly 和 SubD。对工业建模和产品设计感兴趣，可以继续看 NURBS。要让角色摆姿、持物或说话，打开「角色控件」和「表演与变形」。' };
  const nodes = new Map([[hub.id,hub]]);
  groups.forEach((group,i) => {
    [group.title,group.en,group.tone,group.line] = labels[i];
    group.num = two(i+1);
    group.mode = i<4 ? 'daps' : 'model';
    group.practice = window.dapsPractice.find(c=>c.id===group.id);
    nodes.set(group.id,group);
    group.children = group.lessons.map(([title,intro,exercise,check,prompt],j) => {
      const id = group.id+'-'+(j+1);
      const item = {id,title,intro,exercise,check,prompt,parent:group,num:group.num+'.'+two(j+1),tone:group.tone,line:group.line,mode:group.mode};
      if (manual[group.id]) {
        const file = manual[group.id][j];
        item.skill = skills[group.id][j];
        item.link = [item.skill+' · 操作指南',root+(file.includes('.md')?file:'skills/'+file.replace('#','/references/techniques.md#'))];
      } else item.link = links[id] || links[group.id];
      if(window.dapsStudy[id])item.study=window.dapsStudy[id];
      nodes.set(id,item);
      return item;
    });
  });
  hub.children = groups;
  // Cross-references let either route lead into the other.
  const related = {
    start:['basics-6','start-3','finish-3','basics-3','basics-3','finish-2'],
    shape:['basics-5','motion-3','motion-2','poly-3','subd-1','poly-2'],
    finish:['poly-5','poly-6','finish-4','subd-6','basics-4','motion-4'],
    motion:['controls-3','controls-4','posing-3','controls-6','posing-5','start-4'],
    controls:['controls-4','controls-1','motion-1','controls-5','posing-2','motion-4'],
    posing:['posing-2','controls-5','motion-3','posing-3','motion-5','motion-2'],
    basics:['shape-1','shape-6','start-5','finish-5','finish-6','shape-6'],
    poly:['shape-4','shape-6','finish-1','finish-2','motion-2','finish-5'],
    subd:['shape-5','finish-1','shape-6','finish-6','finish-5','finish-4'],
    nurbs:['basics-6','nurbs-5','shape-6','shape-6','finish-5','finish-1']
  };
  const workspace = $('#workspace'), canvas = $('#canvas'), map = $('#map'), wires = $('#wires');
  const preview = $('#preview'), shelf = $('#shelf'), saved = $('#saved'), pins = $('#pins');
  const query = $('#query'), results = $('#results');
  let noticeTimer;
  function notify(message) {
    $('#notice').textContent = message;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(()=>$('#notice').textContent='',2400);
  }
  const key = 'daps.learning.v1.';
  function read(name) {
    try { return JSON.parse(localStorage.getItem(key+name)); } catch { return null; }
  }
  function persist(name,value) {
    try { localStorage.setItem(key+name,JSON.stringify(value)); }
    catch { notify('浏览器未开放存储，本次阅读期间有效'); }
  }
  function setFrom(name, valid) {
    const ids = read(name);
    return new Set(Array.isArray(ids)?ids.filter(valid):[]);
  }
  const pinned = setFrom('pins',id=>nodes.has(id)||Object.hasOwn(window.dapsTaskData.tasks,id)||
    window.dapsPcmeData.guide.lessons.some(l=>id==='pcme-'+l.id));
  const done = setFrom('done',id=>nodes.get(id)?.parent);
  let client = clients.find(c=>c[1]===read('client')) || clients[0];
  let mode = 'all', compact = false, lastWidth, lastHeight, taskMap, course, pcme;
  const reader=$('#reader');
  const sandbox=$('#pcme-reader');
  const workflow=$('#workflow');
  const opened = new Set();
  let shown, locked = false, hideTimer, hoverTimer, drag, restoringFocus = false;
  let view = {x:0,y:0,z:1}, artW,artH;
  function color(el,n) {
    el.style.setProperty('--tone',n.tone);
    el.style.setProperty('--line',n.line);
  }

  // The graph and the pinned articles share the same lesson IDs.
  function sync() {
    taskMap?.sync(shown,pinned);
    course?.sync();
    pcme?.sync();
    for (const n of nodes.values()) {
      if(n.pcme)continue;
      n.el.classList.toggle('pinned',pinned.has(n.id));
      n.el.classList.toggle('done',done.has(n.id));
      n.el.classList.toggle('active',shown===n);
      n.el.setAttribute('aria-expanded',String(shown===n || (compact && opened.has(n.id))));
    }
    $('b',pins).textContent = pinned.size;
    pins.setAttribute('aria-expanded',String(!shelf.hidden));
    $('.progress progress').max=lessonCount;
    $('.progress progress').value=done.size;
    $('.progress output').textContent=done.size+' / '+lessonCount;
    for (const card of $$('article[data-id]')) {
      const id=card.dataset.id;
      const pin=$('.pin',card), marked=$('.mark',card);
      pin.setAttribute('aria-pressed',String(pinned.has(id)));
      pin.title = pinned.has(id)?'取消固定':'固定详情';
      pin.setAttribute('aria-label',pin.title);
      pin.innerHTML=icon('pin')+'<span>'+pin.title+'</span>';
      if (marked) {
        marked.setAttribute('aria-pressed',String(done.has(id)));
        marked.innerHTML=icon('check')+(done.has(id)?'已学完':'标为学完');
      }
    }
  }
  function laterHide() {
    clearTimeout(hoverTimer);
    clearTimeout(hideTimer);
    if (!locked) hideTimer=setTimeout(()=>{ if(!locked) closePreview(); },300);
  }
  function hold() {
    clearTimeout(hoverTimer);
    clearTimeout(hideTimer);
  }
  function bindTask(n,frame,paused){
    frame.addEventListener('pointerenter',e=>{
      if(e.pointerType!=='mouse'||paused()||!results.hidden||workspace.clientWidth<650) return;
      hold();
      hoverTimer=setTimeout(()=>{ if (shown!==n) display(n,false); },locked?275:155);
    });
    frame.addEventListener('pointerleave',laterHide);
    n.el.addEventListener('focus',()=>{
      if(!restoringFocus && n.el.matches(':focus-visible') && !compact)display(n,false);
    });
    n.el.addEventListener('keydown',e=>{
      if(e.key==='Enter'||e.key===' '){
        e.preventDefault();
        display(n,true);
        $('.pin',preview).focus();
      }
    });
  }
  for (const n of nodes.values()) {
    const el = n.el = button('node '+(n===hub?'hub':n.parent?'leaf':'branch'),'',()=>{
      if (compact && n!==hub && !n.parent) {
        if (opened.has(n.id)) opened.delete(n.id); else opened.add(n.id);
        layout();
        if (opened.has(n.id)) el.scrollIntoView({block:'nearest'});
        return;
      }
      if (shown===n && locked) closePreview();
      else display(n,true);
    });
    color(el,n);
    el.dataset.id = n.id;
    el.setAttribute('aria-label',n.title);
    el.setAttribute('aria-controls','preview');
    if (n===hub) el.innerHTML = window.mapEngraving+'<span class="badge"><strong>DAPS</strong><span>角色制作与建模</span></span>';
    else if (!n.parent) el.innerHTML=window.branchIcon(n.id)+'<span class="branch-label"><small>'+n.num+' / '+n.en+'</small><b>'+n.title+'</b></span><span class="expand">+</span>';
    else el.append(tag('span','leaf-title',n.title));
    const state=tag('span','state');
    state.innerHTML=icon('pin')+icon('check');
    el.append(state);
    el.addEventListener('pointerenter',e=>{
      if(e.pointerType!=='mouse'||drag||!results.hidden||compact&&workspace.clientWidth<650) return;
      hold();
      hoverTimer=setTimeout(()=>{ if (shown!==n) display(n,false); },locked?265:150);
    });
    el.addEventListener('pointerleave',laterHide);
    el.addEventListener('focus',()=>{
      if(!restoringFocus && el.matches(':focus-visible') && !compact && !drag) {
        reveal(el);
        display(n,false);
      }
    });
    el.addEventListener('keydown',e=>{
      if (e.key==='Enter' || e.key===' ') {
        if (compact && n!==hub && !n.parent) return;
        e.preventDefault();
        display(n,true);
        $('.pin',preview).focus();
      }
    });
    map.append(el);
    if(n!==hub && !n.parent){
      n.mobileIntro=button('jump mobile-intro','本章导读'+(links[n.id]&&n.id!=='basics'?'与互动图解':''),()=>display(n,true));
      map.append(n.mobileIntro);
    }
  }
  function transform() {
    map.style.transform='translate('+view.x+'px,'+view.y+'px) scale('+view.z+')';
    $('#percent').textContent=Math.round(view.z*100)+'%';
    $('#minus').disabled=view.z<=.55;
    $('#plus').disabled=view.z>=2.4;
  }
  function resetView() {
    view={x:0,y:0,z:1};
    transform();
  }
  function reveal(el) {
    if(compact) { el.scrollIntoView({block:'nearest'}); return; }
    const b=canvas.getBoundingClientRect(),r=el.getBoundingClientRect();
    if(r.left<b.left||r.right>b.right||r.top<b.top||r.bottom>b.bottom) {
      view.x+=b.left+(b.width-r.width)/2-r.left;
      view.y+=b.top+(b.height-r.height)/2-r.top;
      transform();
    }
  }
  function layout() {
    if(!reader.hidden||!sandbox.hidden){sync();return;}
    const w=workspace.clientWidth, h=workspace.clientHeight;
    if (!w || !h) return;
    if(!workflow.hidden) {
      compact=w<780||h<500;
      workspace.classList.toggle('compact',compact);
      workspace.classList.remove('split-tree');
      taskMap?.resize();
      sync();
      if(shown)locate(shown);
      return;
    }
    compact=w<856 || h<552 || (matchMedia('(pointer:coarse)').matches && w<1180);
    workspace.classList.toggle('compact',compact);
    workspace.classList.toggle('split-tree',compact && w>=650 && matchMedia('(pointer:fine)').matches);
    const selected=groups.filter(g=>mode==='all'||g.mode===mode);
    wires.replaceChildren();
    const paths=[];
    artW=canvas.clientWidth;
    artH=canvas.clientHeight;
    const cx=artW/2,cy=artH/2;
    const u=Math.min(1.15,Math.max(.82,Math.min(artW/1280,artH/660)));
    map.style.setProperty('--u',u);
    const place=(n,x,y)=>{
      n.el.style.left=x+'px';
      n.el.style.top=y+'px';
    };
    place(hub,cx,cy);
    const sideCount=selected.length/2;
    const row=Math.min(artH/sideCount,sideCount===2?365:242);
    const span=Math.min(artW*.231,370,artW/2-245*u-40);
    const branchW=202*u;
    const leafGap=Math.min((row-13)/6,sideCount===2?45:33);
    map.style.setProperty('--gap',leafGap+'px');
    for (const g of groups) {
      const pos=selected.indexOf(g);
      const visible=pos>=0;
      g.el.hidden=!visible;
      const expanded=opened.has(g.id);
      g.el.classList.toggle('expanded',expanded);
      $('.expand',g.el).textContent=expanded?'−':'+';
      g.mobileIntro.hidden=!(visible&&compact&&expanded);
      for(const n of g.children) n.el.hidden=!visible||(compact&&!expanded);
      if(!visible||compact) continue;
      const dir=pos<sideCount?-1:1;
      const gy=cy+(pos%sideCount-(sideCount-1)/2)*row;
      const gx=cx+dir*span;
      place(g,gx,gy);
      const start=cx+dir*70*u, end=gx-dir*branchW/2;
      const dy=cy+(gy-cy)*.12;
      const mid=(end-start)*.52;
      paths.push('<path d="M'+start+' '+dy+' C'+(start+mid)+' '+dy+' '+(end-mid)+' '+gy+' '+end+' '+gy+'" stroke="'+g.line+'" stroke-width="'+(3.6*u)+'"/>');
      const from=gx+dir*branchW/2;
      const fork=Math.max(26,Math.min(artW*.052,98,artW/2-span-branchW/2-169*u));
      g.children.forEach((n,j)=>{
        const y=gy+(j-2.5)*leafGap,x=from+dir*fork;
        n.el.classList.toggle('left',dir===-1);
        place(n,x,y);
        const bend=fork*dir*.6;
        paths.push('<path d="M'+from+' '+gy+' C'+(from+bend)+' '+gy+' '+(x-bend)+' '+y+' '+x+' '+y+'" stroke="'+g.line+'" opacity=".8" stroke-width="1.45"/>');
      });
    }
    wires.innerHTML=paths.join('');
    if (!compact) canvas.scrollTop=0;
    resetView();
    if (shown) locate(shown);
    sync();
  }
  function setMode(next) {
    closePreview();
    mode=next;
    for (const tab of $$('[data-mode]')) tab.setAttribute('aria-pressed',String(tab.dataset.mode===mode));
    canvas.scrollTop=0;
    layout();
  }
  $$('[data-mode]').forEach(tab=>tab.addEventListener('click',()=>setMode(tab.dataset.mode)));
  new ResizeObserver(()=>{
    if (lastWidth===workspace.clientWidth && lastHeight===workspace.clientHeight) return;
    lastWidth=workspace.clientWidth; lastHeight=workspace.clientHeight;
    layout();
  }).observe(workspace);
  function zoom(ratio,x=artW/2,y=artH/2) {
    if (compact) return;
    closePreview();
    const z=Math.max(.55,Math.min(2.4,view.z*ratio));
    view={x:x-(x-view.x)*z/view.z,y:y-(y-view.y)*z/view.z,z};
    transform();
  }
  $('#plus').onclick=()=>zoom(1.16);
  $('#minus').onclick=()=>zoom(1/1.16);
  $('#fit').onclick=$('#percent').onclick=()=>{ closePreview(); resetView(); };
  canvas.addEventListener('wheel',e=>{
    if (e.ctrlKey||e.metaKey||compact) return;
    e.preventDefault();
    const r=canvas.getBoundingClientRect();
    zoom(Math.exp(-Math.max(-160,Math.min(160,e.deltaY))*.0013),e.clientX-r.left,e.clientY-r.top);
  },{passive:false});
  canvas.addEventListener('pointerdown',e=>{
    if (e.target.closest('button')||e.button!==0) return;
    closePreview();
    if (compact) return;
    canvas.setPointerCapture(e.pointerId);
    drag={dx:e.clientX-view.x,dy:e.clientY-view.y};
    canvas.classList.add('dragging');
  });
  canvas.addEventListener('pointermove',e=>{
    if (!drag) return;
    view.x=Math.max(-artW*view.z+80,Math.min(artW-80,e.clientX-drag.dx));
    view.y=Math.max(-artH*view.z+80,Math.min(artH-80,e.clientY-drag.dy));
    transform();
  });
  canvas.addEventListener('lostpointercapture',()=>{
    drag=null;
    canvas.classList.remove('dragging');
  });

  function external(label,url) {
    const a=tag('a','external',label+' ');
    a.href=url;
    a.target='_blank';
    a.rel='noopener noreferrer';
    a.insertAdjacentHTML('beforeend',icon('ext'));
    return a;
  }
  function section(body,title,text) {
    body.append(tag('h4','',title),tag('p','',text));
  }
  async function copy(el,b) {
    const text=el.textContent;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const sel=window.getSelection();
      sel.removeAllRanges();
      sel.selectAllChildren(el);
      let ok=false;
      try{ok=document.execCommand('copy');}catch{}
      if(!ok) { notify('内容已选中，请手动复制'); return; }
      sel.removeAllRanges();
    }
    const label=b.dataset.label||b.innerHTML;
    b.dataset.label=label;
    clearTimeout(b.copyTimer);
    b.textContent='已复制';
    b.copyTimer=setTimeout(()=>{b.innerHTML=label;},1350);
    return true;
  }
  function codeBox(body,title,value,kind='') {
    const box=tag('div','codebox');
    const text=tag('code',kind,value);
    const b=button('copy','一键复制',()=>copy(text,b));
    b.setAttribute('aria-label','一键复制'+title);
    b.insertAdjacentHTML('afterbegin',icon('copy'));
    box.append(tag('b','',title),b,text);
    body.append(box);
    return box;
  }
  function clientPicker(body,item) {
    const label=tag('label','client','AI 客户端');
    const select=tag('select');
    for(const c of clients) select.add(new Option(c[0],c[1]));
    select.value=client[1];
    select.addEventListener('change',()=>{
      client=clients.find(c=>c[1]===select.value);
      persist('client',client[1]);
      updateClient();
      if(item)locate(item);
    });
    label.append(select);
    body.append(label);
  }
  const install=()=>client[1]==='dsh'?'python -I -B scripts/install-dsh.py "<项目根目录>"':'python -I -B scripts/install.py '+client[1];
  const uniqueSkills=item=>item.work.filter((s,i,list)=>i===list.findIndex(a=>a.id===s.id));
  const forTA=t=>t.phase==='tech'||t.id==='P10';
  const specFields=[
    ['最终用途','保留当前工程','Blender 静帧出图','Blender 动画序列','Unity / VRChat','其他实时引擎'],
    ['画面重点','按现有参考','保留脸部与发丝分色','强化衣料与金属差异','近景材质细节','还原原平台观感'],
    ['输出画幅','沿用原规格','横向 1920 × 1080','竖向 1080 × 1920','方图 2048 × 2048','横向 3840 × 2160'],
    ['测试条件','按实际可用条件','有目标端和动作','只有静态模型','目前无法进入目标端']
  ];
  let pickedSpec=specFields.map(()=>0);
  function specHint() {
    const rows=specFields.flatMap(([label,...options],i)=>pickedSpec[i]?[label+'选用「'+options[pickedSpec[i]]+'」']:[]);
    if(!rows.length)return '';
    const requirements=['','锁定相机、渲染器、采样、降噪、曝光和色彩变换。','记录帧率与帧段，复播检查透明、阴影和高光是否闪烁。','核对工程当前渲染管线、着色器版本、预制体覆盖、透明排序、切线和贴图打包约定。','先确认引擎版本和着色器输入，再核对法线、透明、粗糙度与色彩。'];
    return rows.join('，')+'。'+requirements[pickedSpec[0]]+(pickedSpec[3]>1?'不能实际复核的项目标为未测。':'')+'\n';
  }
  function specEditor(){
    const panel=tag('details','project ta-profile');
    panel.append(tag('summary','',pickedSpec.some(Boolean)?'渲染与校准要求 · 已加入指令':'选填渲染与校准要求'));
    for(const [i,[name,...options]] of specFields.entries()){
      const label=tag('label','target-row',name),select=tag('select');
      for(const [j,option] of options.entries())select.add(new Option(option,String(j)));
      select.dataset.spec=i;
      select.value=String(pickedSpec[i]);
      select.onchange=()=>{pickedSpec[i]=Number(select.value);updateClient();};
      label.append(select);panel.append(label);
    }
    panel.append(tag('small','','仅写入当前页面的技术美术指令。尺寸是示例，可用上方项目要求指定其他数值。'),button('clear-spec','清空选项',()=>{pickedSpec.fill(0);updateClient();}));
    return panel;
  }
  function ask(item,quick=false) {
    if(!item.task) return client[2]+' '+item.prompt;
    const [main,...helpers]=uniqueSkills(item);
    const via='请用 '+main.id+(helpers.length?'，需要时协同 '+helpers.map(a=>a.id).join('、'):'')+'。';
    const route=item.id==='C01'&&course.selectedGoal();
    const scope=route?'内容方向为「'+route.name+'」。'+(projectHint?'':'示例镜头为「'+route.brief.replace(/。$/,'')+'」。')+'\n':'';
    const context=projectHint?'我的项目要求是「'+projectHint+'」。\n':'';
    return client[2]+' '+via+'\n'+scope+context+(forTA(item)?specHint():'')+(quick?window.dapsTaskData.quick:item.prompt);
  }
  let projectHint='';
  function updateClient(except) {
    if($('#notice').textContent.startsWith('已复制'))notify('');
    pcme?.updateClient();
    for(const card of $$('article[data-id]')) {
      const item=nodes.get(card.dataset.id);
      if(!item.parent && !item.practice && !item.task && !item.pcme) continue;
      const selection=$('.client select',card);
      if(selection)selection.value=client[1];
      const prompt=$('.ask',card), quick=$('.quick',card), hint=$('.project-hint',card);
      for(const b of $$('.copy[data-label]',card)){
        clearTimeout(b.copyTimer);
        b.innerHTML=b.dataset.label;
      }
      for(const box of $$('.test-entry[data-sample]',card)){
        $('.sample-ask',box).textContent=ask(partItem(box.dataset.sample));
      }
      if(prompt)prompt.textContent=ask(item.practice||item);
      if(quick)quick.textContent=ask(item,true);
      for(const field of $$('select[data-spec]',card))field.value=String(pickedSpec[+field.dataset.spec]);
      const spec=$('.ta-profile summary',card);
      if(spec)spec.textContent=pickedSpec.some(Boolean)?'渲染与校准要求 · 已加入指令':'选填渲染与校准要求';
      if(hint&&hint!==except)hint.value=projectHint;
      if(item.id==='start-2'||item.id==='BOOT') {
        $('.install',card).textContent=install();
        $('.install-note',card).textContent=installNote();
      }
    }
  }
  function partItem(id) {
    const copy=window.dapsTaskData.checks[id];
    return {...copy,task:true,id,work:copy.work.map(key=>window.dapsTaskData.plans[key])};
  }
  function subBrief(part,id){
    const item=partItem(id),area=tag('section','check-assignment');
    const row=(label,val)=>{
      const el=tag('p');
      el.append(tag('b','',label+'　'),document.createTextNode(val));
      area.append(el);
    };
    row('准备素材',item.materials);
    row('调用 Skill',uniqueSkills(item).map(s=>s.id).join('、'));
    row('预期结果',item.result);
    codeBox(area,'单独交办 '+id,ask(item),'sample-ask');
    part.append(area);
  }
  function taskBrief(t,body) {
    const prep=tag('section','task-input');
    const list=tag('ul','supplies');
    for(const line of t.materials)list.append(tag('li','',line));
    prep.append(tag('h4','','准备素材'),list);
    const skills=tag('div','task-skills');
    skills.append(tag('h4','','调用 Skill'));
    for(const [i,skill] of uniqueSkills(t).entries()){
      const row=tag('div','skill-row');
      const label=skill.name.split(' · ').at(-1);
      const a=external(skill.id,root+'skills/'+skill.id+'/SKILL.md');
      row.append(tag('small','',i?'协作':'主用'),tag('span','',label),a);
      skills.append(row);
    }
    const expected=tag('div','expected');
    expected.append(tag('h4','','预期结果'),tag('p','',t.result));
    body.append(prep,skills,expected);
    pcme.taskLinks(t,body);
    clientPicker(body,t);
    const hint=tag('details','project');
    const field=tag('textarea','project-hint');
    field.placeholder='例如，保留原表情，先给我一组侧光预览。';
    field.setAttribute('aria-label','附在所有任务指令中的项目要求');
    field.value=projectHint;
    field.maxLength=500;
    field.rows=3;
    field.oninput=()=>{projectHint=field.value.trim().replace(/[。.]+$/,'');updateClient(field);};
    hint.append(tag('summary','','附上我的项目要求（可选）'),field,tag('small','','同步到本页所有任务指令，刷新后清空。模型与参考图请在 AI 客户端另附。'));
    body.append(hint);
    if(t.id==='C01')body.append(course.goalPicker(()=>updateClient()));
    if(forTA(t))body.append(specEditor());
    if(t.id==='R05-1')codeBox(body,'整套转换与校准',ask(t,true),'quick');
    codeBox(body,t.id==='R05-1'?'只做此步 · 盘点':t.id==='T00'?'先让 AI 选方案':t.id==='BOOT'?'安装后发给 AI':'给 AI 的指令',ask(t),'ask');
    if(t.id==='T00'){
      const box=codeBox(body,'整套转换与校准',ask(t,true),'quick');
      box.classList.add('short-run');
      const toggle=button('expand-run','展开完整指令',()=>{
        const open=!box.classList.toggle('short-run');
        toggle.setAttribute('aria-expanded',String(open));
        toggle.textContent=open?'收起完整指令':'展开完整指令';
      });
      toggle.setAttribute('aria-expanded','false');
      box.append(toggle);
    }
    course.inlineTerms(body,t);
  }
  const installNote=()=>client[1]==='dsh'?'将 <项目根目录> 换成实际项目路径。技能写入项目的 .dsh/skills/，遇到同名副本会停止。':'需要对应客户端的命令行工具。先在命令末尾加 --dry-run 可预览操作和规则路径。';
  function guide(body,item) {
    if(!item.task)clientPicker(body,item);
    if(item.id==='start-2')pcme.taskLinks(item,body);
    if(item.id==='start-2'||item.id==='BOOT') {
      body.append(external('下载 DAPS v1.4.0 源码与 PCME 1.6.1','https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0'));
      body.append(external('PCME 空间沙盒与 Agent 原生接入',root+'skills/daps/references/pcme.md'));
      codeBox(body,'在解压后的源码根目录运行',install(),'install');
      body.append(tag('p','install-note',installNote()));
    }
    if(item.id==='start-3') {
      section(body,'不用打开 Blender 也能试','在源码根目录执行下面的只读查询。它会定位到 UV 与纹理的动态检查，再用第二条命令查看工序。');
      codeBox(body,'定位专项','python -I -B -X utf8 skills/daps/scripts/bus.py kb "领口花纹在抬手时被拉长"');
      codeBox(body,'查看检查步骤','python -I -B -X utf8 skills/daps/scripts/bus.py plan dynamic-uv --stage P09');
      body.append(tag('p','path','离线查阅请打开源码中的 skills/daps/references/library/打开知识库.html'));
      body.append(external('已有项目如何导出离线制作台',root+'skills/daps/references/project.md#使用离线制作台'));
    }
    if(!item.task)codeBox(body,'试着这样问',ask(item),'ask');
    if (item.plan||plans[item.id]) {
      const [plan,name]=item.plan||plans[item.id];
      const reference=tag('details','plan');
      reference.append(tag('summary','','用命令行查询这一步'));
      reference.append(tag('p','','在源码根目录运行。只读查看工序与分工，实际制作还需在相应工具里完成。'));
      for(const p of item.work||[{plan,name}])codeBox(reference,p.name,'python -I -B -X utf8 skills/daps/scripts/bus.py plan '+p.plan);
      body.append(reference);
    }
    body.append(external(...item.link));
  }
  function navigate(n) {
    if(!shelf.hidden && mobileShelf()) toggleShelf(false);
    if(n.task){
      selectView(true);
      taskMap.reveal(n);
      display(n,true);
      $('.body',preview).focus({preventScroll:true});
      return;
    }
    if(n.study && (!reader.hidden || !workflow.hidden || !sandbox.hidden)){course.learn(n);return;}
    selectView(false);
    if(mode!=='all' && n.mode && mode!==n.mode) setMode('all');
    if(compact && n.parent) {
      opened.add(n.parent.id);
      layout();
    }
    reveal(n.el);
    display(n,true);
    $('.body',preview).focus({preventScroll:true});
  }
  function photo(body,item) {
    const pic=pics[item.id];
    if(!pic) return;
    const f=tag('figure'),img=tag('img');
    img.src=window.tutorialPhotos?.[pic[0]] || (location.protocol==='file:'?'../assets/showcase/':'')+pic[0];
    img.alt=pic[1];
    const zoomer=button('photo','',()=>{
      const dialog=tag('dialog','photo-view');
      const closer=button('close','关闭',()=>dialog.close());
      dialog.append(closer,img.cloneNode(true),tag('p','',img.alt));
      document.body.append(dialog);
      dialog.addEventListener('close',()=>dialog.remove());
      dialog.onclick=e=>{ if(e.target===dialog) dialog.close(); };
      dialog.showModal();
    });
    zoomer.title='放大原图';
    zoomer.append(img);
    f.append(zoomer,tag('figcaption','',pic[1]+' · 点击放大'));
    body.append(f);
  }
  const labs = {poly:'poly',subd:'subd',nurbs:'nurbs','poly-1':'poly','basics-4':'poly','basics-5':'poly','subd-1':'subd','subd-2':'subd','subd-6':'subd','nurbs-3':'nurbs'};
  function practiceCard(item) {
    const c=item.practice;
    const box=tag('details','practice');
    box.append(tag('summary','','跟着做 · '+c.title),tag('p','',c.scope));
    const steps=tag('ol');
    for(const step of c.steps) steps.append(tag('li','',step));
    box.append(steps);
    section(box,'怎样检查',c.check);
    clientPicker(box,item);
    codeBox(box,'试着这样问',ask(c),'ask');
    if(c.id==='motion') box.append(external('项目续接与制作台',root+'skills/daps/references/project.md'));
    if(c.id==='finish') box.append(external('比较几何伸缩与图案滑移',root+'skills/daps-uv-texture/references/techniques.md#strain'));
    return box;
  }
  function cardFor(item,full=false) {
    const card=tag('article','lesson');
    color(card,item);
    card.dataset.id=item.id;
    const top=tag('div','lesson-head');
    const pin=button('pin','固定详情',()=>togglePin(item,card));
    const title=tag('div');
    title.append(tag('small','',item.num+'  /  '+(item.parent?.title||item.en||'1.4.0')),tag('h3','',item.title));
    top.append(title,pin);
    const close=button('close','',()=>closePreview(true));
    close.innerHTML=icon('close');
    close.setAttribute('aria-label','关闭详情');
    if(!full)top.append(close);
    const body=tag('div','body');
    if(item.pcme) {
      pcme.summary(body,item);
      card.append(top,body);
      return card;
    }
    if(item.task) {
      card.classList.add('task-detail');
      taskMap.detail(item,body);
      card.append(top,body);
      return card;
    }
    if(item.study)course.lesson(body,item,full);
    else {
      body.append(tag('p','intro',item.intro));
      if(labs[item.id]) body.append(window.createGeometryLab(labs[item.id]));
    }
    if(item.parent) {
      if(!item.study) {
        section(body,'动手试试',item.exercise);
        section(body,'怎样检查',item.check);
      }
      photo(body,item);
      guide(body,item);
      const row=tag('div','actions');
      const mark=button('mark','',()=>{
        if (done.has(item.id)) done.delete(item.id); else done.add(item.id);
        persist('done',[...done]);sync();
      });
      const seq=item.parent.children;
      const next=full?course.after(item):seq[seq.indexOf(item)+1];
      const advance=button('next',item.id==='shape-2'?'另一个选择':next?'下一节':full?'返回知识首页':'本章目录',()=>full&&!next?course.home():navigate(next||item.parent));
      advance.insertAdjacentHTML('beforeend',icon('go'));
      row.append(mark,advance);
      body.append(row);
      const target=nodes.get(related[item.parent.id][seq.indexOf(item)]);
      const cross=button('jump related','',()=>navigate(target));
      cross.append(tag('small','','关联阅读'),tag('b','',target.title));
      cross.insertAdjacentHTML('beforeend',icon('go'));
      body.append(cross);
      taskMap.useInLesson(item,body);
    } else {
      if(item.practice) body.append(practiceCard(item));
      const list=tag('div','contents');
      for(const child of item.children) {
        const jump=button('jump','',()=>navigate(child));
        jump.append(tag('small','',child.num),tag('b','',child.title));
        jump.insertAdjacentHTML('beforeend',icon(done.has(child.id)?'check':'go'));
        list.append(jump);
      }
      body.append(list);
    }
    card.append(top,body);
    return card;
  }
  function locate(item) {
    if (!shown||item!==shown) return;
    if (compact) { preview.style.left=''; preview.style.top=''; return; }
    const area=workspace.getBoundingClientRect(), target=item.el.getBoundingClientRect();
    const left=target.left-area.left, right=target.right-area.left;
    const w=preview.offsetWidth,h=preview.offsetHeight;
    const x=left>=w+14 && (right+w+14>area.width || left+right>area.width)?left-w-8:right+8;
    preview.style.left=Math.min(area.width-w-6,Math.max(6,x))+'px';
    preview.style.top=Math.max(7,Math.min(area.height-h-7,target.top+target.height/2-area.top-90))+'px';
  }
  function permalink(id) {
    try { history.replaceState(null,'',location.pathname+location.search+(id?'#'+id:'')); } catch { /* Local readers may disallow URL updates. */ }
  }
  function display(item,keep) {
    hold();
    results.hidden=true;
    locked=keep;
    if(shown!==item){
      shown=item;
      preview.replaceChildren(cardFor(item));
      $('.body',preview).tabIndex=0;
    }
    preview.hidden=false;
    if(item.task && keep) taskMap.remember(item.id);
    if(keep) permalink(item.id);
    locate(item);
    sync();
  }
  function closePreview(focus=false) {
    hold();
    if (!shown) return;
    const old=shown;
    shown=null;
    locked=false;
    preview.hidden=true;
    preview.replaceChildren();
    if (location.hash) permalink('');
    if (focus) {
      restoringFocus=true;
      old.el.focus({preventScroll:true});
      restoringFocus=false;
      hold();
    }
    sync();
  }
  new ResizeObserver(()=>{if(shown)locate(shown);}).observe(preview);
  preview.addEventListener('pointerenter',hold);
  preview.addEventListener('pointerleave',laterHide);
  preview.addEventListener('pointerdown',()=>{
    locked=true;
    if(shown?.task)taskMap.remember(shown.id);
    if(shown) permalink(shown.id);
  });
  preview.addEventListener('focusin',()=>{locked=true;});
  preview.addEventListener('wheel',e=>{
    if(e.ctrlKey||e.metaKey||!e.target.closest('.lesson-head')||!e.deltaY)return;
    const body=$('.body',preview);
    if(!body||body.scrollHeight<=body.clientHeight)return;
    e.preventDefault();
    const scale=e.deltaMode===1?parseFloat(getComputedStyle(body).lineHeight):e.deltaMode===2?body.clientHeight:1;
    body.scrollTop+=e.deltaY*scale;
  },{passive:false});
  const mobileShelf=()=>matchMedia('(max-width: 900px)').matches;
  function toggleShelf(open,anchor=shown) {
    const restore=taskMap?.keepPlace(anchor);
    closePreview();
    shelf.hidden=!open;
    sync();
    layout();
    restore?.();
  }
  const pinIndex=$('#pin-index');
  function updatePinIndex() {
    const only=pinned.size===1?nodes.get(pinned.values().next().value):null;
    if(only?.line)saved.style.setProperty('--pin-accent',only.line);
    else saved.style.removeProperty('--pin-accent');
    pinIndex.hidden=pinned.size<2;
    pinIndex.replaceChildren(new Option('跳转到…',''));
    for (const id of [...pinned].reverse()) pinIndex.add(new Option(nodes.get(id).title,id));
  }
  pinIndex.onchange=()=>{
    if(!pinIndex.value) return;
    const article=$('[data-id="'+pinIndex.value+'"]',saved);
    saved.scrollTop+=article.getBoundingClientRect().top-saved.getBoundingClientRect().top-12;
    pinIndex.value='';
  };
  function togglePin(item,card) {
    if (pinned.has(item.id)) {
      pinned.delete(item.id);
      $('[data-id="'+item.id+'"]',saved)?.remove();
      if(!pinned.size) toggleShelf(false,item);
      else if (card.parentElement===preview) closePreview();
    } else {
      pinned.add(item.id);
      let snapshot=card;
      if(reader.contains(card)){
        snapshot=cardFor(item);
        const lab='.figure-example';
        const cur=$(lab,card),target=$(lab,snapshot);
        if(cur&&target) {
          const slider=$('input[type=range]',cur);
          if(slider){
            const copy=$('input[type=range]',target);
            copy.value=slider.value;
            copy.dispatchEvent(new Event('input'));
          }
          const mode=$$('button',cur).findIndex(b=>b.getAttribute('aria-pressed')==='true');
          if(mode>=0)$$('button',target)[mode].click();
        }
        const question=$$('.answer',card).findIndex(b=>b.getAttribute('aria-pressed')==='true');
        if(question>=0)$$('.answer',snapshot)[question].click();
        $('.expert',snapshot).open=$('.expert',card).open;
      }
      $('.body',snapshot).removeAttribute('tabindex');
      saved.prepend(snapshot);
      if(item.task)taskMap.remember(item.id);
      toggleShelf(true,item);
      saved.scrollTop=0;
      notify('已固定「'+item.title+'」');
    }
    persist('pins',[...pinned]);
    updatePinIndex();
    sync();
  }
  pins.onclick=()=>{toggleShelf(shelf.hidden); if(!shelf.hidden) saved.scrollTop=0;};
  $('#fold').onclick=()=>{toggleShelf(false);pins.focus();};
  function selectView(useTasks,reading=false,usingPCME=false){
    if(workflow.hidden===!useTasks&&reader.hidden===!reading&&sandbox.hidden===!usingPCME){
      if((reading||usingPCME)&&!shelf.hidden&&mobileShelf())toggleShelf(false);
      return;
    }
    closePreview();
    if(!shelf.hidden&&mobileShelf())toggleShelf(false);
    if((!reading && !reader.hidden)||(!usingPCME && !sandbox.hidden))permalink('');
    reader.hidden=!reading;
    workspace.classList.toggle('using-reader',reading);
    sandbox.hidden=!usingPCME;
    workspace.classList.toggle('using-pcme',usingPCME);
    workflow.hidden=!useTasks;
    workspace.classList.toggle('using-flow',useTasks);
    $('#view-tasks').setAttribute('aria-pressed',String(useTasks));
    $('#view-library').setAttribute('aria-pressed',String(!useTasks&&!usingPCME));
    $('#view-pcme').setAttribute('aria-pressed',String(usingPCME));
    layout();
  }
  $('#view-tasks').onclick=()=>{closePreview();selectView(true);};
  $('#view-library').onclick=()=>{closePreview();course.resume();};
  $('#view-pcme').onclick=()=>pcme.resume();
  $('#return-reader').onclick=()=>{closePreview();course.resume();};
  function taskResources(t,body) {
    const lesson=nodes.get(t.lesson);
    const plan=[t.work[0].plan,t.work[0].name];
    const custom=window.dapsTaskData.documents[t.id];
    const link=custom?[custom[0],root+custom[1]]:lesson.link;
    const target={...t,plan,link};
    if(['R03-3','P06','P10'].includes(t.id))photo(body,{id:{'R03-3':'finish-2',P06:'shape-5',P10:'finish-5'}[t.id]});
    if(t.work[0].id===controlsId){
      body.append(button('open-full','打开图解课 · '+lesson.title,()=>course.learn(lesson)));
    }
    guide(body,target);
    const more=tag('div','skill-nav');
    more.append(button('','查看全部 15 个 Skill 及适用任务　→',()=>course.skills()));
    body.append(more);
  }
  taskMap=window.createTaskMap({
    $, $$, tag, button, icon, color, nodes, navigate, read, persist, notify, close:closePreview,
    routeLink:id=>permalink(id==='all'?'':id),
    quick:async t=>{
      navigate(t);
      const code=$('code.quick',preview);
      if(await copy(code,$('.copy',code.parentElement)))notify('已复制整套转换指令 · '+client[0]);
    },
    bind:bindTask, brief:taskBrief, subBrief, resources:taskResources, hovering:()=>shown?.task&&!locked,
    reposition:()=>{if(shown)locate(shown);},
    pick:t=>{if(shown===t&&locked)closePreview();else display(t,true);},
    tack:t=>togglePin(t,shown===t?$('article',preview):cardFor(t))
  });
  pcme=window.createPcmeGuide({$,$$,tag,button,icon,external,codeBox,clientPicker,getClient:()=>client,
    pinned,pin:item=>togglePin(item,cardFor(item)),
    read,persist,permalink,close:closePreview,selectView,sandbox,root,nodes,navigate});
  course=window.createCourse({$,$$,tag,button,icon,nodes,cardFor,navigate,read,persist,selectView,close:closePreview,permalink,sync,done,external,section,root,changeGoal:updateClient,pcme});
  for(const id of pinned) saved.prepend(cardFor(nodes.get(id)));
  updatePinIndex();
  if(pinned.size && !mobileShelf()) shelf.hidden=false;
  const inspections=new Map();
  for(const n of nodes.values())for(const sample of n.samples||[])inspections.set(sample.id,{n,sample});
  function goToCheck(n,id) {
    navigate(n);
    const part=$('[data-sample="'+id+'"]',preview);
    if(!part)return;
    part.parentElement.open=true;
    part.open=true;
    const body=$('.body',preview);
    body.scrollTop+=part.getBoundingClientRect().top-body.getBoundingClientRect().top-8;
    $('summary',part).focus({preventScroll:true});
    permalink(id);
  }
  function search() {
    closePreview();
    const clean=s=>s.toLowerCase().replace(/[\s·/、–—_.()（）-]/g,'').normalize('NFKC');
    const term=clean(query.value);
    results.replaceChildren();
    results.hidden=!term;
    if(!term) return;
    const termItem=course.termMatch(query.value);
    const hits=pcme.search(term,clean);
    const system=course.systemFor(query.value);
    const direction=Object.keys(controlGuide.goals).find(k=>clean(controlGuide.goals[k].name)===term);
    const guideId=system?'system-'+system:direction?'route-'+direction:'';
    for(const n of nodes.values()) {
      if(n.pcme)continue;
      const fields=[n.title, n.en,n.skill,n.parent?.title,n.parent?.en,n.intro,n.exercise,n.check,n.prompt,n.id,plans[n.id]?.join(' '),
        n.id==='start-2'?'AGY Codex Claude Code Antigravity DSH Python 插件':'',n.practice?.title,n.practice?.steps.join('')];
      if(n.id==='controls-1')fields.push(...Object.values(controlGuide.systems).map(s=>s.name+' '+s.host),...Object.values(controlGuide.goals).map(g=>g.name+' '+g.brief));
      if(n.task)fields.push(n.short,n.route?.title,n.route?.when,n.arm,window.dapsTaskData.notes[n.id]);
      if(n.study)fields.push(n.study.meaning,n.study.advanced,n.study.terms.flat().join(' '),n.study.visual,n.study.exercise.join(' '));
      let rank=fields.findIndex(v=>v&&clean(v).includes(term));
      if(n.study&&(termItem?.ids.includes(n.id)||n.study.terms.some(([a,b])=>[a,b].some(t=>clean(t)===term))))rank=-2;
      if(clean(n.id)===term)rank=-3;
      if(guideId&&n.id==='controls-1')rank=-4;
      if(rank!==-1)hits.push({n,rank});
    }
    for(const {n,sample} of inspections.values()) {
      const title=clean(sample.title);
      if(clean(sample.id)===term || title.includes(term)) {
        hits.push({n,sample,rank:clean(sample.id)===term?-3:title===term?-1:0});
      } else if(term.length>1&&clean(Object.values(sample).join(' ')).includes(term))hits.push({n,sample,rank:6});
    }
    hits.sort((a,b)=>a.rank-b.rank || Number(!!b.n.task)-Number(!!a.n.task));
    for(const {n,rank,sample,chapter} of hits) {
      const foundPractice=n.practice && rank>=12;
      const jump=button('jump','',()=>{
        query.value='';
        results.hidden=true;
        if(chapter){pcme.open(chapter);return;}
        if(n.id==='controls-1'&&guideId){course.openGuide(guideId);return;}
        if(sample){goToCheck(n,sample.id);return;}
        if(n.study)course.learn(n);else navigate(n);
        if(foundPractice) $('.practice',preview).open=true;
      });
      const direct=n.id==='controls-1'&&guideId;
      const prefix=chapter?'PCME':direct?'控件选型':sample?sample.id+' / '+n.id:n.task?n.id:foundPractice?'跟着做':(n.parent?.title||'章节');
      jump.append(tag('small','',prefix),tag('b','',direct?(system?controlGuide.systems[system].name:controlGuide.goals[direction].name):sample?sample.title:foundPractice?n.practice.title:n.title));
      jump.insertAdjacentHTML('beforeend',icon('go'));
      results.append(jump);
    }
    if(termItem){
      const phrase=query.value.trim();
      const show=button('jump result-definition','',()=>{
        query.value='';
        results.hidden=true;
        course.lookup(phrase);
      });
      show.append(tag('small','','名词'),tag('b','',termItem.zh+' · '+termItem.en));
      show.insertAdjacentHTML('beforeend',icon('go'));
      if(results.firstElementChild)results.firstElementChild.after(show);else results.append(show);
    }
    if (!hits.length && !termItem) results.append(tag('p','','未找到相关任务或知识，试试「眼睑」「P08」或「接缝」'));
  }
  query.addEventListener('input',search);
  query.addEventListener('focus',search);
  $('#lookup').addEventListener('keydown',e=>{
    if(results.hidden)return;
    const items=[query,...$$('button',results)];
    const i=items.indexOf(document.activeElement);
    if(e.key==='Enter' && i===0 && !e.isComposing) {
      e.preventDefault();
      items[1]?.click();
    }
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      e.preventDefault();
      items[(i+(e.key==='ArrowDown'?1:-1)+items.length)%items.length].focus();
    }
  });
  document.addEventListener('keydown',e=>{
    if($('dialog[open]')) return;
    if(e.key==='Escape') {
      if(!results.hidden) {results.hidden=true;query.blur();}
      else if(shown) closePreview(true);
      else if(!shelf.hidden) toggleShelf(false);
      return;
    }
    if(e.key==='/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest('input,textarea,select')) {
      e.preventDefault();
      query.focus();query.select();
    }
  });
  document.addEventListener('pointerdown',e=>{
    if (!e.target.closest('#lookup')) results.hidden=true;
    if (shown && !e.target.closest('#preview,.node,.job,dialog') && !$('dialog[open]')) closePreview();
  });
  document.addEventListener('focusin',e=>{
    if (!e.target.closest('#lookup')) results.hidden=true;
    if (!e.target.closest('#preview,.node,.job,dialog')) closePreview();
  });
  function readHash(){
    const id=location.hash.slice(1);
    if(pcme.accepts(id)){pcme.open(id);return;}
    if(/^R0[1-5]$/.test(id)){selectView(true);taskMap.selectRoute(id,true);return;}
    if(/^R05-/.test(id)){selectView(true);taskMap.selectRoute('R05',false);}
    if((id.startsWith('route-')||id.startsWith('system-'))&&course.openGuide(id))return;
    if(id==='learn'){course.home();return;}
    if(id==='glossary'){course.glossary();return;}
    if(id==='skills'){course.skills();return;}
    if(id.startsWith('learn-')&&nodes.get(id.slice(6))?.study){course.learn(nodes.get(id.slice(6)));return;}
    if(id==='map'){course.classic();return;}
    if(!id && (!reader.hidden||!sandbox.hidden)){selectView(true);return;}
    if(inspections.has(id)){goToCheck(inspections.get(id).n,id);return;}
    const item=nodes.get(id);
    if(item){if(item.study)selectView(false);navigate(item);}
    else closePreview();
  }
  window.addEventListener('hashchange',readHash);
  layout();
  readHash();
})();
