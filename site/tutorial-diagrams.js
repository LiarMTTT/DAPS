// Small self-contained studies. SVG geometry is in view coordinates unless noted.
(() => {
  'use strict';
  const ink='#293546',slate='#8593a4',light='#f7f8f6',accent='#ed603a',teal='#168377',mint='#afe9d9',blue='#9dcbff',violet='#baa5fa',gold='#ffdb61';
  const xy=([x,y])=>x.toFixed(2)+','+y.toFixed(2);
  const line=(a,b,c=ink,w=1.4,dash='')=>'<line x1="'+a[0]+'" y1="'+a[1]+'" x2="'+b[0]+'" y2="'+b[1]+'" stroke="'+c+'" stroke-width="'+w+'" stroke-dasharray="'+dash+'"/>';
  const mark=(a,c=accent,r=4)=>'<circle cx="'+a[0]+'" cy="'+a[1]+'" r="'+r+'" fill="'+c+'" stroke="'+light+'" stroke-width="1.1"/>';
  const text=(a,t,c=ink,size=11,pos='middle')=>'<text x="'+a[0]+'" y="'+a[1]+'" fill="'+c+'" text-anchor="'+pos+'" font-size="'+size+'" font-weight="600">'+t+'</text>';
  const path=(d,c=ink,w=1.5,fill='none',dash='')=>'<path d="'+d+'" stroke="'+c+'" stroke-width="'+w+'" stroke-linejoin="round" stroke-linecap="round" fill="'+fill+'" stroke-dasharray="'+dash+'"/>';
  const poly=(pts,f=light,c=ink,w=1.35)=>path('M'+pts.map(xy).join('L')+'Z',c,w,f);
  const trace=(pts,c=ink,w=1.6,dash='')=>path('M'+pts.map(xy).join('L'),c,w,'none',dash);
  const circle=(p,r,f='none',c=ink,w=1.4)=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+r+'" fill="'+f+'" stroke="'+c+'" stroke-width="'+w+'"/>';
  const many=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
  const sample=(n,fn)=>Array.from({length:n+1},(_,i)=>fn(i/n,i));
  const at=(cx,cy,r,t)=>[cx+r*Math.cos(t),cy+r*Math.sin(t)];
  const arrow=(a,b,c=accent)=>{
    const angle=Math.atan2(b[1]-a[1],b[0]-a[0]);
    return line(a,b,c,2)+poly([b,at(...b,7,angle+2.64),at(...b,7,angle-2.64)],c,c);
  };
  function diagram(label,choices,initial,draw) {
    const lab=document.createElement('figure');
    lab.className='demolab';
    lab.innerHTML='<figcaption></figcaption><svg viewBox="0 0 360 168" role="img"></svg><div class="demo-input"></div><p class="demo-note" aria-live="polite"></p>';
    lab.querySelector('figcaption').textContent=label;
    const svg=lab.querySelector('svg'),toolbar=lab.querySelector('.demo-input'),out=lab.querySelector('p');
    const render=v=>{
      const [linework,desc,output]=draw(v);
      svg.innerHTML=linework;
      svg.setAttribute('aria-label',label+'。'+desc);
      out.textContent=desc;
      toolbar.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(v===i)));
      if(toolbar.querySelector('output'))toolbar.querySelector('output').textContent=output??v;
    };
    if(Array.isArray(choices)){
      for(const [i,name] of choices.entries()){
        const b=document.createElement('button');
        b.type='button';
        b.textContent=name;
        b.onclick=()=>render(i);
        toolbar.append(b);
      }
    } else {
      const slider=document.createElement('input');
      slider.type='range';
      slider.setAttribute('aria-label',choices.label);
      slider.min=choices.min;slider.max=choices.max;slider.step=choices.step||1;
      slider.value=initial;
      slider.oninput=()=>render(slider.valueAsNumber);
      const value=document.createElement('output');
      const span=document.createElement('b');span.textContent=choices.label;
      toolbar.append(span,slider,value);
    }
    render(initial);
    return lab;
  }
  const labs={
    'basics-1':()=>diagram('拆开一个纸盒',['顶点','边','面','去顶盖'],0,i=>{
      const v=[[42,52],[113,22],[188,47],[115,78],[42,121],[113,91],[188,116],[115,147]];
      const es=[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
      let s=poly([v[0],v[3],v[7],v[4]],i===2?gold:'#d4e4f7')+poly([v[2],v[3],v[7],v[6]],'#a5c6e2');
      s+=poly(v.slice(0,4),i===3?'#5f7180':light);
      if(i===3)s+=line(v[1],[113,77],'#b7cadf');
      s+=es.map(([a,b])=>line(v[a],v[b],i===1?accent:ink,i===1?2.8:1.4,a===5||b===5?'4 3':'')).join('');
      s+=v.map((p,k)=>mark(p,i===0?accent:ink,i===0?4.9:2.5)).join('');
      const rows=['个顶点','条边','张面'];
      s+=many(3,j=>text([225,56+j*32],[8,12,i===3?5:6][j]+' '+rows[j],i===j||i===3&&j===2?accent:ink,16,'start'));
      return [s,['橙色标出八个角，虚线交点处是被盒子挡住的后角。','上下各四条，再加四条立边。虚线表示遮住的边。','黄色是一张面。正方形有四条边，和旁边的面共用其中一条。','顶面拿掉了。开口的边还连着四壁，所以仍有 8 个点和 12 条边。'][i]];
    }),
    'basics-2':()=>diagram('同一个杯子，两把尺子',{label:'倾斜角度',min:-50,max:50},29,v=>{
      const r=v*Math.PI/180,axis=[172,122],up=at(...axis,100,r-Math.PI/2);
      let s=many(14,i=>line([22+i*24,24],[22+i*24,154],'#e1e7ea',1))+many(6,i=>line([20,29+24*i],[340,29+24*i],'#e1e7ea',1));
      s+='<g transform="rotate('+v+' 172 122)">'+path('M196 64 C242 50 236 110 193 101',ink,6)+poly([[142,48],[202,48],[196,122],[148,122]],mint)+path('M142 48 Q172 59 202 48',ink)+'</g>';
      s+=arrow(axis,[172,18],ink)+arrow(axis,up,accent)+mark(axis)+text([112,19],'世界向上')+text([290,158],'橙线 · 局部轴',accent);
      return [s,'杯底圆点是原点。转动杯子，黑色的世界轴不动，橙色的局部轴跟着杯子转。',v+'°'];
    }),
    'basics-3':()=>diagram('两个一样大的纸杯',['正交','透视','只看剪影'],1,i=>{
      const cup=(x,y,f)=>{
        const p=a=>a.map(([a,b])=>[x+a*f,y+b*f]);const arr=p([[-36,-40],[36,-40],[28,40],[-28,40]]);
        return '<g transform="translate('+x+','+y+') scale('+f+')">'+path('M27 -23 C73 -33 68 19 28 19',ink,8)+'</g>'+poly(arr,i===2?ink:mint,ink,2);
      };
      return [line([25,153],[338,i===1?86:153],slate,1.4,'5 3')+line([25,24],[338,i===1?64:24],slate,1.4,'5 3')+cup(90,89,1.34)+cup(245,87,i===1?.56:1.34)+text([90,163],'近处')+text([245,163],'远处'),['同尺寸、同朝向的杯子，在图上等大。','远处的杯子投影更小。先判断取景距离，再改模型比例。','看杯耳里的白色空隙。这里的负形，也能告诉你杯耳是否挤得太紧。'][i]];
    }),
    'basics-4':()=>diagram('杯壁的八个面，改变着色',['平直着色','平滑着色','查看法线'],0,i=>{
      let s='';
      const lum=t=>Math.round(116+114*Math.cos(t-.48));
      for(let k=0;k<8;k++){
        const a=(k/8-.5)*Math.PI,b=a+Math.PI/8,f=t=>[180+125*Math.sin(t),53+17*Math.cos(t)];
        const n=i===1?32:1;
        for(let m=0;m<n;m++){
          const u=a+(b-a)*m/n,v=a+(b-a)*(m+1)/n,p=f(u),q=f(v),l=lum((u+v)/2);
          const c='rgb('+[Math.max(36,l*.63),Math.max(55,l*.98),Math.max(78,l+22)].join(',')+')';
          s+=poly([p,q,[q[0],q[1]+62],[p[0],p[1]+62]],c,c,.65);
        }
        s+=line(f(a),f(b),ink,1.4)+line([f(a)[0],f(a)[1]+62],[f(b)[0],f(b)[1]+62],ink,1.4);
        if(i===2){const m=(a+b)/2,p=f(m);s+=arrow(p,[p[0]+26*Math.sin(m),p[1]-32*Math.cos(m)],accent);}
      }
      return [s+text([180,154],'截面示意  /  几何轮廓保持不变'),['每一块面的亮度分开计算，可以数出分区。','亮度连在一起了。看看上下两圈轮廓，原来的折角一个也没消失。','橙色方向表示各面法线在图中的投影。法线决定一块面朝向哪里。'][i]];
    }),
    'basics-5':()=>diagram('同样四个角，两种分割',['连接 A–C','连接 B–D'],0,i=>{
      const p=[[42,65],[167,23],[290,90],[148,137]];
      const f=i?[[0,1,3],[1,2,3]]:[[0,1,2],[0,2,3]];
      return [f.map((arr,k)=>poly(arr.map(a=>p[a]),[mint,blue][k])).join('')+line(p[i],p[i+2],accent,3)+p.map(([x,y],j)=>text([x,y+[3,-9,4,19][j]],'ABCD'[j],ink,13,['end','middle','start','middle'][j])).join(''), '橙色线换了方向。四个顶点不共面时，实际折痕也会换方向。两种切法都得到 2 个三角形。'];
    }),
    'basics-6':()=>diagram('同一台相机，按部件选方法',['机身 · Poly','握把 · SubD','镜筒 · NURBS'],0,i=>{
      let s=path('M48 54 H135 L150 33 H203 L220 54 H309 V138 H48Z',ink,2,i===0?violet:'#d7e0eb');
      s+=path('M59 54 C52 68 49 117 62 138 H97 Q110 87 99 54Z',ink,1.6,i===1?blue:light);
      s+=circle([183,96],51,i===2?mint:light,ink,2)+circle([183,96],43,ink)+circle([183,96],32,'#546584')+circle([172,87],12,'#a1d7ed')+circle([274,72],7,light);
      s+=line([65,45],[88,45],ink,6)+line([240,45],[276,45],ink,6)+line([162,45],[194,45],ink,7);
      return [s,['方壳需要控制开孔和三角面数，直接编辑多边形网格很方便。','握把表面要圆顺，编辑粗网格，边调边看细分预览。','镜筒需要准确半径时，先做精确圆弧。交给实时引擎前再决定网格密度。'][i]];
    }),
    'poly-1':()=>window.createGeometryLab('poly'),
    'poly-2':()=>diagram('做一块有凹槽的面板',['原面','内插','向内挤出','倒角'],1,i=>{
      const s=poly([[27,24],[333,24],[333,143],[27,143]],'#c8d6ea')+
        (i>0?poly([[68,52],[292,52],[292,115],[68,115]],i===1?gold:'#556583')+line([27,24],[68,52])+line([333,24],[292,52])+line([333,143],[292,115])+line([27,143],[68,115]):'')+
        (i>1?poly([[85,69],[292,69],[292,115],[85,115]],mint)+line([68,52],[85,69])+line([85,115],[68,115],ink):'')+
        (i===3?path('M63 119 V47 H297 V119 H63',accent,5)+path('M61 118 H298 V46',light,2):'');
      return [s,['从平面开始。外框四角会保留。','先框定凹槽大小。黄色中间仍与外框齐平。','把中央面往里推，深色带表示新生成的侧壁。','给槽口转折处加一圈窄倒角。用斜光查看高光宽度是否均匀。'][i]];
    }),
    'poly-3':()=>diagram('网格里的一圈线',['循环边','面环','边环选择'],0,i=>{
      const vs=(r,k)=>at(180,84,r,Math.PI*k/8);
      let s=circle([180,84],26,ink);
      for(let k=0;k<16;k++)for(let j=0;j<3;j++){
        const r=26+j*16;
        s+=poly([vs(r,k),vs(r+16,k),vs(r+16,k+1),vs(r,k+1)],i===1&&j===1?gold:'#d7e4f0',ink,1);
      }
      s+=many(16,k=>i===0?line(vs(42,k),vs(42,k+1),accent,3):i===2?line(vs(42,k),vs(58,k),accent,3):'');
      return [s,['橙线首尾相连，能沿一圈走回起点。这是 Edge Loop。','两圈边之间，整圈黄色的面排成一条带。这是 Face Loop。','橙色短边彼此分开，像梯子的横档，在连续四边面里互为对边。这是 Edge Ring。'][i]];
    }),
    'poly-4':()=>diagram('数边，再数三角形',{label:'边数',min:3,max:10},5,n=>{
      const p=Array.from({length:n},(_,k)=>at(107,84,68,-Math.PI/2+k*2*Math.PI/n));
      return [poly(p,violet)+many(n-3,k=>line(p[0],p[k+2],ink,1.5,'4 3'))+p.map(a=>mark(a)).join('')+text([261,68],n===3?'Tri · 三角面':n===4?'Quad · 四边面':'N-gon · 多边面',ink,14)+text([261,105],(n-2)+' 个三角形',teal,17),'对这张凸多边形面，从同一顶点画出不相交的对角线。n 条边可以切成 n − 2 个三角形。'];
    }),
    'poly-5':()=>diagram('看看弯折外侧与内侧',{label:'弯曲分段',min:1,max:8},3,n=>{
      const joint=(r,t)=>at(146,127,r,t*Math.PI/2-Math.PI/2);
      let s=poly([[44,24],...sample(n,t=>joint(103,t)),[249,155],[195,155],...sample(n,t=>joint(49,1-t)),[44,78]],'#d4e5f4');
      s+=many(n+1,j=>line(joint(103,j/n),joint(49,j/n),ink,1.2))+trace(sample(n,t=>joint(103,t)),accent,3.8)+trace(sample(n,t=>joint(49,t)),teal,3.8);
      return [s+text([291,40],'外侧拉伸',accent)+text([115,109],'内侧挤压',teal),'同样弯 90°，外侧每段要跨更长距离。多给几圈可以分摊折角，实际效果还要结合蒙皮权重试姿。'];
    }),
    'poly-6':()=>diagram('一条亮边怎么形成？',['没有倒角','窄倒角','宽倒角'],1,i=>{
      const a=[38,72],d=[295,150],k=[0,14,44][i],b=[295-k,72],c=[295,72+k];
      return [poly([a,b,c,d,[38,150]],'#c9dbed')+arrow([121,72],[121,24])+arrow([295,131],[337,131])+(i?line(b,c,gold,6)+arrow([(b[0]+c[0])/2,(b[1]+c[1])/2],[321-k/2,46+k/2],accent):'')+text([122,116],'机壳截面'),'橙色箭头是面朝向。'+(i?'倒角多出一个朝向，能在灯光下形成细亮边。观察高光前先检查倒角有没有夹到一起。':'垂直于彼此的两张平面直接相接，几何上没有中间那一小段反光面。')];
    }),
    'subd-1':()=>window.createGeometryLab('subd'),
    'subd-2':()=>diagram('把一张四边面分成四块',['旧顶点','面点','边点','连成新网格'],1,i=>{
      const p=[[45,24],[175,24],[175,144],[45,144]],center=[110,84];
      const mids=p.map(([x,y],j)=>[(x+p[(j+1)%4][0])/2,(y+p[(j+1)%4][1])/2]);
      let s=poly(p,'#dce9f5')+p.map(a=>mark(a,i===0?accent:ink,4)).join('');
      if(i>=3)s+=mids.map(m=>line(m,center,teal,2)).join('');
      if(i>=1)s+=mark(center,i===1?accent:teal,5.5);
      if(i>=2)s+=mids.map(m=>mark(m,accent,4.8)).join('');
      s+=text([267,65],['8 个原角点','＋ 6 个面点','＋ 12 个边点','共 26 个顶点'][i],ink,15)+text([267,98],i===3?'24 张四边面':'立方体合计',teal,13);
      return [s,'左图展开一个面的连接关系，用中点示意。实际闭合立方体的旧顶点和新边点会依相邻面位置一起内移。'];
    }),
    'subd-3':()=>diagram('支撑线间距与过渡宽度',{label:'支撑线距',min:4,max:92},52,gap=>{
      // Uniform cubic B-spline profile of a regular extruded quad strip.
      const pts=[[3,36],[42,36],[233-gap,36],[233,36],[233,36+gap],[233,154],[233,243]];
      const curve=sample(140,t=>spline(pts,3,[0,1,2,3,4,5,6,7,8,9,10],t*3.96+3));
      let s=trace(pts.slice(1,-1),slate,1.6,'5 4')+trace(curve,teal,4)+mark(pts[2])+mark(pts[4])+mark(pts[3],ink,4.6);
      s+=text([80,87],'橙点 · 两侧支撑',accent)+text([80,107],'绿线 · 光滑截面',teal);
      return [s,'规则四边带的三次样条截面。支撑点越靠近原折角，弯曲过渡区通常越窄。',gap+' 格'];
    }),
    'subd-4':()=>diagram('同一条边的折痕示意',['光滑','半锐','全锐'],1,i=>{
      const r=[94,32,0][i];
      let s=path('M41 28 H239 V147',slate,1.6,'none','5 5')+path('M41 28 H'+(239-r)+' Q239 28 239 '+(28+r)+' V147',teal,4)+mark([239,28]);
      s+=text([104,90],['0 · 光滑','中间值 · 半锐','1 · 全锐'][i],ink,14);
      return [s,'截面示意，按 Blender 常见的 0–1 刻度理解。实际形状还取决于软件、细分规则、相邻边与级别。'];
    }),
    'subd-5':()=>diagram('一个点上接了几条边？',{label:'价数',min:3,max:8},5,n=>{
      const c=[105,84],chunk=(j,r=55)=>at(...c,r,Math.PI*2*j/n);
      let s=many(n,i=>poly([c,chunk(i),chunk(i+.5,76),chunk(i+1)],i%2?blue:'#cbe6fb'));
      return [s+mark(c)+text([265,68],n+' 条边',ink,18)+text([265,96],n===4?'规则四价点':'非常规顶点',teal,13),n===4?'四边网格内部的常规十字路口。继续看附近的面间距是否均匀。':'这处内部顶点改变了布线走向。平面上可能看不出问题，换到弧面要用移动高光检查。'];
    }),
    'subd-6':()=>diagram('面数按级别增长',{label:'均匀细分',min:0,max:5},2,v=>{
      const n=2**v,faces=500*4**v;
      const linework=many(n+1,j=>line([29+125*j/n,20],[29+125*j/n,145],teal,1)+line([29,20+125*j/n],[154,20+125*j/n],teal,1));
      return [linework+text([252,50],'起始 500 张四边面')+text([252,86],faces.toLocaleString('zh-CN')+' 面',ink,19)+text([252,115],'转换后 '+(faces*2).toLocaleString('zh-CN')+' 个三角形',teal),'左侧表示原来的一张面，当前分为 '+4**v+' 张。右侧是整个模型数量。','L'+v];
    }),
    'nurbs-1':()=>diagram('拖动第三个控制点',{label:'控制点高度',min:-44,max:44},21,v=>{
      const points=[[19,114],[51,105],[95,66-v],[121,124],[165,80],[181,87],[248,93],[293,27],[338,32]];
      const knots=[0,0,0,0,1,2,3,4,5,6,6,6,6];
      const f=t=>spline(points,3,knots,t);
      const s=trace(points,slate,1.2,'4 4')+trace(sample(80,t=>f(t*3)),teal,3.6)+trace(sample(80,t=>f(3+3*t)),ink,3.2)+points.map((p,i)=>mark(p,i===2?accent:ink,i===2?6:3.1)).join('')+text([180,153],'绿色是可能受影响的范围，深色部分不动',teal);
      return [s,'这条三次曲线使用九个控制点，权重全为 1。拖动橙点，近处的绿线随它变化。',v+' 格'];
    }),
    'nurbs-2':()=>diagram('三次曲线的内部节点',['单重','双重','三重'],0,i=>{
      const m=i+1,knots=[0,0,0,0,...Array(m).fill(.5),1,1,1,1];
      const points=[[[19,119],[89,114],[180,19],[271,114],[341,119]],[[19,119],[86,116],[123,53],[232,53],[287,95],[341,119]],[[19,119],[74,119],[121,84],[180,29],[228,94],[274,119],[341,119]]][i];
      const f=t=>spline(points,3,knots,t);
      let s=trace(points,slate,1.2,'3 4')+trace(sample(160,f),teal,3)+points.map(p=>mark(p,slate,3)).join('')+mark(f(.5));
      s+=text([180,153],'m = '+m+'    至少保证 '+['C²','C¹','C⁰'][i],ink,13);
      return [s,['三次、单重，能保证到二阶导数连续。','双重时保证一阶导数连续，曲率可以有跳变。','三重时保证位置相接，允许出现折角。'][i]+'对比用的控制点已调整。单纯插入保形节点不会凭空折弯曲线。'];
    }),
    'nurbs-3':()=>window.createGeometryLab('nurbs'),
    'nurbs-4':()=>diagram('裁剪前后的底层曲面',['U 方向','V 方向','裁出孔口','看底层'],0,i=>{
      const point=(u,v)=>[48+230*u+29*v,38+93*v+43*((u-.5)**2-.2)+14*Math.sin(2*u+v)];
      const grid=()=>many(13,k=>trace(sample(40,t=>point(k/12,t)),i===1?teal:slate,i===1?2:1))+many(7,k=>trace(sample(40,t=>point(t,k/6)),i===0?teal:slate,i===0?2:1));
      const p=point(.6,.54);
      let s=poly([...sample(40,t=>point(t,0)),...sample(10,t=>point(1,t)),...sample(40,t=>point(1-t,1)),...sample(10,t=>point(0,1-t))],'#d8ede9')+grid();
      if(i>1)s+=circle(p,25,i===2?light:'none',accent,2.4);
      return [s+text([174,161],['固定 V，沿 U 走','固定 U，沿 V 走','孔口内的部分被排除','原来的等参线仍在'][i]),'图中线条表示曲面参数方向。'+(i<2?'同一张曲面上，两个方向都能取出一族曲线。':'橙圈标出裁剪边。底层矩形参数域通常仍在，显示网格会沿孔口重新切分。')];
    }),
    'nurbs-5':()=>diagram('把两段轮廓接起来',['G0 · 接上','G1 · 接平','G2 · 接顺'],1,i=>{
      const left=t=>[180+t*144,108-58*t*t],right=t=>[180+t*144,108-(i===0?66*t:i===1?18*t*t:58*t*t)];
      const comb=(f,t)=>{
        const [x,y]=f(t);
        const d=(f(t+.001)[1]-f(t-.001)[1])/.288;
        const dd=(f(t-.001)[1]-2*y+f(t+.001)[1])/.000001;
        const c=-dd*.29/Math.pow(1+d*d,2);
        return line([x,y],[x+d*c,y-c],slate,1);
      };
      let s=many(17,k=>comb(left,-1+k/17)+comb(right,(k+1)/17))+trace(sample(50,t=>left(t-1)),ink,3)+trace(sample(50,right),teal,3)+mark(left(0));
      s+=text([180,140],['切线有夹角','方向相同，曲率突变','方向与曲率都接上'][i],ink,13);
      return [s,'橙点是接缝，短线的长度表示曲率大小。'+['只保证两段碰在一起，接点可以有明显尖角。','接点处已经水平相接，左右短线的长度仍突然变化。','看接缝两边，连弯曲的快慢也平稳过渡。'][i]];
    }),
    'nurbs-6':()=>diagram('用直线段逼近一个圆',{label:'圆周段数',min:4,max:72},9,n=>{
      const c=[100,83],f=t=>at(...c,69,t*2*Math.PI/n-Math.PI/2);
      const e=50*(1-Math.cos(Math.PI/n));
      return [circle(c,69,mint,teal,2)+poly(Array.from({length:n},(_,i)=>f(i)),'#f7f8f6',ink,1.6)+line(f(0),f(1),accent,3)+text([265,57],'半径 50 mm')+text([265,86],'最大弦高误差')+text([265,118],e.toFixed(3)+' mm',teal,17),'青色是真圆，深色是网格边。增加段数，直边与圆弧的最大距离变小，几何代价也会上升。'];
    })
  };
  // de Boor evaluation of non-rational examples, with all weights 1.
  function spline(points,p,k,t){
    const n=points.length;
    let i=p;
    while(i<n-1&&t>=k[i+1])i++;
    const d=points.slice(i-p,i+1).map(pt=>pt.slice());
    for(let r=1;r<=p;r++)for(let j=p;j>=r;j--){
      const a=i-p+j,den=k[i+j-r+1]-k[a],f=den?(t-k[a])/den:0;
      d[j]=d[j-1].map((v,b)=>(1-f)*v+f*d[j][b]);
    }
    return d[p];
  }
  const materialIcon='<svg class="mat-symbol" viewBox="0 0 96 56" aria-hidden="true">'+circle([32,28],23,'#804d81','#eab1da')+path('M12 28 Q23 -3 47 19 Q28 16 24 39Z','none',0,'#f3c0ea')+circle([64,28],23,'#5b478c','#d0c7ff')+path('M48 14 Q69 -2 85 24 Q68 13 49 34Z','none',0,'#b8acfa')+path('M54 46 Q80 51 86 26 Q75 37 52 30Z','none',0,'#8071da')+circle([60,17],6,'white','none')+'</svg>';
  function material(id) {
    const figure=document.createElement('figure');
    figure.className='demolab swatches';
    figure.innerHTML='<figcaption>同一束光下，布、皮革与金属有什么区别？</figcaption><canvas width="720" height="238" role="img" aria-label="在同一灯光下比较三种材质"></canvas><div class="swatch-keys"><b>布料</b><b>皮革</b><b>金属</b></div><div class="demo-input modes"></div><label class="demo-input"><b>主光方向</b><input type="range" min="-70" max="70" step="1" value="-32"><output></output></label><p class="demo-note"></p>';
    const canvas=figure.querySelector('canvas'),ctx=canvas.getContext('2d');
    const input=figure.querySelector('input');
    let mode=id==='TA02'?0:id==='T05'?1:2;
    const clamp=x=>Math.max(0,Math.min(1,x));
    const srgb=x=>Math.round(255*(x<=.0031308?12.92*x:1.055*Math.pow(x,1/2.4)-.055));
    const render=()=>{
      const a=input.valueAsNumber*Math.PI/180;
      const l=[.9*Math.sin(a),.43589,.9*Math.cos(a)],h=[l[0],l[1],l[2]+1];
      const len=Math.hypot(...h);
      h.forEach((x,i)=>h[i]=x/len);
      const frame=ctx.createImageData(720,238);
      // Same base pigment. GGX distribution and Schlick Fresnel; intentionally simplified lighting.
      const pigment=[.55,.22,.095];
      for(let j=0;j<3;j++){
        const rough=[.83,.39,.24][j],a2=rough**4,metal=Number(j===2),k=(rough+1)**2/8;
        for(let y=0;y<212;y++)for(let x=0;x<212;x++){
          const nx=(x-105.5)/105,ny=(105.5-y)/105,nz2=1-nx*nx-ny*ny;
          if(nz2<0)continue;
          const nz=Math.sqrt(nz2);
          const nl=clamp(nx*l[0]+ny*l[1]+nz*l[2]),nh=clamp(nx*h[0]+ny*h[1]+nz*h[2]);
          const D=a2/(Math.PI*(nh*nh*(a2-1)+1)**2);
          const spec=D*nl/(4*(nz*(1-k)+k)*(nl*(1-k)+k));
          const band=nl<.23?.22:nl<.72?.65:1;
          const offset=((y+12)*720+x+14+j*240)*4;
          for(let ch=0;ch<3;ch++){
            const color=pigment[ch],F0=metal?color:.04;
            const F=F0+(1-F0)*(1-h[2])**5;
            const reflection=F0*(.16+.84*Math.pow(1-nz,2)+.9*Math.max(0,ny)*Math.abs(Math.sin(6*nz)));
            const real=(1-metal)*(1-F)*color*(.13+nl)+spec*F*2.2+reflection;
            const flat=color*band+(nh>.976?.18:0);
            const value=mode===0?flat:mode===1?real:(1-metal)*(1-F)*color*band+spec*F*2.2+reflection;
            frame.data[offset+ch]=srgb(clamp(value));
          }
          frame.data[offset+3]=255;
        }
      }
      ctx.putImageData(frame,0,0);
      figure.querySelector('output').textContent=input.value+'°';
      figure.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(mode===i)));
      figure.querySelector('p').textContent=['三球用相同的分色和笔触高光。先比较整体明暗，再换到混合模式，观察材质差别。','拖动主光，观察布面宽散的反光、皮革较集中的高光和金属的有色反射。','保留分段明暗，同时按材质改变反射。转动主光，检查亮部是否随光移动。'][mode]+' 这是简化光照示意，实际参数以目标软件回读为准。';
    };
    ['NPR 分色','PBR 反射','混合效果'].forEach((label,i)=>{
      const b=document.createElement('button');b.textContent=label;
      b.onclick=()=>{mode=i;render();};
      figure.querySelector('.modes').append(b);
    });
    input.oninput=render;
    render();
    return figure;
  }
  window.dapsDiagrams={materialIcon,material,lesson:id=>labs[id]()};
})();
