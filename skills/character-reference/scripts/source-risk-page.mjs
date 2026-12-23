import fs from 'node:fs';
import path from 'node:path';
import { ensure, observationFields } from './recipes.mjs';
import { inside, save } from './project-io.mjs';
import { marks, modes, labels } from './source-risk.mjs';

const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const line=(label,value)=>value?'<p><b>'+esc(label)+'</b>'+esc(value)+'</p>':'';
export function exportRiskPage(ctx,r,out){
  const file=path.resolve(out),dir=path.dirname(file);
  ensure(/\.html$/i.test(file)&&fs.realpathSync.native(dir)===dir,'请在实际目录另存新的 .html 文件。');
  const src=path.relative(dir,inside(ctx.dir,r.source.file));
  ensure(!path.isAbsolute(src),'评估页需与原画在同一驱动器。');
  const url=src.split(path.sep).map(encodeURIComponent).join('/');
  const {w,h}=r.source;
  const positions=Object.entries(marks).map(([k,n])=>'<div>'+n+'<strong>'+(r.marks[k]===null?'未定':r.marks[k]+' px')+'</strong></div>').join('');
  const guides=Object.entries(marks).filter(([k])=>r.marks[k]!==null).map(([k,n])=>
    '<span class="guide" style="top:'+100*r.marks[k]/h+'%"><i>'+n+'</i></span>').join('');
  const colors=r.samples.map((s,i)=>'<button class="sample" data-id="'+i+'" aria-pressed="false"><i style="background:'+(s.hex??'transparent')+'"></i><span>'+
    esc(s.part)+' · '+s.tone+' <small>'+s.x+', '+s.y+'</small></span><code>'+esc(s.hex??s.reason)+'</code></button>').join('');
  const points=r.samples.map((s,i)=>'<span class="dot" id="d'+i+'" style="top:'+100*(s.y+.5)/h+'%;left:'+100*(s.x+.5)/w+'%"></span>').join('');
  const cards=r.checks.map((c,i)=>'<article><h3><small>0'+(i+1)+'</small>'+c.title+'<em class="'+c.state+'">'+labels[c.state]+'</em></h3>'+
    line('可见与边界',c.visible)+line('推定',c.inferred)+line('作者决定',c.decision)+line('依据',c.basis)+
    line('暂缓 '+c.affects.join('、'),c.question)+(!c.visible?line('档案线索',c.hints.join('、')):'')+
    '<footer>'+c.action+'</footer></article>').join('');
  const facts=Object.entries(r.observations).map(([k,v])=>line(observationFields[k],v)).join('');
  const html=`<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>DAPS · ${esc(r.name)} · 母图评估</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#111214;color:#eeeff2;font:15px/1.7 "Segoe UI","Microsoft YaHei",sans-serif}
header,main{max-width:1190px;margin:auto;padding:20px 30px}header,.controls,h3,.sample{display:flex;align-items:center;gap:14px}
header{border-bottom:1px solid #333638}header b{font:bold 26px Arial;color:#ffda44;letter-spacing:-1px}
small,code{color:#abb1bd;font:13px/1.6 Consolas,monospace}header small,em,.controls button{margin-left:auto}
main{display:grid;grid-template-columns:minmax(280px,38%) 1fr;gap:38px}aside{align-self:start;position:sticky;top:12px}
button{font:inherit;background:#292c31;color:#ebedf1;cursor:pointer;border:1px solid #42454a;border-radius:8px;padding:4px 10px}
button:hover,button:focus-visible,button[aria-pressed=true]{border-color:#ffda44}button:focus-visible{outline:2px solid #ffda44}
figure{position:relative;margin:12px auto;width:min(100%,max(165px,calc((100vh - 350px) * ${(w/h).toFixed(5)})));font-size:12px}img{display:block;width:100%;border-radius:9px}
.guide{position:absolute;left:0;right:0;border-top:1px dashed #ffda44;pointer-events:none}.guide i{position:absolute;left:0;transform:translateY(-50%);color:#121315;background:#ffda44;padding:0 6px;font-style:normal;border-radius:3px}
.off .guide,.dot{display:none}.dot.on{display:block;position:absolute;transform:translate(-50%,-50%);width:15px;height:15px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 2px #17181b,0 0 0 5px #ffda44;pointer-events:none}
h1{font-size:32px;line-height:1.35;margin:6px 0}h2{font-size:20px;margin:24px 0 10px}h3{font-size:17px;margin:0 0 10px;gap:8px}
p{margin:7px 0;overflow-wrap:anywhere}p b{color:#ffe381;font-weight:500;margin-right:12px}article,details{background:#1c1e22;border:1px solid #34363d;padding:18px;margin:12px 0;border-radius:12px}summary{cursor:pointer}
em{font:13px "Microsoft YaHei",sans-serif;background:#343841;color:#d7dce3;padding:4px 10px;border-radius:5px}em.watch,.stop{color:#ffdf80;background:#393021}em.ask{color:#ffafa5;background:#402726}em.clear{color:#94dfc7;background:#1d3932}
footer{color:#aeb5c0;font-size:14px;border-top:1px solid #36383d;margin-top:12px;padding-top:10px}.muted{color:#b1b8c4;font-size:14px}.stop{padding:12px;border-radius:8px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;color:#bac0ca;font-size:13px}.grid div{background:#202126;border-radius:6px;padding:5px 10px}.grid strong{display:block;color:white;font-size:15px}
.swatches{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.sample{text-align:left;gap:9px;padding:9px}.sample i{width:24px;height:30px;flex:none;border-radius:5px}.sample small{display:block}.sample code{margin-left:auto;overflow-wrap:anywhere;min-width:0}
@media(max-width:850px){main{grid-template-columns:1fr;gap:18px}aside{position:static}header,main{padding:14px}figure{width:min(100%,320px)}h1{font-size:25px}}
@media(max-width:560px){.swatches{grid-template-columns:1fr}header small{font-size:11px}.controls{gap:5px;font-size:13px}}
figure.off .dot{display:none}@media(max-height:620px){aside{position:static}}
</style><header><b>DAPS</b>母图评估<small>00 / 0.1.3</small></header>
<main><aside><div class="controls"><code>00　${w} × ${h}</code><button id="toggle" aria-pressed="true">隐藏标记</button></div>
<figure><a href="${url}" target="_blank" rel="noopener"><img src="${url}" alt="${esc(r.name)} 00 原画"></a>${guides}${points}</figure>
<div class="grid">${positions}</div><p class="muted">${r.scale} 点击原画查看原尺寸。</p></aside>
<section><small>原画 SHA-256　${r.source.sha256.slice(0,12)}</small><h1>${esc(r.name)} · ${modes[r.intent]??'用途未指定'}</h1>
<p class="muted">按原画和观察记录核对。档案线索仅供定位，签收另记。</p>
${r.stale?'<p class="stop">档案已变，旧记录需复查。</p>':''}
${r.holds.map(v=>'<p class="stop">暂缓 '+esc(v.ids.join('、'))+'　'+esc(v.reason)+'</p>').join('')}
<h2>六项检查</h2>${cards}
${colors?'<h2>原画取色</h2><p class="muted">选择色样定位原像素。保留环境光，不能直接当作材质固有色。</p><div class="swatches">'+colors+'</div>':''}
<details><summary>原档案 · 观察、推定与设计要求</summary>${facts}${r.inferred.map(v=>line('推定',v)).join('')}${r.choices.map(v=>line('档案要求，另核来源',v)).join('')}</details>
<footer>本地核对用 · 评估页不写回角色项目。换图或改档案后重新导出。</footer></section></main>
<script>
const fig=document.querySelector('figure'),toggle=document.getElementById('toggle');
toggle.onclick=()=>{const off=fig.classList.toggle('off');toggle.textContent=off?'显示标记':'隐藏标记';toggle.setAttribute('aria-pressed',String(!off))};
document.querySelectorAll('.sample').forEach(b=>b.onclick=()=>{
 const was=b.getAttribute('aria-pressed')==='true';
 document.querySelectorAll('.sample').forEach(s=>s.setAttribute('aria-pressed','false'));
 document.querySelectorAll('.dot').forEach(d=>d.classList.remove('on'));
 if(!was){if(fig.classList.contains('off'))toggle.click();document.getElementById('d'+b.dataset.id).classList.add('on');b.setAttribute('aria-pressed','true');
 if(matchMedia('(max-width:850px)').matches)fig.scrollIntoView({block:'center'});}
});
</script></html>`;
  save(dir,path.basename(file),html);
}
