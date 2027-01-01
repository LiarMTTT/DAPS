// The tutorial is entirely offline. Commands run only when the reader copies them into their own client.
(() => {
  'use strict';
  window.createPcmeGuide = function(ui) {
    const {$,$$,tag,button,icon,codeBox,external,sandbox,read,persist,permalink,nodes,navigate}=ui;
    const {guide,index,procedures,catalog,version,engine,demo}=window.dapsPcmeData;
    const release='https://github.com/LiarMTTT/DAPS/releases/';
    const guideURL=ui.root+'skills/daps/references/pcme.md';
    const modes={read_only:'只读',selection_only:'仅选区',candidate_only:'可试改',specialist_only:'转专项'};
    const number=i=>String(i+1).padStart(2,'0');
    const lessons=guide.lessons.map((row,i)=>({...row,slug:row.id,id:'pcme-'+row.id,
      pcme:true,tone:'#ffed7e',line:'#ac8a1f',en:'PCME',num:number(i)}));
    const byId=new Map(lessons.map(l=>[l.id,l]));
    const contents=[...lessons,{id:'pcme-faq',title:'常见问题',num:'?'}];
    for(const item of lessons)nodes.set(item.id,item);
    const completed=read('pcmeDone');
    const done=new Set(Array.isArray(completed)?completed.filter(k=>byId.has(k)):[]);
    const marks=['安装与接入','','','工序与试改','','','','角色与交付','',''];
    const detailKey=(task,stage)=>'pcme-workflows-'+task+(stage?'-'+stage:'');
    const taskKeys=new Map();
    for(const [task,spec] of Object.entries(procedures)){
      for(const stage of Object.keys(spec.stages))taskKeys.set(detailKey(task,stage),{task,stage});
    }
    const toolKey=(group,action)=>'pcme-tools-'+group+'-'+action;
    const toolKeys=new Map();
    for(const [group,card] of Object.entries(catalog.groups)){
      for(const action of Object.keys(card.actions))toolKeys.set(toolKey(group,action),{group,action});
    }
    const faqKeys=guide.faq.map((_,i)=>'pcme-faq-'+(i+1));
    const accepts=id=>id==='pcme'||id==='pcme-faq'||faqKeys.includes(id)||byId.has(id)||taskKeys.has(id)||toolKeys.has(id);
    const page=tag('div','pc-scroll');
    page.tabIndex=0;
    page.setAttribute('role','region');
    page.setAttribute('aria-label','PCME 课程正文');
    const tools=tag('div','pc-toolbar');
    const toc=tag('nav','pc-toc');
    toc.setAttribute('aria-label','PCME 目录');
    const picker=tag('select','pc-picker');
    picker.setAttribute('aria-label','选择 PCME 课程');
    let current,selection={task:'paint',stage:'P09'};
    let toolChoice={group:'precision',action:'snap'};
    const sideList=tag('div','pc-items');
    const progress=tag('progress'),progressLabel=tag('span');
    progress.max=lessons.length;
    progress.setAttribute('aria-label','PCME 实操进度');
    const sideTitle=tag('div','pc-brand');
    sideTitle.append(tag('span','','PCME'),tag('small','',engine));
    const progressPanel=tag('div','pc-progress');
    progressPanel.append(progressLabel,progress);
    toc.append(sideTitle,progressPanel,sideList);
    for(const [i,row] of contents.entries()){
      if(marks[i])sideList.append(tag('small','pc-group',marks[i]));
      const b=button('pc-topic','',()=>open(row.id));
      b.dataset.pcLink=row.id;
      b.append(tag('small','',row.num),tag('span','',row.title));
      b.insertAdjacentHTML('beforeend',icon('check'));
      sideList.append(b);
      picker.append(new Option(row.num+'　'+row.title,row.id));
    }
    picker.onchange=()=>open(picker.value);
    const stage=tag('div','pc-stage');
    const crumb=tag('div','pc-crumb');
    const pin=button('pc-pin','',()=>ui.pin(current));
    tools.append(picker,crumb);
    ui.clientPicker(tools);
    tools.append(pin);
    stage.append(tools,page);
    sandbox.append(toc,stage);
    function sync(){
      progress.value=done.size;
      progressLabel.textContent='已练 '+done.size+' / '+lessons.length;
      for(const [i,row] of contents.entries()){
        picker.options[i].text=(done.has(row.id)?'✓ ':'')+row.num+'　'+row.title;
      }
      for(const b of $$('.pc-topic',toc)){
        b.setAttribute('aria-current',b.dataset.pcLink===current?.id?'step':'false');
        b.classList.toggle('pc-checked',done.has(b.dataset.pcLink));
      }
      const active=ui.pinned.has(current?.id);
      pin.hidden=!current?.pcme;
      pin.setAttribute('aria-pressed',String(active));
      pin.title=active?'取消固定':'固定本节';
      pin.setAttribute('aria-label',pin.title);
      pin.innerHTML=icon('pin')+'<span>'+pin.title+'</span>';
      const check=$('.pc-done',page);
      if(check){
        const ready=done.has(current.id);
        check.setAttribute('aria-pressed',String(ready));
        check.innerHTML=icon('check')+(ready?'已练完':'标为练完');
      }
    }
    function go(label,id,cls='pc-link'){
      const b=button(cls,label,()=>open(id));
      b.insertAdjacentHTML('beforeend',icon('go'));
      return b;
    }
    function entry(){
      const card=tag('section','pc-entry');
      const text=tag('div');
      text.append(tag('h3','',guide.title),tag('p','',guide.entry));
      card.append(tag('small','','PCME / '+engine),text,go('第一节','pcme'),go('查工序','pcme-workflows'));
      return card;
    }
    function taskLinks(t,body){
      if(['BOOT','start-2'].includes(t.id)){
        const box=tag('section','pc-start');
        box.append(go(guide.title,'pcme'),tag('p','',guide.entry));
        body.append(box);
        return;
      }
      const group=tag('div','pc-related');
      const stages={P13:'animate',P15:'model',P12:'key-compare',P09:'paint',P10:'paint',P06:'hair-study'};
      const plans=[...(t.work||[])];
      if(stages[t.id])plans.push({task:stages[t.id],stage:t.id});
      const seen=new Set();
      for(const row of plans){
        const task=row.task, spec=procedures[task];
        if(!spec)continue;
        const stage=Object.hasOwn(spec.stages,t.id)?t.id:row.stage;
        const mode=spec.stages[stage];
        if(!mode||mode==='specialist_only'||seen.has(task+stage))continue;
        seen.add(task+stage);
        const b=go(index.labels[task]+' · '+stage,detailKey(task,stage),'pc-mode-link');
        b.prepend(tag('small',mode,modes[mode]));
        b.title=task+' · '+index.modes[mode];
        group.append(b);
      }
      if(!seen.size)return;
      const topic=/^(P11|P12|P13|C0)/.test(t.id)?'motion':
        ['P06','P07','P08','P09','P10'].includes(t.id)||t.phase==='tech'?'surface':
        ['P14','P15'].includes(t.id)?'recover':'inspect';
      group.prepend(go('PCME · '+byId.get('pcme-'+topic).title,'pcme-'+topic));
      body.append(group);
    }
    function search(term,clean){
      const hits=[];
      const add=(chapter,title,rank)=>hits.push({chapter,n:{title},rank});
      if(['pcme','空间沙盒','沙盒','pcme空间沙盒','pcme151','pcme教程'].includes(term))add('pcme',guide.title,-6);
      const aliases={
        setup:'windows x64 下载 解压 pcme.exe 软件安装 Blender 网格高亮 SHA-256',
        connect:'pcme launch --open --blank 启动 连接 依赖 PowerShell SDK DSH --actor dsh Codex AGY Claude MCP pcme status 无窗口 空白工程 自检 headless Sandbox',
        inspect:'空间沙盒 邻环 rings geometry 穿透 遮挡 扫描 原面编号',
        workflows:'权限 工序查询 workflows 只读 仅改选区 可试改 P00 P15',
        tools:'参数化工具 base_precision snap 工作点 吸附',trial:'试算 试改 锁区',handback:'handback 回执 重试 提交',
        surface:'网格 材质 贴图 雕刻 UV',motion:'骨骼动画 权重 IK FK 动骨 物理',recover:'pcmez 备份 恢复 归档'
      };
      for(const l of lessons){
        const match=[l.title,l.id,aliases[l.slug],l.goal,...l.terms.map(t=>t[0]),l.intro,...l.steps.flat()].findIndex(x=>clean(x).includes(term));
        if(match!==-1)add(l.id,l.title,match<=1?0:match===2?1:5);
      }
      for(const [key,label] of Object.entries(index.labels)){
        if(term===clean(key)||term===clean(label)||term===clean('pcme'+key)||term===clean('pcme'+label)){
          add(detailKey(key,Object.keys(procedures[key].stages)[0]),label+' · '+key,-2);
        }
      }
      if([catalog.title,'工具速查','参数化工具','基础工具'].map(clean).includes(term))add('pcme-tools',catalog.title,-3);
      for(const [key,card] of Object.entries(catalog.groups)){
        for(const [action,op] of Object.entries(card.actions)){
          const fields=[op.label,action,card.title+op.label,'base_'+key+' '+action].map(clean);
          const rank=fields.includes(term)?-1.5:term.length>1&&fields[0].includes(term)?2:null;
          if(rank!==null)add(toolKey(key,action),card.title+' · '+op.label,rank);
        }
      }
      guide.faq.forEach(([q],i)=>{if(clean(q).includes(term))add(faqKeys[i],q,3);});
      if(['排错','常见问题','faq','pcmefaq'].includes(term))add('pcme-faq','常见问题',-3);
      return hits;
    }
    function formatText(sample){
      const [name,actor,prefix]=ui.getClient();
      const lesson=byId.get(sample);
      const code=lesson?prefix+' '+lesson.prompt+'\n'+index.actor:sample;
      return code.replaceAll('{actor}',actor).replaceAll('{client}',name);
    }
    function updateClient(){
      $('.client select',tools).value=ui.getClient()[1];
      for(const out of $$('[data-pc-text]')){
        out.textContent=formatText(out.dataset.pcText);
        const b=$('.copy',out.parentElement);
        if(b?.dataset.label){clearTimeout(b.copyTimer);b.innerHTML=b.dataset.label;}
      }
    }
    function snippet(parent,title,code,kind='pc-command'){
      const box=codeBox(parent,title,'',kind);
      const field=$('code',box);
      field.dataset.pcText=code;
      field.textContent=formatText(code);
      return box;
    }
    function ask(parent,item){
      if(item.slug==='handback'){
        const gate=tag('details','pc-guard');
        gate.append(tag('summary','','确认当前候选后，展开提交指令'));
        parent.append(gate);
        parent=gate;
      }
      snippet(parent,'发给 Agent',item.id,'pc-prompt');
    }
    function summary(body,item){
      body.append(tag('p','intro',item.goal));
      const steps=tag('ol','pc-condensed');
      for(const [label,detail] of item.steps) {
        const li=tag('li');
        li.append(tag('b','',label),tag('p','',detail));
        steps.append(li);
      }
      body.append(steps,tag('h4','','怎样检查'),tag('p','',item.pass));
      ui.clientPicker(body);
      ask(body,item);
      body.append(go('打开完整教程',item.id));
    }
    const bus='& $python -I -B -X utf8 scripts/bus.py ';
    const pc=bus+'pcme --actor {actor} ';
    const status=pc+'status';
    const withRevision=op=>'$state = '+status+' | ConvertFrom-Json\n'+
      "if ($LASTEXITCODE -ne 0 -or !$state.available -or !$state.revision) { throw '请先打开工作副本' }\n"+
      pc+op+' --revision $state.revision';
    const script=body=>[
      'import os, sys',
      'sys.path.insert(0, os.environ["DAPS_PCME_ROOT"])',
      'from pcme_sdk import Client',
      'c = Client(actor="{actor}")',
      'v = c.focus()["revision"]',body
    ].join('\n');
    function cli(item,outer){
      const box=tag('details','pc-cli');
      const help=tag('summary','','命令与参数');
      box.append(help);
      const code=(label,value)=>snippet(box,label,value);
      const hint=tag('p','pc-dir',index.connect);
      box.append(hint);
      switch(item.slug){
        case 'connect':
          box.open=true;
          help.textContent='PowerShell · 配置与只读检查';
          code('① PCME 解压根目录',[
            "$env:DAPS_PCME_ROOT = (Resolve-Path -LiteralPath '.\\PCME').Path",
            'py -3.12 -m venv .venv',
            "$python = (Resolve-Path -LiteralPath '.\\.venv\\Scripts\\python.exe').Path",
            '& $python -m pip install -r "$env:DAPS_PCME_ROOT\\requirements.txt"'
          ].join('\n'));
          code('② 切换到 daps 总技能目录',status);
          const launch=tag('details','pc-more');
          launch.append(tag('summary','','可选 · 按需启动或复用工作台'),
            tag('p','pc-dir','需要打开指定副本时，输入本机工程库文件名或绝对路径。空工程请用 --blank 替换 --open 及路径。确认返回的 ready、action 和 project，再执行 status。'));
          snippet(launch,'PowerShell · 打开本机工程',[
            "$project = Read-Host '工作副本的 .pcme 文件名或绝对路径'",
            "if (!$project) { throw '请指定工作副本' }",
            pc+'launch --open "$project" --timeout 45'
          ].join('\n'));
          box.append(launch);
          const options=tag('details','pc-more');
          options.append(tag('summary','','可选 · MCP 和 Python SDK'));
          snippet(options,'MCP 配置 · PCME 解压根目录','.\\交付\\engine\\pcme-core.exe --configs');
          snippet(options,'Python · 当前修订号',script('print(v)'));
          box.append(options);
          const standalone=tag('details','pc-more pc-headless');
          standalone.append(tag('summary','',guide.headless.title),tag('p','pc-dir',guide.headless.text));
          snippet(standalone,'PowerShell · 独立空工程',[
            "@'",
            'import os, sys',
            'sys.path.insert(0, os.environ["DAPS_PCME_ROOT"])',
            'from pcme_local import Sandbox',
            'with Sandbox(blank=True, actor="{actor}") as host:',
            '    c = host.client',
            '    print(c.capabilities()["version"], c.focus()["revision"])',
            "'@ | & $python -I -B -X utf8 -"
          ].join('\n'));
          box.append(standalone);
          break;
        case 'inspect':
          code('PowerShell · 只读一圈邻域',withRevision('geometry --rings 1'));
          code('PowerShell · 只读视口显示',withRevision('display'));
          code('PowerShell · 只读参考平面',withRevision('reference'));
          break;
        case 'tools':
          code('PowerShell · 只读基础工具目录',withRevision('tools --task foundation'));
          code('PowerShell · 精确变换参数',withRevision('tools --preset base_precision --operation snap'));
          break;
        case 'trial':
          code('PowerShell · 只读工序计划',bus+'plan mesh --stage P02 --available pcme');
          code('PowerShell · 查询当前状态',status);
          const trial=tag('details','pc-more');
          trial.append(tag('summary','','可选 · P02 限向位移试算'),
            tag('p','pc-dir','独立练习。只在已确认毫米比例、锁区和选区的工作副本使用。试算沿 Z 轴移动 0.1 mm，不执行吸附或提交。核对基准修订号和点数上限，记录候选编号。'));
          snippet(trial,'PowerShell · 只生成候选',[
            "$revision = Read-Host '已核对的选区修订号'",
            "$count = Read-Host '允许移动的最大点数'",
            "$trialId = Read-Host '本次试算的唯一请求号'",
            "if (!$revision -or !$count -or !$trialId) { throw '请核对试算参数' }",
            pc+'edit --task mesh --stage P02 --revision "$revision" --code "move(selection,Z * 0.1mm)" --max-move-mm 0.11 --max-points "$count" --request-id "$trialId"'
          ].join('\n'));
          box.append(trial);
          break;
        case 'handback':
          const commit=tag('details','pc-guard');
          commit.append(tag('summary','','确认并授权后 · 提交 P02 候选'),
            tag('p','pc-dir','仅限同一客户端在 P02 试算、仍有效且已确认的候选。提交沿用试算时的修订号和阶段，工序由候选记录。每笔新提交使用新请求号，超时重试时原样复用。'));
          snippet(commit,'PowerShell · 写入工作副本',[
            "$revision = Read-Host '试算时的基准修订号'",
            "$candidate = Read-Host '已确认的 P02 候选号'",
            "$commitId = Read-Host '本笔提交的唯一请求号'",
            "if (!$revision -or !$candidate -or !$commitId) { throw '请核对提交参数' }",
            pc+'apply --stage P02 --revision "$revision" --candidate "$candidate" --request-id "$commitId"'
          ].join('\n'));
          box.append(commit);
          code('PowerShell · 复测已保存的副本',[
            "$report = Read-Host '回执 .pcme.daps.json 路径'",
            "$before = Read-Host '编辑前 .pcme 或输入快照路径'",
            "$after = Read-Host '编辑后 .pcme 路径'",
            bus+'handback "$report" --source "$before" --candidate "$after"'
          ].join('\n'));
          break;
        case 'surface':
          code('PowerShell · 面角与 UV',withRevision('uv --query summary'));
          code('PowerShell · 已存材质',withRevision('studio --query materials'));
          break;
        case 'motion':
          code('PowerShell · 骨架摘要',withRevision('rig --query summary'));
          code('PowerShell · 动骨清单',withRevision('rig --query physics'));
          code('PowerShell · 全链解算与碰撞',withRevision('physics'));
          break;
        default:return;
      }
      outer.append(box);
    }
    function addSelect(parent,title){
      const field=tag('label','',title),select=tag('select');
      field.append(select);
      parent.append(field);
      return select;
    }
    function toolbox(){
      const panel=tag('section','pc-matrix pc-toolbox');
      const filters=tag('div','pc-filters');
      const group=addSelect(filters,'工具组'),action=addSelect(filters,'动作');
      const heading=tag('div','pc-tool-head');
      heading.append(tag('h3','',catalog.title),tag('small','',toolKeys.size+' 项动作'));
      const info=tag('div','pc-tool-result');
      info.setAttribute('aria-live','polite');
      const modes={read:'只读',state:'状态操作',file:'文件操作',edit:'编辑操作'};
      panel.append(heading,tag('p','pc-note',catalog.intro),filters,info);
      for(const [key,row] of Object.entries(catalog.groups))group.append(new Option(row.title,key));
      function describe(link){
        const card=catalog.groups[group.value];
        const op=card.actions[action.value];
        toolChoice={group:group.value,action:action.value};
        if(link){
          const hash=toolKey(group.value,action.value);
          permalink(hash);
          persist('pcmeLast',hash);
        }
        const title=tag('div','pc-mode-head');
        title.append(tag('strong',op.permission==='read'?'read_only':'specialist_only',modes[op.permission]),
          tag('code','','base_'+group.value+' / '+action.value));
        info.replaceChildren(title,tag('p','pc-note',card.tip));
        if(op.fields.length){
          const details=tag('details','pc-field-list');
          details.append(tag('summary','','查看参数与取值 · '+op.fields.length+' 项'));
          const list=tag('dl');
          for(const key of op.fields){
            const name=tag('dt','',key);
            if(op.required?.includes(key))name.append(tag('small','','必填'));
            if(op.one_of?.includes(key))name.append(tag('small','','至少一项'));
            list.append(name,tag('dd','',card.fields[key].replaceAll('|',' | ')));
          }
          details.append(list);
          info.append(details);
        }else info.append(tag('p','pc-no-params','此动作无额外参数。'));
        const call='print(c.tools(v, preset="base_'+group.value+'", operation="'+action.value+'"))';
        snippet(info,'Python SDK · 只读查询',script('print(c.tools(v, task="foundation", available=True))\n'+call));
      }
      function choose(value){
        const actions=catalog.groups[group.value].actions;
        action.replaceChildren();
        for(const [key,row] of Object.entries(actions))action.append(new Option(row.label+' · '+key,key));
        if(value)action.value=value;
        describe(!value);
      }
      group.onchange=()=>choose();
      action.onchange=()=>describe(true);
      group.value=toolChoice.group;
      choose(toolChoice.action);
      return panel;
    }
    function matrix(){
      const panel=tag('section','pc-matrix');
      const filters=tag('div','pc-filters');
      const skill=addSelect(filters,'Skill'),task=addSelect(filters,'工序'),steps=tag('div','pc-stages');
      const result=tag('div','pc-grant');
      result.setAttribute('aria-live','polite');
      steps.setAttribute('role','group');
      steps.setAttribute('aria-label','制作阶段');
      const tasks=Object.keys(procedures);
      skill.append(new Option('全部 · '+tasks.length+' 道工序',''));
      for(const name of new Set(tasks.map(key=>procedures[key].skill)))skill.append(new Option(name,name));
      const row=tag('div','pc-mode-head');
      const output=tag('div','pc-output');
      const tally=tag('div','pc-tally');
      for(const mode of ['read_only','selection_only','candidate_only']){
        const matching=Object.values(procedures).filter(r=>{
          const stages=Object.values(r.stages);
          return mode==='candidate_only'?stages.includes(mode):stages.every(k=>k===mode);
        });
        const label=tag('span',mode);
        label.append(tag('b','',String(matching.length)),modes[mode]);
        tally.append(label);
      }
      panel.append(tally,tag('p','pc-note',guide.mapIntro),filters,steps,result,output);
      function choose(){
        task.replaceChildren();
        for(const id of tasks){
          if(!skill.value||procedures[id].skill===skill.value)task.append(new Option(index.labels[id]+' · '+id,id));
        }
      }
      function show(s){
        const taskId=task.value,entry=procedures[taskId],mode=entry.stages[s];
        selection={task:taskId,stage:s};
        const hash=detailKey(taskId,s);
        permalink(hash);
        persist('pcmeLast',hash);
        for(const b of steps.children)b.setAttribute('aria-pressed',String(b.dataset.stage===s));
        row.replaceChildren(tag('strong',mode,modes[mode]),tag('span','',entry.skill+' / '+taskId+(s?' / '+s:'')));
        result.replaceChildren(row,tag('p','',index.modes[mode]));
        output.replaceChildren();
        const qualifier=s?' --stage '+s:'';
        snippet(output,'离线查工序 · daps 目录',pc+'workflows --task '+taskId+qualifier);
        const jump=tag('div','pc-see');
        if(s&&nodes.has(s)){
          const related=nodes.get(s);
          jump.append(button('pc-link',s+' · '+related.title+' →',()=>navigate(related)));
        }
        jump.append(go('核对在线状态','pcme-connect'));
        output.append(jump);
      }
      function pick(s){
        const keys=Object.keys(procedures[task.value].stages);
        steps.replaceChildren();
        for(const k of keys){
          const b=button('pc-stage-key',k||'独立工序',()=>show(k));
          b.dataset.stage=k;
          steps.append(b);
        }
        show(keys.includes(s)?s:keys[0]);
      }
      skill.onchange=()=>{choose();pick();};
      task.onchange=()=>pick();
      choose();task.value=selection.task;pick(selection.stage);
      return panel;
    }
    function packs(){
      const box=tag('div','pc-files');
      const files=[
        ['01','DAPS · 15 个 Skill','DAPS-'+version+'.zip','daps/SKILL.md','daps/scripts/bus.py'],
        ['02','PCME · Windows x64','PCME-'+engine+'-Windows-x64.zip','交付/PCME.exe','PCME/pcme_sdk.py'],
        ['03','Blender · 网格高亮（可选）','DAPS-Mesh-Highlight-0.1.0.zip']
      ];
      for(const [num,name,file,...paths] of files){
        const dest=release+'download/v'+version+'/'+file;
        const block=tag('section','pc-package');
        const link=external(name,dest);
        link.prepend(tag('small','',num));
        const checks=external('SHA-256',dest+'.sha256');
        checks.className='pc-hash';
        block.append(link,tag('code','',file),checks);
        for(const path of paths)block.append(tag('code','pc-dirpath',path));
        box.append(block);
      }
      const bar=tag('div','pc-pack-links');
      bar.append(button('pc-link','安装 DAPS →',()=>navigate(nodes.get('BOOT'))),
        external('发布页与源码',release+'tag/v'+version));
      box.append(bar);
      return box;
    }
    // Illustrations reflect the published case, never a live viewport or a project upload.
    function exercise(item){
      const view=tag('figure','pc-demo');
      const heading=tag('div','pc-demo-head');
      const scan=item.slug==='inspect',snap=item.slug==='tools',replay=item.slug==='handback';
      const title=scan?'视线与遮挡':snap?'原面与枢轴':replay?'双桌小店 · 实测':'杯底吸附';
      heading.append(tag('strong','',title),tag('small','','示意图'));
      const canvas=tag('div','pc-scene');
      const bar=tag('div','pc-switch');
      const caption=tag('figcaption','',index.lab[item.slug]);
      const status=tag('div','pc-values');
      status.setAttribute('aria-live','polite');
      view.append(heading,caption,canvas,bar,status);
      const choices=scan?['仅可见','穿透选取']:snap?['杯底枢轴','目标原面']:['编辑前','试改后'];
      const field=(name,value)=>{
        const c=tag('div');
        c.append(tag('small','',name),tag('b','',String(value)));
        status.append(c);
      };
      const wire='#7e95ad',mint='#7ef6ca',gold='#ffed39';
      const dot=(x,y,c)=>'<circle cx="'+x+'" cy="'+y+'" r="7" fill="'+c+'" opacity=".18"/><circle cx="'+x+'" cy="'+y+'" r="3" fill="'+c+'"/>';
      function scanGraphic(back){
        const plate=(x,y,color,no)=>{
          const lines=[1,2,3].map(i=>'<path d="M'+i*30+' '+(-i*4)+'v93 M0 '+i*23+'l120 -16" opacity=".48"/>').join('');
          return '<g transform="translate('+x+' '+y+')" stroke="'+color+'">'+
            '<path d="M0 0l120 -16v93L0 93Z" fill="'+color+'" fill-opacity=".1"/>'+lines+
            '<text x="0" y="-11" stroke="none" fill="'+color+'">'+no+'</text></g>';
        };
        return plate(217,51,back?mint:wire,'内层 · 02')+plate(79,84,gold,'表层 · 01')+
          '<path d="M27 154L346 65" stroke="#b7c9df" stroke-dasharray="5 4"/>'+
          '<g fill="none" stroke="#e4eef9"><path d="M12 154q15 -18 30 0q-15 18 -30 0Z"/><circle cx="27" cy="154" r="5"/></g>'+
          dot(139,123,gold)+dot(277,84,back?mint:wire)+
          '<path d="M139 133v50m138 -89v89M139 176h138" fill="none" stroke="#708596" stroke-dasharray="2 3"/>'+
          '<text x="208" y="171" text-anchor="middle">层间距</text>';
      }
      function cupGraphic(second){
        const landed=second&&!snap,dy=landed?0:-45;
        const cup=snap&&second?wire:gold,face=second?mint:'#96abc1';
        const ridges=[-28,-15,0,15,28].map(x=>'<path d="M'+x+' 0 L'+x*.77+' 64" opacity=".36"/>').join('');
        return '<path fill="#263341" stroke="#668195" d="M38 142l91 -44 209 21v11l-91 50L38 155Z"/>'+
          '<path fill="'+face+'" fill-opacity=".1" stroke="'+face+'" d="M38 142l91 -44 209 21-91 49Z"/>'+
          '<path fill="none" stroke="#7393aa" opacity=".65" d="M247 168v12M86 121l201 21M98 148l92 -44M158 155l91 -44M220 164l89 -47"/>'+
          '<path fill="'+face+'" fill-opacity=".18" stroke="'+face+'" d="M139 130l48 -23 63 7-46 24Z"/>'+
          '<path d="M187 125v-50" stroke="'+mint+'" stroke-dasharray="3 4"/>'+
          '<path d="M197 122l54 -34h81" stroke="'+face+'" fill="none"/>'+
          '<text x="254" y="82" fill="'+face+'">原面 '+demo.face+'</text>'+
          '<g transform="translate(187 '+(61+dy)+')" fill="#202d37" stroke="'+cup+'" stroke-width="1.5">'+
          '<path d="M31 12C70 -1 63 51 29 45L30 37C49 40 56 13 32 20Z"/>'+
          '<path d="M-36 0L-28 64C-27 77 27 77 28 64L36 0Z"/>'+ridges+
          '<ellipse rx="36" ry="10"/><ellipse rx="30" ry="6" fill="#18232c"/>'+
          '<path d="M-32 31C-31 43 31 43 32 31M-30 51C-26 63 26 63 30 51" fill="none" opacity=".38"/></g>'+
          '<path d="M184 '+(125+dy)+'L112 '+(85+dy/2)+'H39" fill="none" stroke="'+cup+'"/>'+
          '<text x="39" y="'+(79+dy/2)+'" fill="'+cup+'">杯底枢轴</text>'+
          dot(187,125,mint)+dot(187,125+dy,cup);
      }
      function display(i){
        const second=i===1;
        for(const [j,b] of [...bar.children].entries())b.setAttribute('aria-pressed',String(i===j));
        canvas.innerHTML='<svg viewBox="0 0 372 193" role="img" aria-label="'+title+' · '+choices[i]+'">'+
          (scan?scanGraphic(second):cupGraphic(second))+'</svg>';
        status.replaceChildren();
        if(scan){
          field('表层 · 01','命中');
          field('内层 · 02',second?'命中':'被遮挡');
        }else if(snap){
          field('枢轴','base');field('吸附','face');field('目标原面',demo.face);
        }else if(replay){
          field('已保存回执',demo.receipts+' 份');field('复测',demo.checks+' / '+demo.checks);field('重放','通过');
        }else{
          field('移动点数',second?demo.moved:'—');
          field('选区外变化',second?demo.outside:'—');
          field('落点误差',second?demo.error_mm+' mm':'—');
        }
      }
      if(replay)bar.remove();
      else choices.forEach((label,i)=>bar.append(button('',label,()=>display(i))));
      display(replay?1:0);
      return view;
    }
    function checklist(item){
      const groups={
        connect:[['总线','pcme --actor {actor} status'],['SDK','Client(actor="{actor}")'],['MCP','--mcp --client {actor}']],
        surface:[['N','网格检查'],['Alt + N','面朝向'],['U','UV 与纹理'],['L','材质与渲染'],['F9','输出 PNG']],
        motion:[['K','绑定与动画'],['1','骨架'],['2','蒙皮'],['3','控件'],['4','动画']],
        recover:[['Ctrl + Shift + S','工程与恢复'],['Ctrl + Alt + S','留恢复点'],['Ctrl + Alt + Z','时间线'],['Ctrl + Alt + P','归档 .pcmez'],['Ctrl + E','文件交换']]
      };
      const box=tag('section','pc-keys');
      const connect=item.slug==='connect';
      box.append(tag('h3','',connect?'客户端标识':'工作台快捷键'));
      const list=tag('dl');
      for(const [key,label] of groups[item.slug]){
        const term=tag('dt');
        if(connect)term.textContent=key;
        else for(const k of key.split(' + '))term.append(tag('kbd','',k));
        const v=tag('dd','',label);
        if(connect)v.dataset.pcText=label;
        list.append(term,v);
      }
      box.append(list);
      return box;
    }
    function stepList(item){
      const wrap=tag('section','pc-steps');
      const steps=tag('ol');
      for(const [title,text] of item.steps){
        const li=tag('li');
        li.append(tag('h3','',title),tag('p','',text));
        steps.append(li);
      }
      const checks=tag('section','pc-checks');
      for(const [title,detail] of [['怎样算通过',item.pass],['遇到问题',item.fail]]){
        const card=tag('div');
        card.append(tag('h4','',title),tag('p','',detail));
        checks.append(card);
      }
      wrap.append(steps,checks);
      return wrap;
    }
    function references(item){
      const section=tag('section','pc-terms');
      section.append(tag('h3','','本节名词'));
      for(const [word,def] of item.terms){
        const row=tag('details');
        row.append(tag('summary','',word),tag('p','',def));
        section.append(row);
      }
      section.append(external('PCME 原生接入文档',guideURL));
      return section;
    }
    function lesson(item){
      const content=tag('div','pc-content');
      const top=tag('header','pc-head');
      const order=lessons.indexOf(item);
      top.append(tag('div','pc-overline','PCME  /  '+item.num+'  —  '+lessons.length),
        tag('h2','',item.title),tag('p','pc-goal',item.goal));
      if(!order)top.append(tag('p','pc-lead',guide.intro));
      const grid=tag('div','pc-grid');
      const reading=tag('div','pc-reading');
      const extra=tag('aside','pc-extra');
      extra.setAttribute('aria-label','本节练习与操作指令');
      const intro=tag('p','pc-intro',item.intro);
      reading.append(intro);
      if(item.slug==='workflows')reading.append(matrix());
      if(item.slug==='tools')reading.append(toolbox());
      reading.append(stepList(item));
      if(item.slug==='setup')extra.append(packs());
      else if(index.lab[item.slug])extra.append(exercise(item));
      else if(item.slug!=='workflows')extra.append(checklist(item));
      const assign=tag('section','pc-assign');
      ask(assign,item);
      if(item.slug==='connect')cli(item,extra);
      extra.append(assign);
      if(item.slug!=='connect')cli(item,extra);
      extra.append(references(item));
      const nav=tag('nav','pc-turn');
      nav.setAttribute('aria-label','课程翻页');
      if(order)nav.append(button('pc-prev','← 上一节',()=>open(lessons[order-1].id)));
      const mark=button('pc-done','',()=>{
        if(done.has(item.id))done.delete(item.id);else done.add(item.id);
        persist('pcmeDone',[...done]);
        sync();
      });
      const next=contents[order+1];
      nav.append(mark,go((order===lessons.length-1?'':'下一节 · ')+next.title,next.id,'pc-next'));
      grid.append(reading,extra);
      content.append(top,grid,nav,tag('p','pc-limit',index.offline));
      return content;
    }
    function faq(active){
      const body=tag('div','pc-content pc-faq');
      const top=tag('header','pc-head');
      top.append(tag('div','pc-overline','PCME  /  FAQ'),tag('h2','','常见问题'));
      body.append(top);
      const links=['connect','connect','handback','trial','setup','inspect','setup','motion','surface','setup'];
      guide.faq.forEach(([q,a],i)=>{
        const row=tag('details','pc-faq-row');
        row.append(tag('summary','',q),tag('p','',a));
        if(links[i])row.append(go(byId.get('pcme-'+links[i]).title,'pcme-'+links[i]));
        row.open=active===faqKeys[i];
        row.ontoggle=()=>{
          if(!body.isConnected||sandbox.hidden)return;
          if(row.open)permalink(faqKeys[i]);
          else if(location.hash==='#'+faqKeys[i])permalink('pcme-faq');
        };
        body.append(row);
      });
      body.append(go('回到第一节','pcme'));
      return body;
    }
    function open(id){
      ui.close();
      $('#results').hidden=true;
      ui.selectView(false,false,true);
      current=toolKeys.has(id)?byId.get('pcme-tools'):taskKeys.has(id)?byId.get('pcme-workflows'):
        faqKeys.includes(id)||id==='pcme-faq'?contents.at(-1):byId.get(id)||lessons[0];
      if(taskKeys.has(id))selection=taskKeys.get(id);
      if(toolKeys.has(id))toolChoice=toolKeys.get(id);
      picker.value=current.id;
      crumb.textContent=guide.title+'  /  '+(current.pcme?'第 '+current.num+' 节':'常见问题');
      permalink(id);
      persist('pcmeLast',id);
      page.replaceChildren(current.pcme?lesson(current):faq(id));
      page.scrollTop=0;
      updateClient();
      sync();
      const active=$('[aria-current="step"]',toc);
      if(active)active.scrollIntoView({block:'nearest'});
      page.focus({preventScroll:true});
      if(faqKeys.includes(id))$('details[open]',page).scrollIntoView({block:'nearest'});
    }
    function resume(){
      const id=read('pcmeLast');
      open(accepts(id)?id:'pcme');
    }
    return {entry,accepts,open,resume,updateClient,sync,summary,taskLinks,search};
  };
})();
