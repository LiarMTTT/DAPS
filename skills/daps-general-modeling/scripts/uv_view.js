// Orthographic CPU rasterizer. No CDN, server, GPU or browser file permissions required.
const $=id=>document.getElementById(id);
function unpack(text,Type=Int32Array){
  const raw=atob(text), bytes=new Uint8Array(raw.length);
  for(let i=0;i<bytes.length;i++)bytes[i]=raw.charCodeAt(i);
  return new Type(bytes.buffer);
}
const meta=data.meta, xyz=unpack(data.xyz,Float32Array), normals=unpack(data.normals,Float32Array);
const edges=unpack(data.edges), starts=unpack(data.starts), verts=unpack(data.verts);
const lines=unpack(data.lines), tris=unpack(data.tris), faces=unpack(data.faces);
const bad=new Set(data.bad), winding=new Set(data.winding), errors=new Set(data.errors||[]);
const uv=data.uv?unpack(data.uv,Float32Array):null;
const slots=data.slots?unpack(data.slots):null;
const activeSlot=()=>Number($('atlasList').value);
const links=Array.from({length:meta.edges},()=>[]);
for(let i=0;i<lines.length;i++)links[lines[i]].push(faces[i]);
const canvas=$('model'), ctx=canvas.getContext('2d');
const px=new Float64Array(meta.vertices),py=px.slice(),pz=px.slice();
const centerOf=box=>box[0].map((v,k)=>(v+box[1][k])/2);
const rad=Math.PI/180, clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
const textures={};
let W,H,zoom=1,scale,baseScale,center=centerOf(meta.world_bounds),yaw=0,pitch=0;
let right,up,front,zbuf,idbuf,frame,scheduled=false;
let selected=new Set(), locked=new Set(), seams=new Set(data.seams), current=-1;
let neighborhood=null,issueFaces=null;
let solo=false, wire=false, risk=false, material='gray', anchor=-1;
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const point=v=>[xyz[v*3],xyz[v*3+1],xyz[v*3+2]];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const normal=f=>Array.from(normals.subarray(f*3,f*3+3));
const visible=f=>neighborhood?neighborhood.has(f):!solo||selected.has(f);
const span=Math.max(...sub(meta.world_bounds[1],meta.world_bounds[0]));
function project(){
  const cy=Math.cos(yaw*rad),sy=Math.sin(yaw*rad),cp=Math.cos(pitch*rad),sp=Math.sin(pitch*rad);
  right=[cy,sy,0];up=[-sy*sp,cy*sp,cp];front=[sy*cp,-cy*cp,sp];
  scale=baseScale*zoom;
  for(let v=0;v<px.length;v++){
    const x=xyz[3*v]-center[0],y=xyz[3*v+1]-center[1],z=xyz[3*v+2]-center[2];
    px[v]=W*.5+(cy*x+sy*y)*scale;
    py[v]=H*.5-(-sy*sp*x+cy*sp*y+cp*z)*scale;
    pz[v]=front[0]*x+front[1]*y+sp*z;
  }
}
function fit(group){
  if(!group?.size){center=centerOf(meta.world_bounds);zoom=1;return}
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x);
  for(const f of group)for(let l=starts[f];l<starts[f+1];l++){
    const v=verts[l]*3;
    for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],xyz[v+k]);hi[k]=Math.max(hi[k],xyz[v+k])}
  }
  center=centerOf([lo,hi]);
  zoom=clamp(Math.min(W,H)*.65/(baseScale*Math.max(...sub(hi,lo))),.2,400);
}
function invalidate(){
  if(!scheduled){scheduled=true;requestAnimationFrame(draw)}
}
function draw(){
  scheduled=false;
  project();
  const buf=frame.data,defaultTex=textures[material==='light'?'paint':material];
  buf.fill(0);zbuf.fill(-Infinity);idbuf.fill(-1);
  const tint=new Uint8Array(meta.faces);
  for(const f of locked)tint[f]=2;
  for(const f of selected)tint[f]=1;
  if(neighborhood)for(const f of issueFaces)if(!tint[f])tint[f]=3;
  if(risk){for(const f of bad)tint[f]=3;for(const f of errors)tint[f]=3}
  const rgb=[[0,0,0],[66,223,194],[255,201,69],[255,83,74]];
  for(let i=0;i<tris.length;i+=3){
    const l=tris[i],m=tris[i+1],n=tris[i+2],f=faces[l];
    if(!visible(f))continue;
    const tex=slots?(material==='gray'?null:textures[slots[f]]):defaultTex;
    const a=verts[l],b=verts[m],c=verts[n],x=px[a],y=py[a],bx=px[b]-x,by=py[b]-y,cx=px[c]-x,cy=py[c]-y;
    const det=bx*cy-by*cx;
    if(Math.abs(det)<1e-10)continue;
    const x0=Math.max(0,Math.ceil(Math.min(x,px[b],px[c])-.5)),x1=Math.min(W-1,Math.floor(Math.max(x,px[b],px[c])-.5));
    const y0=Math.max(0,Math.ceil(Math.min(y,py[b],py[c])-.5)),y1=Math.min(H-1,Math.floor(Math.max(y,py[b],py[c])-.5));
    if(x0>x1||y0>y1)continue;
    const nx=normals[f*3],ny=normals[f*3+1],nz=normals[f*3+2];
    const facing=nx*front[0]+ny*front[1]+nz*front[2],side=nx*right[0]+ny*right[1];
    const sky=nx*up[0]+ny*up[1]+nz*up[2];
    const shade=.32+.56*Math.max(0,(facing*.78+sky*.48-side*.36)*Math.sign(facing))+.12*Math.abs(facing);
    const base=rgb[tint[f]],red=tint[f]?base[0]:210,green=tint[f]?base[1]:222,blue=tint[f]?base[2]:229;
    for(let j=y0;j<=y1;j++)for(let k=x0;k<=x1;k++){
      const rx=k+.5-x,ry=j+.5-y,s=(rx*cy-ry*cx)/det,t=(ry*bx-rx*by)/det,h=1-s-t;
      if(s< -1e-9||t< -1e-9||h< -1e-9)continue;
      const z=pz[a]*h+pz[b]*s+pz[c]*t,idx=j*W+k;
      if(z<=zbuf[idx])continue;
      zbuf[idx]=z;idbuf[idx]=f;
      const p=idx*4;
      if(tex&&uv&&!tint[f]){
        const u=uv[l*2]*h+uv[m*2]*s+uv[n*2]*t,v=uv[l*2+1]*h+uv[m*2+1]*s+uv[n*2+1]*t;
        const q=(clamp(Math.floor((1-v)*tex.height),0,tex.height-1)*tex.width+clamp(Math.floor(u*tex.width),0,tex.width-1))*4;
        const light=material==='light'?shade:1;
        buf[p]=tex.data[q]*light;buf[p+1]=tex.data[q+1]*light;buf[p+2]=tex.data[q+2]*light;
      }else{buf[p]=red*shade;buf[p+1]=green*shade;buf[p+2]=blue*shade}
      buf[p+3]=255;
    }
  }
  if(wire)for(let i=W;i<idbuf.length;i++){
    if(idbuf[i]!==-1&&(idbuf[i]!==idbuf[i-1]||idbuf[i]!==idbuf[i-W])){
      for(let j=0;j<3;j++)buf[4*i+j]*=.36;
    }
  }
  ctx.putImageData(frame,0,0);
  if(risk)for(let e=0;e<links.length;e++){
    if(links[e].length!==2||winding.has(e))line(e,links[e].length===1?'#63baff':'#ff675a',1.7);
  }
  if(current>=0&&visible(current))for(let i=starts[current];i<starts[current+1];i++)line(lines[i],'#ffffff',1.5);
  for(const e of seams)line(e,'#ff715e',2.8);
  if(anchor>=0){
    ctx.beginPath();ctx.arc(px[anchor],py[anchor],5,0,2*Math.PI);ctx.fillStyle='#ffce47';ctx.fill();
  }
  $('cam').textContent='正交  '+Math.round(yaw)+'° / '+Math.round(pitch)+'°　'+zoom.toFixed(1)+'×';
  for(const b of document.querySelectorAll('[data-view]'))b.classList.toggle('on',b.dataset.view===yaw+','+pitch);
  if(uv)drawAtlas();
}
// Test the two sides of each edge against the actual visible faces, not an X-ray overlay.
function line(e,color,width){
  const a=edges[2*e],b=edges[2*e+1],x=px[a],y=py[a],dx=px[b]-x,dy=py[b]-y;
  if(Math.min(x,px[b])>W||Math.max(x,px[b])<0||Math.min(y,py[b])>H||Math.max(y,py[b])<0)return;
  const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)));
  ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=width;
  let active=false;
  for(let j=0;j<=steps;j++){
    const u=x+dx*j/steps,v=y+dy*j/steps;
    if(u<0||v<0||u>=W||v>=H){active=false;continue}
    const pos=Math.floor(v)*W+Math.floor(u),ls=links[e];
    const hit=ls.includes(idbuf[pos])||ls.includes(idbuf[pos+1])||ls.includes(idbuf[pos-1])||
        ls.includes(idbuf[pos+W])||ls.includes(idbuf[pos-W]);
    if(hit){if(active)ctx.lineTo(u,v);else ctx.moveTo(u,v)}
    active=hit;
  }
  ctx.stroke();
}
function hitsAt(x,y,atlas=false){
  const hits=new Map();
  for(let i=0;i<tris.length;i+=3){
    const l=tris[i],m=tris[i+1],n=tris[i+2],f=faces[l];
    if(!visible(f)||(atlas&&slots&&slots[f]!==activeSlot()))continue;
    const a=verts[l],b=verts[m],c=verts[n];
    const ax=atlas?uv[2*l]:px[a],ay=atlas?uv[2*l+1]:py[a];
    const bx=(atlas?uv[2*m]:px[b])-ax,by=(atlas?uv[2*m+1]:py[b])-ay;
    const cx=(atlas?uv[2*n]:px[c])-ax,cy=(atlas?uv[2*n+1]:py[c])-ay;
    const det=bx*cy-by*cx;
    if(!det)continue;
    const s=((x-ax)*cy-(y-ay)*cx)/det,t=((y-ay)*bx-(x-ax)*by)/det;
    if(s< -1e-8||t< -1e-8||s+t>1+1e-8)continue;
    const depth=pz[a]*(1-s-t)+pz[b]*s+pz[c]*t;
    if(!hits.has(f)||depth>hits.get(f).depth)hits.set(f,{f,depth});
  }
  return [...hits.values()].sort((a,b)=>b.depth-a.depth);
}
function resize(){
  W=canvas.width=Math.max(1,Math.round(canvas.clientWidth));
  H=canvas.height=Math.max(1,Math.round(canvas.clientHeight));
  baseScale=.79*Math.min(W,H)/span;
  frame=ctx.createImageData(W,H);zbuf=new Float64Array(W*H);idbuf=new Int32Array(W*H);
  invalidate();
}
function drawAtlas(){
  const a=$('atlas'),g=a.getContext('2d'),size=a.width;
  g.clearRect(0,0,size,size);
  const image=textures[slots?activeSlot():material==='light'?'paint':material]?.img;
  if(image){g.globalAlpha=.35;g.drawImage(image,0,0,size,size);g.globalAlpha=1}
  g.lineWidth=1.25;g.strokeStyle='#c7dce6';
  const slot=activeSlot();
  for(let f=0;f<meta.faces;f++){
    if(!visible(f)||(slots&&slots[f]!==slot))continue;
    g.beginPath();
    for(let i=starts[f];i<starts[f+1];i++)g.lineTo(uv[i*2]*size,(1-uv[i*2+1])*size);
    g.closePath();
    if(selected.has(f)||errors.has(f)){
      g.fillStyle=selected.has(f)?'#48efd3bd':'#fa5647cc';g.fill();
    }
    g.stroke();
  }
}
