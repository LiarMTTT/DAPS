// Illustrated course, index and full-size lessons share the same node IDs and pins as the map.
(() => {
  'use strict';
  window.createCourse=function(ui){
    const {$,$$,tag,button,icon,nodes,cardFor,navigate,read,persist,selectView,close,permalink,done,external}=ui;
    const pages=$('#pages'),scroller=$('.reader-scroll'),depth=$('#depth');
    const chapters=['basics','poly','subd','nurbs','controls','posing'].map(id=>nodes.get(id));
    const all=chapters.flatMap(g=>g.children);
    const core=[
      ['三维基础','从纸盒到杯子','先学会选点、量比例、看光影。'],
      ['Poly','多边形网格','直接编辑网格的点、边和面。比如沿眼眶铺一圈边，再调整眼睑闭合时的形状。'],
      ['SubD','细分曲面','用稀疏的网格控制光滑表面。试着给立方体加一级细分，看棱角怎样变圆。'],
      ['NURBS','非均匀有理 B 样条','用控制点和权重塑造曲线与曲面。比如制作壶口，调一个权重就能得到精确圆弧。']
    ];
    const names=['三维基础','Poly 多边形网格','SubD 细分曲面','NURBS 曲线与曲面','角色控件','表演与变形'];
    const guide=window.dapsControlGuide;
    let goalKey=read('controlGoal');
    if(!Object.hasOwn(guide.goals,goalKey))goalKey='';
    const selectedGoal=()=>guide.goals[goalKey];
    function goalPicker(change){
      const label=tag('label','control-pick'),select=tag('select');
      select.append(new Option('按我的项目选型',''));
      for(const [key,goal] of Object.entries(guide.goals))select.append(new Option(goal.name,key));
      select.value=goalKey;
      select.onchange=()=>{
        goalKey=select.value;
        persist('controlGoal',goalKey);
        for(const field of $$('.control-pick select'))field.value=goalKey;
        change();
      };
      label.append(tag('span','','内容方向'),select);
      return label;
    }
    function controlIntro(){
      const row=tag('section','control-intro'),copy=tag('div','control-copy');
      row.insertAdjacentHTML('afterbegin',window.branchIcon('controls'));
      copy.append(tag('h3','','角色控件'),tag('p','','让角色扶桌、握杯、转头。先选镜头，再试控件。'));
      row.append(copy,jump('start-course','按内容选控件',()=>learn(nodes.get('controls-1'))),
        jump('method-link','试试 IK / FK',()=>learn(nodes.get('controls-4'))),
        jump('method-link','检查已有绑定',()=>navigate(nodes.get('C03'))));
      return row;
    }
    const systemFor=phrase=>{
      const token=clean(phrase);
      if(token.length<2)return;
      const short={ue:['Unreal','Unreal Engine','UE5','Control Rig','Unreal Engine Control Rig'],hik:['HumanIK'],cat:['CAT'],arp:['ARP','Auto-Rig Pro'],biped:['Biped'],mgear:['mGear'],arkit:['ARKit'],metahuman:['MetaHuman'],vrm:['VRM']};
      return Object.keys(guide.systems).find(key=>
        [guide.systems[key].name,...(short[key]||[])].some(name=>clean(name)===token));
    };
    function openGuide(id,fromIndex=false){
      const isDirection=id.startsWith('route-'),key=id.slice(isDirection?6:7);
      if(isDirection){
        if(!Object.hasOwn(guide.goals,key))return false;
        goalKey=key;persist('controlGoal',key);ui.changeGoal();
      }else if(!id.startsWith('system-')||!Object.hasOwn(guide.systems,key))return false;
      learn(nodes.get('controls-1'),fromIndex);
      if(!isDirection){
        const finder=$('.control-finder',pages);
        $('.finder-bar button',finder).click();
        const row=$('[data-system="'+key+'"]',finder);
        row.open=true;
        $('summary',row).focus({preventScroll:true});
        row.scrollIntoView({block:'center'});
      }
      current=id;
      permalink(id);
      return true;
    }
    function controlFinder(){
      const wrap=tag('section','control-finder'),head=tag('div','finder-head'),example=tag('div','finder-example');
      const list=tag('div','finder-list'),bar=tag('div','finder-bar'),lead=tag('strong');
      let showAll=false;
      const switchList=button('show-map','',()=>{showAll=!showAll;draw();});
      const viewTask=key=>jump('term-go',key+' · '+nodes.get(key).title,()=>navigate(nodes.get(key)));
      const choose=goalPicker(()=>{
        showAll=false;draw();ui.changeGoal();
        current=goalKey?'route-'+goalKey:'learn-controls-1';
        permalink(current);
      });
      head.append(tag('h4','','按内容选方案'),choose);
      const guidance=tag('p','finder-hint','先看哪一项能解决你的镜头问题。绑定工具、动作编码、采集输入和交付规范可以配合使用。');
      example.setAttribute('aria-live','polite');
      bar.append(lead,switchList);
      const linkControl=key=>{
        const [name,unit]=guide.controls[key];
        const b=jump('term-go',name,()=>learn(nodes.get(unit)));
        b.dataset.control=key;
        return b;
      };
      function draw(){
        const goal=selectedGoal()||guide.goals.acting;
        const group=(title,items)=>{
          const block=tag('div','finder-controls');
          block.append(tag('b','',title),...items.map(linkControl));return block;
        };
        example.replaceChildren();
        const prompt=tag('p','finder-brief');
        prompt.append(tag('strong','',selectedGoal()?goal.name:'示例 · '+goal.name),document.createTextNode(goal.brief));
        const test=tag('p','finder-check');
        test.append(tag('b','','试做一次　'),document.createTextNode(goal.check));
        example.append(prompt,tag('p','finder-flow',goal.flow),group('先练',goal.controls),group('按需',goal.extra),test);
        const ids=showAll?Object.keys(guide.systems):Object.keys(goal.choices);
        lead.textContent=(showAll?'全部方案与规范':'适合这个方向')+' · '+ids.length;
        switchList.textContent=showAll?'只看当前方向':'查看全部 '+Object.keys(guide.systems).length+' 项';
        switchList.setAttribute('aria-pressed',String(showAll));
        list.replaceChildren();
        for(const key of ids){
          const s=guide.systems[key];
          const box=tag('details','finder-system'),summary=tag('summary'),copy=tag('div','system-info');
          box.dataset.system=key;
          const title=tag('b','',s.name);
          summary.append(tag('span','system-type',s.type),title,tag('span','system-use',showAll?s.use:goal.choices[key]));
          for(const [name,text] of [['环境',s.host],['做法',s.steps],['检查',s.test],['留意',s.limit]]){
            const p=tag('p');
            p.append(tag('b','',name),document.createTextNode(text));copy.append(p);
          }
          const links=tag('div','system-links');
          for(const k of s.sources)links.append(external(...guide.sources[k]));
          copy.append(links);box.append(summary,copy);list.append(box);
        }
      }
      const tasks=tag('nav','finder-tasks');
      tasks.setAttribute('aria-label','角色控件任务');
      tasks.append(...['C01','C02','C03'].map(viewTask));
      wrap.append(head,example,bar,guidance,list,tasks);
      draw();
      return wrap;
    }
    const dictionary=new Map();
    const clean=s=>s.toLowerCase().replace(/[\s·/、–—\-_.()（）]/g,'').normalize('NFKC');
    function entry(zh,en,def,id){
      const key=clean(zh);
      if(!dictionary.has(key))dictionary.set(key,{zh,en,def,ids:[]});
      const record=dictionary.get(key);
      if(!record.ids.includes(id))record.ids.push(id);
    }
    for(const n of all)for(const trio of n.study.terms)entry(...trio,n.id);
    for(const row of window.dapsTerms)entry(...row);
    for(const s of Object.values(guide.systems))entry(s.name,s.type+' · '+s.host,s.use,'controls-1');
    const terms=[...dictionary.values()];
    const jump=(cls,label,fn)=>{
      const el=button(cls,label,fn);
      el.insertAdjacentHTML('beforeend',icon('go'));
      return el;
    };
    let current='learn',lastTerm='',lastFilter=0,lastPos=0,backToIndex=false;
    depth.checked=read('expanded')===true;
    depth.onchange=()=>{
      persist('expanded',depth.checked);
      for(const el of $$('.expert'))el.open=depth.checked;
    };
    function sync(){
      if($('#course-count'))$('#course-count').textContent=all.filter(n=>done.has(n.id)).length+' / '+all.length+' 已学完';
      for(const row of $$('[data-unit]',pages))row.classList.toggle('studied',done.has(row.dataset.unit));
    }
    function mount(id,el){
      close();
      current=id;
      selectView(false,true);
      $('#results').hidden=true;
      pages.replaceChildren(el);
      scroller.scrollTop=0;
      for(const [btn,active] of [['#course-home',id==='learn'],['#glossary-open',id==='glossary'],['#skills-open',id==='skills']])$(btn).setAttribute('aria-pressed',String(active));
      permalink(id);
      ui.sync();
      if(id!=='glossary')scroller.focus({preventScroll:true});
    }
    function unitButton(n,idx){
      const row=button('course-row','',()=>learn(n));
      row.dataset.unit=n.id;
      row.append(tag('small','',String(idx+1).padStart(2,'0')),tag('span','',n.title));
      row.insertAdjacentHTML('beforeend',icon('check')+icon('go'));
      row.title=n.study.question;
      return row;
    }
    function home(){
      backToIndex=false;
      const root=tag('div','course-main'),title=tag('div','course-head'),left=tag('div');
      left.append(tag('small','eyebrow','DAPS   /   角色制作   01 — '+all.length),tag('h2','','从建模到角色控件'));
      const method=i=>{
        const b=tag('b','',core[i][0]);
        b.style.setProperty('--tint',chapters[i].tone);
        return b;
      };
      const intro=tag('p','method-guide'),outlook=tag('p','method-outlook');
      intro.append('DAPS 角色建模主要用 ',method(1),' 和 ',method(2),'。新手可以从第一课的纸盒练起。');
      outlook.append(method(3),' 主要用于工业建模和产品设计。DAPS 后续大概率会推出对应的拓展分支。');
      left.append(intro,outlook);
      const cta=tag('div','course-start'),again=nodes.get(read('lastLesson'));
      const target=again?.study?again:all[0];
      cta.append(jump('start-course',again?.study?'继续学 · '+target.title:'第一课 · 点、边、面',()=>learn(target)),jump('dictionary-short','查 '+terms.length+' 个名词',()=>glossary()));
      title.append(left,cta);root.append(title);
      const methods=tag('div','methods');
      for(const [i,g] of chapters.entries()){
        if(!i||i>=core.length)continue;
        const card=tag('section','method method-'+g.id);
        card.style.setProperty('--tint',g.tone);
        const name=tag('h3');
        name.append(tag('b','',core[i][0]),tag('span','',core[i][1]));
        const demo=window.createGeometryLab(g.id);
        const target=i===3?'nurbs-3':i===2?'subd-1':'basics-1';
        const to=jump('method-link',['','先看一张面怎样连成网格','看看控制笼与极限曲面','验算四分之一圆'][i],()=>learn(nodes.get(target)));
        card.append(name,tag('p','',core[i][2]),demo,to);
        methods.append(card);
      }
      const row=tag('div','syllabus-title'),count=tag('span');
      count.id='course-count';
      row.append(tag('h3','','六章实操课'),count,jump('show-map','查看全部 '+window.dapsLessons.reduce((sum,c)=>sum+c.lessons.length,0)+' 节课程脑图',classic));
      const chaptersEl=tag('div','syllabus');
      for(const [i,g] of chapters.entries()){
        const ch=tag('section','unit');
        ch.style.setProperty('--tint',g.tone);
        ch.append(tag('h4','',names[i]));
        for(const [idx,n] of g.children.entries())ch.append(unitButton(n,idx));
        chaptersEl.append(ch);
      }
      root.append(ui.pcme.entry(),controlIntro(),methods,row,chaptersEl);
      mount('learn',root);
    }
    function after(n){return all[all.indexOf(n)+1];}
    function learn(n,fromIndex=false){
      if(!n?.study)return;
      backToIndex=fromIndex;
      const layout=tag('div','reading-grid');
      const side=tag('nav','course-side');
      side.setAttribute('aria-label','课程目录');
      if(fromIndex)side.append(button('back-index','← 回到刚才的名词',()=>glossary(true)));
      side.append(tag('div','eyebrow','课程目录'));
      for(const [i,g] of chapters.entries()){
        const chapter=tag('details','chapter');chapter.open=g===n.parent;
        chapter.style.setProperty('--tint',g.tone);
        chapter.append(tag('summary','',names[i]));
        for(const [idx,c] of g.children.entries()){
          const btn=unitButton(c,idx);
          if(c===n)btn.setAttribute('aria-current','true');
          chapter.append(btn);
        }
        side.append(chapter);
      }
      const at=all.indexOf(n);
      const article=tag('div','study-page'),bar=tag('div','page-nav');
      const back=fromIndex?button('','← 名词索引',()=>glossary(true)):button('',at?'← 上一节':'← 知识首页',()=>at?learn(all[at-1]):home());
      bar.append(back,tag('b','',(at+1)+' / '+all.length),jump('',at<all.length-1?'下一节':'知识首页',()=>at<all.length-1?learn(after(n)):home()));
      const main=cardFor(n,true);
      $('.lesson-head small',main).textContent=names[chapters.indexOf(n.parent)]+'   /   '+n.title;
      $('.lesson-head h3',main).textContent=n.study.question;
      article.append(bar,main);
      layout.append(side,article);
      persist('lastLesson',n.id);
      mount('learn-'+n.id,layout);
    }
    function termBox(zh,en,def){
      const box=tag('div','term');
      box.append(tag('b','',zh),tag('span','',en),tag('p','',def));
      return box;
    }
    const aliases={'极向':'极向目标','纹理坐标':'UV','透明度通道':'Alpha','技术美术':'TA','非真实感渲染':'NPR','基于物理的渲染':'PBR','混合风格':'NPR + PBR','通道打包':'ORM','多边形建模':'Poly','网格体':'Mesh','细分曲面':'SubD'};
    function lookup(phrase) {
      lastTerm=phrase;
      lastFilter=0;
      glossary();
    }
    function inlineTerms(body,t) {
      const records=window.dapsConcepts[t.id].split(' ').map(word=>dictionary.get(clean(word)));
      const panel=tag('details','inline-terms');
      panel.append(tag('summary','','名词速查　'+records.map(r=>aliases[r.zh]||r.zh).join(' / ')));
      for(const term of records){
        const box=termBox(term.zh,term.en,term.def);
        const dest=term.ids.map(id=>nodes.get(id)).find(n=>n.study);
        if(dest)box.append(jump('term-go','图解 · '+dest.title,()=>learn(dest)));
        panel.append(box);
      }
      panel.append(jump('all-terms','查其他名词',()=>lookup('')));
      body.append(panel);
    }
    function termMatch(word){
      const minor=clean(word);
      if(!minor)return;
      return terms.find(t=>clean(t.zh)===minor || clean(t.en)===minor || (aliases[t.zh]&&clean(aliases[t.zh])===minor) || t.en.toLowerCase().split(/[·/() ]+/).includes(minor));
    }
    function glossary(restore=false){
      backToIndex=false;
      const wrap=tag('div','course-main glossary');
      const hero=tag('div','index-head'),field=tag('input','index-search');
      field.type='search';field.value=lastTerm;
      field.placeholder='搜中文或英文，如「点序」「IK」「Rigify」';
      field.setAttribute('aria-label','在名词索引中搜索');
      hero.append(tag('h2','','名词索引'),field);
      const groups=tag('div','term-filter'),status=tag('p','index-count'),results=tag('div','term-results');
      const draw=()=>{
        const q=clean(lastTerm);
        results.replaceChildren();
        const found=[];
        for(const t of terms){
          const related=t.ids.map(id=>nodes.get(id));
          if(lastFilter && !related.some(n=>lastFilter===chapters.length+1?n?.task:n?.parent===chapters[lastFilter-1]))continue;
          const a=clean(t.zh),b=clean(t.en);
          let rank=!q?0:(a===q||b===q||t.en.toLowerCase().split(/[\s·/()]+/).includes(q)?0:a.includes(q)||b.includes(q)?1:clean(t.def).includes(q)?2:3);
          if(rank<3)found.push({t,rank});
        }
        found.sort((a,b)=>a.rank-b.rank);
        for(const {t} of found){
          const cell=termBox(t.zh,t.en,t.def);
          const jumps=tag('div','term-jumps');
          for(const id of t.ids){
            const n=nodes.get(id);
            const b=jump('term-go',(n.task?id+' · ':'')+n.title,()=>{
              lastPos=scroller.scrollTop;
              const scheme=id==='controls-1'&&systemFor(t.zh);
              if(scheme)openGuide('system-'+scheme,true);
              else if(n.task)navigate(n);else learn(n,true);
            });
            b.dataset.target=id;
            jumps.append(b);
          }
          cell.append(jumps);
          results.append(cell);
        }
        status.textContent=found.length?'找到 '+found.length+' 项  /  点击下方课程或任务，查看用法。':'没有找到这个词。试试缩短关键词，或切换到全部名词。';
        for(const [i,el] of $$('button',groups).entries())el.setAttribute('aria-pressed',String(i===lastFilter));
      };
      for(const [i,name] of ['全部','三维基础','Poly','SubD','NURBS','角色控件','表演与变形','制作与 TA'].entries()){
        const b=button('',name,()=>{lastFilter=i;draw();scroller.scrollTop=0;});
        groups.append(b);
      }
      field.oninput=()=>{lastTerm=field.value;draw();scroller.scrollTop=0;};
      wrap.append(hero,groups,status,results);
      mount('glossary',wrap);
      draw();
      if(restore)scroller.scrollTop=lastPos;
    }
    function lesson(body,n,full){
      const s=n.study;
      if(!full)body.append(jump('open-full','打开图解课 · '+s.question,()=>learn(n)));
      body.append(tag('p','intro',s.meaning));
      if(n.id==='basics-6')body.append(tag('p','method-scope','DAPS 角色建模主要用 Poly 和 SubD。可以用 Poly 排好眼周环线，再用 SubD 检查眼眶的曲面过渡。工业建模和产品设计常用 NURBS，DAPS 后续大概率会推出对应的拓展分支。'));
      if(n.id==='nurbs-1')body.append(tag('p','method-scope','NURBS 主要用于工业建模和产品设计。这里先用水壶练习通用曲面原理。DAPS 当前以 Poly 和 SubD 做角色，后续大概率会推出 NURBS 拓展分支。'));
      const top=tag('div','figure-example');
      const explanation=tag('div','picture-copy');
      explanation.append(tag('h4','','换个角度想'),tag('p','',s.visual));
      top.append(window.dapsDiagrams.lesson(n.id),explanation);
      if(n.id==='controls-1'&&full)body.append(controlFinder());
      body.append(top,tag('h4','','先认这些词'));
      const grid=tag('div','term-grid');
      for(const term of s.terms)grid.append(termBox(...term));
      body.append(grid,tag('h4','','自己做一次'));
      const exercise=tag('ol','exercises');
      for(const line of s.exercise)exercise.append(tag('li','',line));
      body.append(exercise);
      const feedback=tag('div','exercise-target');
      feedback.append(tag('b','','对照结果　'),document.createTextNode(s.target||n.check));
      body.append(feedback);
      const tip=tag('details','expert');
      tip.open=depth.checked;
      tip.append(tag('summary','','进阶复习 · '+n.title),tag('p','',s.advanced));
      if(n.parent.id==='subd')tip.append(external('OpenSubdiv · 细分与极限曲面','https://opensubdiv.org/docs/subdivision_surfaces.html'));
      if(n.id==='nurbs-5')tip.append(external('Rhino · 连续性对照','https://docs.mcneel.com/rhino/9/help/en-us/popup_moreinformation/continuity_descriptions.htm'));
      body.append(tip);
      const test=tag('div','knowledge-test');
      const [q,answer,other,why]=s.quiz;
      test.append(tag('h4','','用一个案例自测'),tag('p','',q));
      const box=tag('div','answers');
      const reason=tag('p','reason');reason.hidden=true;reason.setAttribute('role','status');
      const choices=[answer,other];
      if((all.indexOf(n)*7+5)%11<6)choices.reverse();
      for(const a of choices){
        const b=button('answer',a,()=>{
          for(const btn of $$('button',box)){
            btn.classList.toggle('correct',btn.textContent===answer);
            btn.classList.toggle('wrong',btn===b && a!==answer);
            btn.setAttribute('aria-pressed',String(btn===b));
          }
          reason.hidden=false;
          reason.textContent=(a===answer?'判断正确。':'再想一步。')+why;
          test.dataset.state=a===answer?'correct':'retry';
        });
        box.append(b);
      }
      test.append(box,reason);body.append(test);
    }
    function skills(){
      const wrap=tag('div','course-main skillbook');
      const hero=tag('div','index-head');
      const field=tag('input','index-search');
      field.type='search';
      field.placeholder='搜索 Skill、任务编号或问题，如「穿插」「TA」';
      field.setAttribute('aria-label','查找适合的 Skill');
      hero.append(tag('h2','','按问题选 Skill'),field);
      const grid=tag('div','term-results'),note=tag('p','index-blurb','DAPS v1.4.0 包含 1 个总入口和 14 个专项。点任务查看备料、检查办法和可复制指令，点课程进入图解练习。英文标识链接到该版本的 Skill 原文。');
      const empty=tag('p','index-count','换一个关键词，或清空搜索框查看全部 Skill。');
      empty.hidden=true;
      for(const [id,name,title,intro,entries] of window.dapsSkillMap){
        const el=tag('section','skill-lookup');
        el.dataset.skill=id;
        const links=tag('div','term-jumps');
        el.append(tag('b','eyebrow',name),tag('h3','',title),tag('p','',intro),external(id,ui.root+'skills/'+id+'/SKILL.md'));
        for(const key of entries){
          const n=nodes.get(key);
          const open=jump('term-go',(n.task?n.id+' · ':'课程 · ')+n.title,()=>navigate(n));
          open.dataset.target=key;
          links.append(open);
        }
        el.append(links);grid.append(el);
      }
      field.oninput=()=>{
        const q=clean(field.value);
        for(const block of grid.children){
          const extra=block.dataset.skill==='daps-character-controls'?
            ' IK FK IK/FK 极向 手指 跟随 面捕 复位 空间切换 角色绑定 控制器 controls-route controls-check 选控面板 骨架 全身IK 足滚 '+Object.values(guide.systems).map(s=>s.name).join(' '):
            block.dataset.skill==='daps-technical-art'?' TA 技术美术 NPR PBR':block.dataset.skill==='daps-base-mesh-fitting'?' 捏脸 捏身形':'';
          block.hidden=!clean(block.textContent+extra).includes(q);
        }
        empty.hidden=Array.from(grid.children).some(b=>!b.hidden);
      };
      wrap.append(hero,note,grid,empty);
      mount('skills',wrap);
    }
    function classic(){
      close();selectView(false);permalink('map');$('#return-reader').focus({preventScroll:true});
    }
    function resume(){
      if(!$('#reader').hidden){home();return;}
      if(pages.firstChild){selectView(false,true);permalink(current);ui.sync();}
      else home();
    }
    $('#course-home').onclick=home;
    $('#glossary-open').onclick=()=>glossary(backToIndex);
    $('#skills-open').onclick=skills;
    $('#classic-open').onclick=classic;
    return {home,learn,lesson,after,glossary,classic,resume,sync,inlineTerms,termMatch,lookup,skills,goalPicker,selectedGoal,openGuide,systemFor};
  };
})();
