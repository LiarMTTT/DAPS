const undo=[],redo=[];
const issueGroups=new Map(),openEdges=[],multiEdges=[];
links.forEach((ls,e)=>{if(ls.length===1)openEdges.push(e);if(ls.length>2)multiEdges.push(e)});
for(const [label,list,isEdge] of [['多面共边',multiEdges,true],['绕序冲突',data.winding,true],
    ['异常面',data.bad,false],['UV 异常',data.errors||[],false],['开边',openEdges,true]]){
  if(!list.length)continue;
  issueGroups.set(label,{list,isEdge,index:-1});
  $('issue').add(new Option(label+' · '+list.length,label));
}
function locateIssue(step){
  const item=issueGroups.get($('issue').value);if(!item)return;
  const n=item.list.length;
  item.index=item.index<0?(step>0?0:n-1):(item.index+step+n)%n;
  const id=item.list[item.index],group=item.isEdge?links[id]:[id];
  issueFaces=new Set(group);isolateNeighbors();
  $('issueInfo').hidden=false;
  $('issueInfo').textContent=(item.index+1)+' / '+n+'　'+(item.isEdge?'边 #'+id+'　':'')+'面 '+group.join(' / ');
  current=group[0];hits=[];probe=null;solo=false;anchor=-1;
  fit(new Set(group));zoom=Math.max(.2,zoom*.5);update();
}
function isolateNeighbors(){
  neighborhood=new Set(issueFaces);
  for(const f of issueFaces)for(let i=starts[f];i<starts[f+1];i++)
    for(const other of links[lines[i]])neighborhood.add(other);
}
$('neighbors').onclick=()=>{if(neighborhood)neighborhood=null;else{solo=false;isolateNeighbors()}update()};
$('prev').onclick=()=>locateIssue(-1);$('next').onclick=()=>locateIssue(1);
$('issue').onchange=()=>locateIssue(1);
let mode='single',hits=[],probe=null,timer;
const sorted=s=>[...s].sort((a,b)=>a-b);
const record=()=>({faces:sorted(selected),locked:sorted(locked),seams:sorted(seams),part:$('part').value.trim()});
const view=()=>({center:[...center],yaw,pitch,scale,size:[W,H]});
function message(text){
  $('msg').textContent=text;clearTimeout(timer);timer=setTimeout(()=>$('msg').textContent='',4500);
}
function button(parent,label,fn,cls=''){
  const b=document.createElement('button');b.textContent=label;b.onclick=fn;b.className=cls;$(parent).append(b);
}
function checkpoint(){
  undo.push(record());if(undo.length>64)undo.shift();redo.length=0;
}
function restore(s){
  neighborhood=issueFaces=null;
  selected=new Set(s.faces);locked=new Set(s.locked);seams=new Set(s.seams);$('part').value=s.part;
  current=selected.size===1?s.faces[0]:-1;hits=[];anchor=-1;probe=null;solo=false;update();
}
function historyStep(from,to){
  if(from.length){to.push(record());restore(from.pop())}
}
function update(){
  if(!selected.size)solo=false;
  $('undo').disabled=!undo.length;$('redo').disabled=!redo.length;
  for(const k of ['grow','shrink','lock','clear','fill','solo'])$(k).disabled=!selected.size;
  $('unlock').disabled=!locked.size;$('resetSeams').disabled=!seams.size;
  $('probe').disabled=!probe;
  $('count').textContent=selected.size+' 面　/　'+locked.size+' 锁定　/　'+seams.size+' 条试缝';
  $('hint').textContent=mode==='seam'?'在已选区域点两个端点，沿可见共边追线。可连续点选，Esc 结束。':
    mode==='add'?'逐面加入或移出选区。锁区不会被选中。':'点选替换当前选面。点击探针里的边号可切换试缝。';
  for(const b of document.querySelectorAll('[data-mode]'))b.classList.toggle('on',b.dataset.mode===mode);
  for(const [k,on] of Object.entries({wire,risk,solo}))$(k).classList.toggle('on',on);
  $('problems').hidden=!risk;
  $('issues').hidden=!risk||!issueGroups.size;
  if(!risk||!issueFaces)$('issueInfo').hidden=true;
  $('neighbors').hidden=!risk||!issueFaces;
  $('neighbors').textContent=neighborhood?'恢复整体遮挡':'只看异常邻面';
  $('hits').replaceChildren();$('edges').replaceChildren();
  hits.forEach(({f,depth},i)=>button('hits',(i+1)+' · #'+f,()=>pick(f,false),current===f?'on':''));
  $('info').textContent=hits.length?'此处命中 '+hits.length+' 个面，按近到远选取。':'点击模型探查表面。';
  if(current>=0){
    $('face').value=current;
    const d=hits.find(h=>h.f===current)?.depth;
    $('info').textContent+='\n面 #'+current+(data.baseFaces?'　原面 #'+data.baseFaces[current]:'')+
      (d==null?'':'　深度 '+d.toFixed(5))+'\n法线 '+normal(current).map(x=>x.toFixed(3)).join('  ')+
      (bad.has(current)?'\n异常面，先检查几何。':'');
    for(let l=starts[current];l<starts[current+1];l++){
      const e=lines[l],ls=links[e];
      let label=ls.length===1?'开边':ls.length>2?ls.length+' 面':winding.has(e)?'反向':'共边';
      button('edges',e+' · '+label,()=>toggleSeam(e),seams.has(e)?'on':ordinary(e)?'':'warn');
      $('edges').lastChild.title='相邻面 '+ls.join(' / ')+'　端点 '+edges[e*2]+' → '+edges[e*2+1];
    }
  }
  invalidate();
}
function pick(f,add){
  current=f;
  if(data.islands)$('islandList').value=String(data.islands.find(i=>i.faces.includes(f)).id);
  if(slots&&slots[f])$('atlasList').value=String(slots[f]);
  if(locked.has(f)){message('面已锁定');update();return}
  checkpoint();
  if(!add)selected=new Set([f]);else if(selected.has(f))selected.delete(f);else selected.add(f);
  update();
}
function ordinary(e){return links[e].length===2&&!winding.has(e)}
function toggleSeam(e){
  if(!ordinary(e)){message('此边不是绕序一致的普通共边');return}
  if(links[e].some(f=>locked.has(f))){message('试缝触及锁区');return}
  checkpoint();
  if(seams.has(e))seams.delete(e);else seams.add(e);
  update();
}
function expand(fill){
  checkpoint();
  const queue=[...selected],limit=queue.length,cos=Math.cos(Number($('angle').value)*rad)-1e-6;
  for(let i=0;i<(fill?queue.length:limit);i++){
    const f=queue[i];if(bad.has(f))continue;
    for(let l=starts[f];l<starts[f+1];l++){
      const e=lines[l];if(!ordinary(e)||seams.has(e))continue;
      const g=links[e][0]===f?links[e][1]:links[e][0];
      if(selected.has(g)||bad.has(g)||locked.has(g)||dot(normal(f),normal(g))<cos)continue;
      selected.add(g);queue.push(g);
    }
  }
  update();
}
function shrink(){
  checkpoint();
  const old=new Set(selected);
  for(const f of old)for(let i=starts[f];i<starts[f+1];i++){
    const e=lines[i];if(!ordinary(e)||seams.has(e)||links[e].some(g=>!old.has(g))){selected.delete(f);break}
  }
  update();
}
function trace(f,x,y){
  if(!selected.has(f)){message('先点选或扩选一片面，再在其中追边');return}
  let v=-1,min=Infinity;
  for(let i=starts[f];i<starts[f+1];i++){
    const j=verts[i],d=Math.hypot(px[j]-x,py[j]-y);
    if(d<min){v=j;min=d}
  }
  if(anchor<0||v===anchor){anchor=v;message('起点 #'+v+'，点下一个端点');update();return}
  const graph=new Map(),len=Math.hypot(px[anchor]-px[v],py[anchor]-py[v]);
  const append=(a,b,e,cost)=>{if(!graph.has(a))graph.set(a,[]);graph.get(a).push({b,e,cost})};
  for(let e=0;e<links.length;e++){
    if(!ordinary(e)||!links[e].every(g=>selected.has(g)&&!locked.has(g)&&!bad.has(g)))continue;
    const a=edges[2*e],b=edges[2*e+1],mx=(px[a]+px[b])/2,my=(py[a]+py[b])/2;
    const det=Math.abs((mx-px[v])*(py[anchor]-py[v])-(my-py[v])*(px[anchor]-px[v]))/Math.max(1,len);
    if(det>Math.max(10,len*.22)||mx<0||my<0||mx>=W||my>=H)continue;
    const k=Math.floor(my)*W+Math.floor(mx);
    if(![k,k-1,k+1,k-W,k+W].some(i=>links[e].includes(idbuf[i])))continue;
    const cost=Math.hypot(px[a]-px[b],py[a]-py[b],(pz[a]-pz[b])*scale)*(1+det/6);
    append(a,b,e,cost);append(b,a,e,cost);
  }
  const todo=new Set([anchor]),dist=new Map([[anchor,0]]),prev=new Map();
  while(todo.size){
    let a;for(const k of todo)if(a===undefined||dist.get(k)<dist.get(a))a=k;
    if(a===v)break;
    todo.delete(a);
    for(const {b,e,cost} of graph.get(a)||[]){
      const alt=dist.get(a)+cost;
      if(alt<(dist.get(b)??Infinity)){dist.set(b,alt);prev.set(b,{a,e});todo.add(b)}
    }
  }
  if(!prev.has(v)){message('可见共边不连通，请补近一点的锚点或换角度');return}
  checkpoint();let n=0;
  for(let b=v;b!==anchor;){const step=prev.get(b);seams.add(step.e);b=step.a;n++}
  anchor=v;message('追到 '+n+' 条边，请核对红线');update();
}
function download(url,filename){
  const a=document.createElement('a');a.href=url;a.download=filename;a.click();
}
function exportJSON(obj,tag){
  const url=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}));
  download(url,label+'-'+tag+'.json');setTimeout(()=>URL.revokeObjectURL(url),5000);
}
function validate(s){
  if(s.schema!=='daps.uv-selection.1'||s.token!==meta.token)throw Error('版本或来源不符，请重新选取');
  for(const [key,n] of [['faces',meta.faces],['locked',meta.faces],['seams',meta.edges]]){
    const a=s[key];
    if(!Array.isArray(a)||a.length!==new Set(a).size||!a.every(i=>Number.isInteger(i)&&i>=0&&i<n))throw Error('编号无效');
  }
  if(typeof s.part!=='string'||s.part.length>120)throw Error('部位名称无效');
  const lock=new Set(s.locked);
  if(s.faces.some(f=>lock.has(f)))throw Error('选区与锁区重叠');
}
$('save').onclick=()=>{
  const s={schema:'daps.uv-selection.1',token:meta.token,...record(),view:view()};
  if(!s.part){$('part').focus();message('请先写下部位名称');return}
  if(!s.faces.length){message('请先选择面');return}
  if(s.faces.some(f=>bad.has(f))){message('选区含异常面，请先重新定位');return}
  if(s.seams.some(e=>!ordinary(e)||!links[e].every(f=>selected.has(f)))){
    message('试缝需要位于选区内部，请修正或清空试缝');return
  }
  for(const f of selected)for(let l=starts[f];l<starts[f+1];l++){
    const e=lines[l];
    if(!ordinary(e)&&links[e].some(g=>g!==f&&selected.has(g))){
      message('边 #'+e+' 两侧存在叠层或绕序冲突，请隔离复查');return
    }
  }
  if(data.baseToken){
    s.token=data.baseToken;
    if(data.baseFaces){
      for(const k of ['faces','locked'])s[k]=s[k].map(i=>data.baseFaces[i]);
      s.seams=s.seams.map(i=>data.baseEdges[i]);
    }
  }
  exportJSON(s,'selection');
};
$('load').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    const s=JSON.parse(await file.text());
    if(data.baseToken&&s.token===data.baseToken){
      if(data.baseFaces){
        const fmap=new Map(data.baseFaces.map((f,i)=>[f,i])),emap=new Map(data.baseEdges.map((e,i)=>[e,i]));
        for(const k of ['faces','locked'])s[k]=s[k].map(i=>fmap.get(i));
        s.seams=s.seams.map(i=>emap.get(i));
      }
      s.token=meta.token;
    }
    validate(s);
    const v=s.view;
    if(v&&(!Array.isArray(v.center)||v.center.length!==3||!Array.isArray(v.size)||v.size.length!==2||
       ![v.scale,v.pitch,v.yaw,...v.center,...v.size].every(x=>Number.isFinite(x)&&Math.abs(x)<1e10)||
       v.scale<=0||v.size.some(n=>n<=0)))throw Error('视图参数无效');
    checkpoint();restore(s);
    if(v){
      center=v.center;yaw=v.yaw;pitch=v.pitch;
      zoom=clamp(v.scale*Math.min(W/v.size[0],H/v.size[1])/baseScale,.2,400);
    }else fit(selected);
    invalidate();message('已读入同版选区');
  }catch(err){message(err.message)}
  e.target.value='';
};
$('probe').onclick=()=>{
  if(!probe)return;
  const p={...probe};
  if(data.baseToken)p.token=data.baseToken;
  if(data.baseFaces){
    p.hitFaces=p.hitFaces.map(f=>data.baseFaces[f]);
    p.visibleOnly=p.visibleOnly?p.visibleOnly.map(f=>data.baseFaces[f]):data.baseFaces;
  }
  exportJSON(p,'probe');
};
$('jump').onclick=()=>{
  const f=$('face').valueAsNumber;
  if(!Number.isInteger(f)||f<0||f>=meta.faces){message('面号超出范围');return}
  hits=[];probe=null;pick(f,false);fit(new Set([f]));invalidate();
};
$('face').onkeydown=e=>{if(e.key==='Enter')$('jump').click()};
$('angle').oninput=e=>$('degrees').value=e.target.value+'°';
$('grow').onclick=()=>expand(false);$('fill').onclick=()=>expand(true);$('shrink').onclick=shrink;
$('lock').onclick=()=>{checkpoint();for(const f of selected)locked.add(f);selected.clear();anchor=-1;update()};
$('unlock').onclick=()=>{checkpoint();locked.clear();update()};
$('clear').onclick=()=>{checkpoint();selected.clear();current=anchor=-1;hits=[];probe=null;update()};
$('resetSeams').onclick=()=>{checkpoint();seams.clear();anchor=-1;update()};
$('undo').onclick=()=>historyStep(undo,redo);$('redo').onclick=()=>historyStep(redo,undo);
$('wire').onclick=()=>{wire=!wire;update()};$('risk').onclick=()=>{risk=!risk;neighborhood=issueFaces=null;update()};
$('solo').onclick=()=>{solo=!solo;neighborhood=null;update()};
$('shot').onclick=()=>{
  const c=document.createElement('canvas');c.width=W;c.height=H;
  const g=c.getContext('2d');g.fillStyle='#111619';g.fillRect(0,0,W,H);g.drawImage(canvas,0,0);
  download(c.toDataURL(),meta.object+'-'+meta.token.slice(0,8)+'-'+yaw.toFixed(0)+'-'+pitch.toFixed(0)+'.png');
};
$('fit').onclick=()=>{fit();neighborhood=issueFaces=null;solo=false;update()};$('focus').onclick=()=>{fit(selected);invalidate()};
for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>{mode=b.dataset.mode;anchor=-1;update()};
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>{
  [yaw,pitch]=b.dataset.view.split(',').map(Number);anchor=-1;invalidate();
};
window.addEventListener('keydown',e=>{
  if(e.target.tagName==='INPUT')return;
  if(e.key==='Escape'){anchor=-1;mode='single';update()}
  if(e.key.toLowerCase()==='f')$('focus').click();
  if(e.ctrlKey&&['y','z'].includes(e.key)){e.preventDefault();$(e.key==='y'||e.shiftKey?'redo':'undo').click()}
});
let drag=null;
canvas.oncontextmenu=e=>e.preventDefault();
canvas.onpointerdown=e=>{
  canvas.setPointerCapture(e.pointerId);
  drag={x:e.offsetX,y:e.offsetY,yaw,pitch,center,pan:e.button!==0||e.altKey,moved:false};
};
canvas.onpointermove=e=>{
  if(!drag)return;
  const dx=e.offsetX-drag.x,dy=e.offsetY-drag.y;
  if(Math.hypot(dx,dy)<4&&!drag.moved)return;
  drag.moved=true;anchor=-1;
  if(drag.pan)center=drag.center.map((v,i)=>v+(dy*up[i]-dx*right[i])/scale);
  else{yaw=(drag.yaw-dx*.42)%360;pitch=clamp(drag.pitch+dy*.42,-90,90)}
  invalidate();
};
canvas.onpointercancel=()=>drag=null;
canvas.onpointerup=e=>{
  const d=drag;drag=null;if(!d||d.pan||d.moved)return;
  const x=e.offsetX,y=e.offsetY;
  hits=hitsAt(x,y);
  probe={schema:'daps.probe.1',token:meta.token,view:view(),pixel:[x/W,y/H],visibleOnly:neighborhood?sorted(neighborhood):solo?sorted(selected):null,
         hitFaces:hits.map(h=>h.f)};
  if(!hits.length){current=-1;update();message('此处没有命中');return}
  if(mode==='seam'){current=hits[0].f;trace(current,x,y);update()}
  else pick(hits[0].f,e.shiftKey||mode==='add');
};
canvas.onwheel=e=>{
  e.preventDefault();
  const next=clamp(zoom*Math.exp(-e.deltaY*.0014),.2,400);
  center=center.map((v,i)=>v+((e.offsetX-W/2)*right[i]+(H/2-e.offsetY)*up[i])*(1/zoom-1/next)/baseScale);
  zoom=next;invalidate();
};
$('atlas').onclick=e=>{
  const a=e.currentTarget,list=hitsAt(e.offsetX/a.clientWidth,1-e.offsetY/a.clientHeight,true);
  if(!list.length)return;
  hits=list;probe=null;solo=false;pick(list[0].f,e.shiftKey);
  if(list.length>1)message('此处叠有 '+list.length+' 个面');
};
function setMaterial(key){
  material=key;
  for(const k of ['gray','checker','paint','light'])$(k).classList.toggle('on',k===key);
  invalidate();
}
function texture(key,src){
  const img=new Image();
  img.onload=()=>{
    const c=document.createElement('canvas');c.width=img.width;c.height=img.height;
    const g=c.getContext('2d');g.drawImage(img,0,0);
    textures[key]=g.getImageData(0,0,c.width,c.height);textures[key].img=img;
    if(slots){invalidate();return}
    $(key).disabled=false;if(key==='paint')$('light').disabled=false;
    if(key==='checker'&&!data.paint||key==='paint')setMaterial(key);
  };
  img.onerror=()=>message('采样图读取失败');img.src='data:image/png;base64,'+src;
}
const label=data.baseName||meta.object;
$('name').textContent=label;
document.title=label+' · DAPS UV 驾驶台';
$('token').textContent=meta.token.slice(0,12);$('token').title=meta.token;
$('status').textContent=uv?'待复查':'纯几何';
for(const [title,key] of [['顶点','vertices'],['面','faces'],['开边','open_edges'],['多面共边','multi_edges'],['绕序冲突','winding'],['退化面','collapsed']]){
  const div=document.createElement('div');div.className='stat';
  const label=document.createElement('small');label.textContent=title;
  const value=document.createElement('b');value.textContent=meta[key].toLocaleString();
  if(meta[key]&&['multi_edges','winding','collapsed'].includes(key))value.className='gold';
  div.append(label,value);$('stats').append(div);
}
$('origin').textContent=uv?data.part:'世界坐标 · 未焊点 · 不含原材质与 UV';
if(uv){
  $('uv').hidden=false;$('qa').textContent=data.qa;
  if(data.notes){$('notes').hidden=false;$('notes').textContent=data.notes}
  if(data.islands){
    $('islands').hidden=false;
    const options=document.createDocumentFragment();
    for(const i of data.islands)options.append(new Option('岛 '+i.id+' · '+i.faces.length+' 面 · '+(i.area*100).toFixed(2)+'%',i.id));
    $('islandList').append(options);
    $('pickIsland').onclick=()=>{
      const group=data.islands[Number($('islandList').value)].faces;
      if(group.some(f=>locked.has(f))){message('该岛包含锁区');return}
      checkpoint();selected=new Set(group);anchor=current=-1;probe=null;hits=[];
      neighborhood=issueFaces=null;fit(selected);update();
    };
  }
  for(const k of ['gray','checker','paint','light']){
    $(k).onclick=()=>setMaterial(k);$(k).disabled=k!=='gray';$(k).hidden=['paint','light'].includes(k)&&!data.paint;
  }
  if(data.checker)texture('checker',data.checker);
  if(data.paint)texture('paint',data.paint);
  risk=errors.size>0;setMaterial('gray');
  if(slots){
    $('atlases').hidden=false;
    data.atlases.forEach((item,i)=>{
      $('atlasList').add(new Option((i+1)+' · '+item.name,i+1));texture(i+1,item.png);
    });
    $('atlasList').onchange=invalidate;
    $('locate').onclick=()=>{
      const group=new Set(),k=activeSlot();
      for(let f=0;f<slots.length;f++)if(slots[f]===k)group.add(f);
      solo=false;neighborhood=issueFaces=null;fit(group);update();
    };
    $('light').hidden=false;$('light').disabled=false;
    $('checker').disabled=false;$('checker').textContent='无光照';
    seams.clear();setMaterial('checker');
  }
}
resize();update();new ResizeObserver(resize).observe(canvas);
