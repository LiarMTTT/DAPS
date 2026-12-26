// Local teaching diagrams. The values describe only this diagram, never a Blender scene.
(() => {
  'use strict';
  const make=(tag,cls,label)=>{
    const node=document.createElement(tag);
    if(cls)node.className=cls;
    if(label)node.textContent=label;
    return node;
  };
  const form='#196858', track='#8eaaa2', light='#d5ede4';
  const path=(d,fill='none',stroke=form,extra='')=>'<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" '+extra+'/>';
  const line=(ax,ay,bx,by,color=track,dash='4 3')=>'<line x1="'+ax+'" y1="'+ay+'" x2="'+bx+'" y2="'+by+'" stroke="'+color+'" stroke-dasharray="'+dash+'"/>';
  const text=(x,y,label,align='start',color=form)=>'<text x="'+x+'" y="'+y+'" font-size="11" text-anchor="'+align+'" fill="'+color+'">'+label+'</text>';
  const dot=(x,y,r=2.5)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+form+'"/>';
  const faceRanges=[
    ['下颌宽',-20,20,1,0,'%'],['眼距',-15,15,1,0,'%'],['口宽',-20,20,1,0,'%']
  ];
  function face([chin,eye,mouth]) {
    const jaw=38*(1+chin/100),sep=24*(1+eye/100),lip=17*(1+mouth/100);
    const outline=w=>'M150 13 C112 13 97 41 100 78 Q101 94 108 107 Q'+(150-w)+' 128 132 139 Q150 153 168 139 Q'+(150+w)+' 128 192 107 Q199 94 200 78 C203 41 188 13 150 13Z';
    const items=[
      path('M123 124 Q128 154 117 161 L90 172 M177 124 Q172 154 183 161 L210 172',light),
      path('M104 80 Q88 69 94 92 Q98 104 109 107 M196 80 Q212 69 206 92 Q202 104 191 107',light),
      path(outline(jaw),'#ecf7f3'),
      path(outline(38),'none',track,'stroke-dasharray="3 4"'),
      line(150,7,150,154),line(75,79,225,79),line(75,120,225,120),
      path('M149 84 L145 102 Q149 105 154 102 M145 127 Q150 129 155 127','none','#719c8d'),
      path('M'+(150-lip)+' 120 Q142 117 150 119 Q158 117 '+(150+lip)+' 120 Q150 125 '+(150-lip)+' 120Z','#fff'),
      line(133,115,133,125),line(167,115,167,125)
    ];
    for(const sign of [-1,1]){
      const x=150+sign*sep;
      items.push(
        '<g transform="translate('+x+',79) scale('+sign+',1)">'+
        path('M-13 1 Q-3 -10 13 -3 Q5 6 -8 4Z','white')+
        dot(0,0,3.9)+path('M-13 -12 Q3 -18 14 -13')+'</g>',
        line(150+sign*24,70,150+sign*24,88),
        dot(150+sign*lip,120,1.9)
      );
    }
    items.push(
      line(150-sep,55,150+sep,55,form,''),line(150-sep,53,150-sep,72),line(150+sep,53,150+sep,72),
      dot(150-sep,55,2),dot(150+sep,55,2),
      text(150,49,'眼距','middle'),line(73,120,150-lip,120,form,''),text(65,124,'口宽','end'),
      line(150+jaw*.5+15,124,227,139,form,''),text(231,143,'下颌'),
      line(9,15,30,15),text(35,19,'初始轮廓','start','#55766d'),
      line(232,15,253,15,form,''),text(258,19,'当前')
    );
    return items.join('');
  }
  const dimensions=[
    ['平足身高',150,190,1,172,' cm'],['髋高占比',50,59,.5,56,'%'],['膝高',45,61,1,56,' cm']
  ];
  const fixed=value=>Number(value.toFixed(2)).toString();
  function body([height,ratio,knee]) {
    const hip=height*ratio/100;
    const y=cm=>180-.85*cm,head=y(height),joint=y(hip),k=y(knee),shoulder=head+25;
    const trunk=joint-shoulder;
    const first=[
      line(39,180,253,180,form,''),line(39,head,163,head),line(144,joint,216,joint),
      line(144,k,216,k),line(144,head,144,180),line(58,head,58,180,form,''),dot(58,head),dot(58,180),
      text(65,head+4,'颅顶'),text(65,179,'平足'),text(49,(180+head)/2-6,'身高','end'),text(49,(180+head)/2+9,height+' cm','end'),
      text(222,joint-4,'髋关节'),text(222,joint+10,fixed(hip)+' cm'),text(222,k-4,'膝关节'),text(222,k+10,knee+' cm'),
      path('M141 '+(head+16)+'v6 l-13 4 Q124 '+(shoulder+3)+' 132 '+(shoulder+trunk*.58)+' L129 '+joint+' Q144 '+(joint+10)+' 159 '+joint+' L156 '+(shoulder+trunk*.58)+' Q164 '+(shoulder+3)+' 160 '+(shoulder+1)+' l-13 -4 v-6',light),
      '<ellipse cx="144" cy="'+(head+10)+'" rx="7.9" ry="10" fill="'+light+'" stroke="'+form+'" stroke-width="1.5"/>'
    ];
    for(const sign of [-1,1]){
      const gx=144+sign*9, kneeX=144+sign*12, ank=144+sign*14;
      first.push(
        path('M'+(144+sign*16)+' '+(shoulder+1)+' L'+(144+sign*27)+' '+(shoulder+24)+' L'+(144+sign*34)+' '+(shoulder+46),'none',form,''),
        dot(144+sign*27,shoulder+24,2.4),dot(144+sign*16,shoulder+1),
        '<path d="M'+gx+' '+joint+' L'+kneeX+' '+k+' L'+ank+' 175" stroke="'+light+'" fill="none" stroke-width="10" stroke-linejoin="round"/>',
        path('M'+gx+' '+joint+' L'+kneeX+' '+k+' L'+ank+' 175 l'+sign*6+' 4h'+(-sign*8)),
        dot(gx,joint,3),dot(kneeX,k,2.9),dot(ank,175,2.2)
      );
    }
    first.push(line(135,joint,153,joint,form,''),line(144,shoulder,144,joint));
    return first.join('');
  }
  window.createShapingLesson=id=>{
    const head=/^R04-H[234]$/.test(id);
    if(!head&&!/^R04-B[23]$/.test(id))return null;
    const block=make('details','shape-study');
    block.open=['R04-H2','R04-B2'].includes(id);
    const title=head?'脸型练习 · 改一处看一处':'身形练习 · 身高、髋高与膝位';
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox',head?'0 0 300 178':'0 0 300 190');
    svg.setAttribute('role','img');
    svg.setAttribute('aria-label',title);
    block.append(make('summary','',title),svg);
    const ranges=head?faceRanges:dimensions;
    const result=make('p','study-result');
    result.setAttribute('aria-live','polite');
    const inputs=ranges.map(([name,min,max,step,value,unit])=>{
      const label=make('label','study-control');
      const input=make('input');
      input.type='range';
      Object.assign(input,{min,max,step,value});
      input.setAttribute('aria-label',name);
      const out=make('output');
      label.append(make('span','',name),input,out);
      block.append(label);
      return {input,out,unit,value};
    });
    function draw() {
      const v=inputs.map(({input,out,unit})=>{
        const value=Number(input.value);
        out.textContent=(head&&value>0?'+':'')+value+unit;
        return value;
      });
      svg.innerHTML=(head?face:body)(v);
      if(head){
        result.textContent=({'R04-H2':'观察虚线与实线之间的距离。下颌收窄时，颅顶和眼球不应一起缩小。','R04-H3':'先只改眼距。真实模型中，睑缘与眼球需要一起复查，再做闭眼测试。','R04-H4':'只改口宽，观察嘴角移动。真实模型还需对照侧面和张口后的唇齿关系。'})[id];
      }else{
        const hip=v[0]*v[1]/100;
        result.textContent='髋高 '+v[0]+' × '+v[1]+'% = '+fixed(hip)+' cm。髋膝高差 '+fixed(hip-v[2])+' cm。调膝位时，髋高和脚底不变。';
      }
    }
    for(const {input} of inputs)input.oninput=draw;
    const reset=make('button','', '还原示例');
    reset.type='button';
    reset.onclick=()=>{for(const f of inputs)f.input.value=f.value;draw();};
    const foot=make('div','study-footer');
    foot.append(make('span','','只改变示意图，不修改模型'),reset);
    block.append(result,foot);
    draw();
    return block;
  };
})();
