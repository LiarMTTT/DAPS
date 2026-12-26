// A tutorial task graph. Dependencies, alternatives and rework targets have different meanings.
(() => {
  'use strict';
  const colors = {
    R05:['#ffb4d2','#b95d87'], ta:['#f4bfee','#aa629c'], surface:['#9ae8d9','#348372'],
    prep:['#d0d9e4','#6e7b8d'], R01:['#a8d4ff','#436fa4'], R02:['#bcb2ff','#755bbb'],
    R03:['#ffbc8b','#b8622f'], R04:['#85e4c4','#278269'], gate:['#fcdf7e','#916423'],
    look:['#b9b2ff','#68589d'], motion:['#95d8ff','#367599'], parts:['#a8d4ff','#4376a2']
  };
  const routes = [
    {id:'R01',title:'手工起模',full:'手工单片起模',when:'没有合适的模板',intro:'从一片四边面开始，自己决定眼口和关节的布线。',before:['1','2','3','4','5','6']},
    {id:'R02',title:'素体拟合',full:'标准素体拟合',when:'有接近原画的基础网格',intro:'按设定调整已有素体，尽量保留原来可用的点序、贴图和绑定。',before:['1','2'],split:'只选一个部位',fork:[['头部','H','HC'],['身体','B','BC']],after:['3']},
    {id:'R03',title:'初模续修',full:'接手初模续修',when:'已有生成或外来模型',intro:'把初模拆到部件检查，分别决定保留、重铺，还是转去另一条路线重做。',before:['1','2','3'],split:'按部件分别选',fork:[['能复用','K'],['仅保形','T']],after:['4']},
    {id:'R04',title:'捏脸与捏身形',full:'捏脸与捏身形',when:'有模型，想自己调外形',intro:'按自己的设定调整外形。捏脸和调整身形分开保存、分别复验。',before:['1','2'],split:'本轮二选一',fork:[['捏脸','H1','H2','H3','H4','H5'],['捏身形','B1','B2','B3','B4','B5','B6']],after:['3','4']}
  ];
  const phases = [
    ['prep','开工准备','统一目标、参考与机位'],
    ['lanes','选择路线','同一角色可按部件选择不同路线'],
    ['parts','部件制作','先核对粗模，再按实际部件展开'],
    ['parallel','外观与动作','从同一份网格出发，两线可并行'],
    ['tech','TA 资产转换','四条制作路线在外观就绪后可接入，已有成品可从 R05 直接开始'],
    ['delivery','回读与交付','外观和动作在 P14 汇合']
  ];
  const prep=['BOOT','P00','REF','P01'];
  const ready=['R05-1','R05-2','R05-3'];
  const options=['TA01','TA02','TA03','TA04'];
  const regions=['T02','T03','T04','T05'];
  const taTasks=[...ready,'T00',...options,'T01',...regions,'T06','T07','T08'];
  const endpoints=['R01-6','R02-3','R03-4','R04-4'];
  const taName='技术美术 · NPR + PBR';
  const motionLine=['P11','C01','C02','C03','P12','P13'];
  const phasesById = {prep,parts:['P02','P03','P04','P06','P05','P07','P08'],parallel:['P09','P10',...motionLine],delivery:['P14','P15']};
  const gates=new Set(['C03','P02','P08','T06','T07','T08','P10','P13','P15','R01-6','R02-HC','R02-BC','R03-4','R04-H5','R04-B6','R04-4']);
  const references={
    C01:'controls-1',C02:'controls-4',C03:'controls-2',
    'R05-1':'start-1','R05-2':'finish-4','R05-3':'finish-5',T00:'finish-5',TA01:'basics-4',
    TA02:'finish-5',TA03:'finish-4',TA04:'finish-5',T01:'finish-3',T02:'motion-3',T03:'shape-5',
    T04:'finish-4',T05:'shape-6',T06:'finish-5',T07:'finish-6',T08:'finish-6',
    BOOT:'start-2',P00:'start-1',REF:'start-4',P01:'start-5',P02:'basics-3',P03:'shape-4',P04:'poly-5',P05:'basics-2',P06:'shape-5',P07:'shape-5',
    P08:'finish-2',P09:'finish-3',P10:'finish-5',P11:'motion-2',P12:'motion-3',P13:'motion-5',P14:'finish-6',P15:'finish-6',
    R01:['poly-1','basics-1','poly-3','shape-4','poly-5','basics-3'],
    R02:['shape-1','start-5','shape-2','motion-3','shape-3','motion-2','finish-6'],
    R03:['start-4','shape-1','finish-2','finish-2','finish-1','finish-4'],
    R04:['shape-1','start-5','shape-2','basics-3','motion-3','motion-3','motion-3','shape-3','basics-2','motion-1','shape-3','shape-3','motion-2','finish-6','start-1']
  };
  // Suggested reading on the geometry behind the task. These are optional lessons.
  const reading={
    C01:['controls-3','controls-6','posing-3','posing-5'],
    C02:['controls-3','controls-5','posing-1','posing-2','posing-6'],
    C03:['controls-4','controls-5','controls-6','posing-2','posing-4'],
    'R05-1':['finish-5'],'R05-2':['finish-3'],TA01:['finish-5'],TA02:['basics-4'],TA03:['subd-6'],
    TA04:['basics-3'],T01:['basics-4'],T02:['finish-5'],T03:['finish-5'],T04:['finish-5'],T05:['finish-5'],T06:['finish-4'],T07:['motion-4'],
    BOOT:['start-3'],P00:['basics-5'],P01:['basics-6'],P02:['poly-1'],P03:['subd-2','subd-5'],
    P04:['motion-2'],P05:['shape-6','nurbs-3'],P06:['nurbs-1','nurbs-2'],P07:['subd-3','nurbs-4'],
    P08:['poly-4','nurbs-6'],P09:['finish-4','subd-6'],P10:['basics-4'],P11:['motion-1','controls-1','controls-4'],
    P12:['poly-5','posing-3','posing-4'],P13:['motion-4','controls-6','posing-5'],P14:['basics-5'],P15:['start-1'],
    'R01-1':['basics-2','basics-3'],'R01-2':['poly-2','subd-1'],'R01-3':['subd-5'],
    'R01-4':['poly-3','subd-3'],'R01-5':['subd-4'],'R01-6':['basics-6'],
    'R02-1':['finish-1'],'R02-H':['motion-3'],'R02-B':['motion-1'],'R02-3':['nurbs-5'],
    'R03-1':['shape-1'],'R03-2':['basics-4'],'R03-3':['poly-4'],'R03-K':['poly-6'],
    'R03-T':['nurbs-6','poly-3'],'R03-4':['finish-3'],
    'R04-H1':['motion-3'],'R04-H2':['shape-2'],'R04-H3':['shape-4'],'R04-H4':['poly-3'],
    'R04-B1':['basics-2'],'R04-B2':['shape-3'],'R04-B3':['motion-4'],'R04-B4':['basics-3'],'R04-B6':['poly-5']
  };
  const rollback={
    'R05-1':[],'R05-2':['R05-1'],'R05-3':['R05-2'],T00:['R05-3','P10'],TA01:['T00'],TA02:['T00'],TA03:['T00','P09'],TA04:['T00'],
    T01:['T00'],T02:['T01'],T03:['T01'],T04:['T01'],T05:['T01'],T06:['T00','T01'],T07:['T06','T03'],T08:['T07'],
    'BOOT':[],'P00':['BOOT'],'REF':['P00'],'P01':['REF'],'P02':['P01'],'P03':['P02'],'P04':['P02'],'P05':['P04'],'P06':['P03','P04'],
    'P07':['P04','P05'],'P08':['P03','P04','P06','P07'],'P09':['P08'],'P10':['P09','P02'],
    C01:['P11'],C02:['C01','P11'],C03:['C02','P11'],
    'P11':['P04','P08'],'P12':['P03','P11'],'P13':['P07','P11','P12'],'P14':['P09','P10','P11','P13'],'P15':['P14'],
    'R01-6':['R01-1','R01-2','P01'],'R02-2':['R02-1'],'R02-H':['R02-2'],'R02-B':['R02-2'],
    'R02-3':['R02-2'],'R03-3':['R03-2','R01-1','R02-1'],'R03-4':['R03-3'],
    'R04-2':['R04-1'],'R04-H5':['R04-H2','R04-H3','R04-H4'],'R04-B6':['R04-B2','R04-B3','R04-B4'],'R04-3':['R04-2']
  };
  const routeCode=id=>id.split('-')[0];
  function makeGraph(data) {
    const byId=new Map();
    function add(id,phase,tint,extra={}) {
      const raw=data.tasks[id];
      if(!raw)throw new Error('Missing task '+id);
      const [tone,line]=colors[tint];
      const task={...raw,id,phase,tint,tone,line,num:id,task:true,gate:gates.has(id),prev:[],next:[],...extra};
      task.en=task.route ? task.route.full : phases.find(a=>a[0]===phase)[1];
      if(phase==='tech')task.en=ready.includes(id)?'R05 · 成品直达':taName;
      task.work=data.work[id].map(plan=>({...data.plans[plan],plan}));
      task.lesson=task.route?references[tint][task.order]:references[id];
      byId.set(id,task);
      return task;
    }
    function connect(from,to) {
      byId.get(from).next.push(to);
      byId.get(to).prev.push(from);
    }
    function sequence(ids) {
      ids.slice(1).forEach((id,i)=>connect(ids[i],id));
    }
    for(const id of prep)add(id,'prep','prep');
    sequence(prep);
    for (const r of routes) {
      const names=xs=>xs.map(key=>r.id+'-'+key);
      r.trunk=names(r.before);
      r.arms=(r.fork||[]).map(([title,...keys])=>({title,ids:names(keys)}));
      r.end=names(r.after||[]);
      r.path=[...r.trunk,...r.arms.flatMap(a=>a.ids),...r.end];
      r.path.forEach((id,order)=>{
        const arm=r.arms.find(x=>x.ids.includes(id));
        add(id,'lanes',r.id,{route:r,order,arm:arm?.title});
      });
      connect('P01',r.path[0]);
      sequence(r.trunk);
      for(const arm of r.arms)sequence([r.trunk.at(-1),...arm.ids,r.end[0]]);
      sequence(r.end);
    }
    for(const phase of ['parts','parallel','delivery']){
      for(const id of phasesById[phase]) {
        const tint=gates.has(id)?'gate':phase!=='parallel'?'parts':id==='P09'||id==='P10'?'look':'motion';
        add(id,phase,tint);
      }
    }
    for(const id of taTasks) {
      const tint=ready.includes(id)?'R05':regions.includes(id)?'surface':gates.has(id)?'gate':'ta';
      add(id,'tech',tint);
    }
    sequence([...ready,'T00']);
    connect('P10','T00');
    for(const id of options)sequence(['T00',id,id==='TA02'||id==='TA03'?'T01':'T06']);
    for(const id of regions)sequence(['T01',id,'T06']);
    sequence(['T06','T07','T08']);
    for(const r of routes)connect(r.path.at(-1),'P02');
    // This is a teaching path. Keep the production prerequisites intact.
    sequence(motionLine.slice(0,-1));
    for(const [id,req] of Object.entries(data.requires)) {
      if(id>='P03')for(const from of req)if(id!=='P12'||from!=='P11')connect(from,id);
    }
    for(const task of byId.values()) {
      task.back=rollback[task.id]||task.prev;
      task.proof=data.proof[task.id];
      task.intro=[task.goal,task.input,task.steps.join(' '),task.pass,task.fail,task.arm,task.proof,task.result,...task.materials,...task.work.map(k=>k.id+' '+k.name+' '+k.plan)].join(' ');
      if(task.id==='P03')task.samples=data.head;
      if(task.id==='P13')task.samples=data.motion.slice(0,7);
      if(task.id==='P14')task.samples=data.motion.slice(7);
      if(task.samples)task.intro+=' '+task.samples.map(s=>s.id+' '+s.title).join(' ');
    }
    return byId;
  }

  // Each pathway has its own line illustration. These are labels for the graph, not editable assets.
  const drawings = {
    R01:'<path d="M6 59 16 33 30 18 50 8 77 14 91 33 76 57 51 70 26 71Z" fill="currentColor" opacity=".1"/><path d="M6 59 16 33 30 18 50 8 77 14 91 33 76 57 51 70 26 71ZM16 33l16 4 17-9 18 2 24 3M30 18l9 7 17-8 21-3M39 25l-7 12-8 16-18 6M50 8l6 9-7 11-4 12-1 15 7 15M77 14 67 30 62 42 58 54l-7 16M24 53l20 2 14-1 18 3M26 71l-2-18m0 0 21-13 17 2 20 4"/><path d="m32 37 17-9-4 12-21 13z" fill="currentColor" fill-opacity=".54"/><g fill="currentColor"><circle cx="32" cy="37" r="2.8"/><circle cx="49" cy="28" r="2.8"/><circle cx="45" cy="40" r="2.8"/><circle cx="24" cy="53" r="2.8"/></g>',
    R02:'<path d="m46 4-17 6-8 18 4 19 6 10 15 9 15-9 6-10 4-19-8-18zM29 10l17 9 17-9M46 4v62M21 28l16-3 9 5 9-5 16 3M37 25l-3-12m21 12 3-12M24 36l13 2 9-8 9 8 13-2M28 30l9 2-5 3zM64 30l-9 2 5 3zM25 47l12-9 4 7 5 1 5-1 4-7 12 9M25 47l13 6 8-2 8 2 13-6M38 53l8 5 8-5M31 57l4 6-2 8-16 5M61 57l-4 6 2 8 16 5"/><path d="M8 19h79M8 42h79M12 66h72M15 5v68m62-68v68" stroke-dasharray="3 4" opacity=".48"/>',
    R03:'<path d="M8 23 42 5 60 15 27 34zM8 28l19 11v28L8 55zM32 39l31-18v29L32 67zM71 26l18-10v28L71 54z"/><path d="M8 23l36-1-2-17M8 28l19 24L8 55M32 39l16 8 15-26M32 67l16-20 15 3M48 47v11M71 26l18 18M27 34l17-12 16-7"/><path d="m39 74 31-18 15 7M67 62l-2 9m5-13 8 2" stroke-dasharray="3 4"/>',
    R04:'<path d="M49 9 34 6 19 12 11 28l3 15 4 10 10 8 3 11M49 9l7 10 1 8-4 7 8 10-6 2 1 5-4 3 2 5-5 5-10 3-1 7M27 38l4 8 11 5 1 8M27 38 17 24l17-7 17 3M34 6v11l9 11 14-1M43 28l-4 9 10-2-6-7-16 10M49 35l4-1M31 46l-13 7M42 51l10 3m-9 5 6 5M28 61l11 6M71 9v57M85 13v55"/><g fill="currentColor"><circle cx="71" cy="27" r="4"/><circle cx="85" cy="46" r="4"/></g>'
  };
  function illustration(id) {
    return '<svg viewBox="0 0 96 80" class="route-art" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.35" stroke-linejoin="round" stroke-linecap="round">'+drawings[id]+'</svg>';
  }
  window.createTaskMap = function(ui) {
    const {$,$$,tag,button,icon,color,nodes,navigate,close,read,persist,notify}=ui;
    const data=window.dapsTaskData;
    const jobs=makeGraph(data);
    const uses=new Map();
    for(const t of jobs.values()) {
      t.lessons=[t.lesson,...(reading[t.id]||[])];
      for(const id of t.lessons) {
        if(!nodes.get(id)?.parent)throw new Error('Unknown lesson '+id+' for '+t.id);
        if(!uses.has(id))uses.set(id,[]);
        uses.get(id).push(t);
      }
    }
    const board=$('#board'), trail=$('#trail'), flow=$('#workflow'), tracks=$('#tracks');
    const stageSelect=$('#stage-select'),mini=$('#navigator');
    let lookMode=read('taOption')||'';
    let filter='all', stage='prep', active=null, last=read('taskLast');
    let focusedTask=null, viewWidth=0, viewTop=0, viewHeight=0, viewY=0;
    let mobile=false, narrow=false, beside=false, techFocus=false, focusedRoute=null, resizeFrame, pendingScroll, pauseHover=0;
    const checks={...read('taskChecks')};
    const currentChoice={...read('taskBranch')};
    const decisions={
      'R02-2':['头身已焊接或尚未选定部位','只测量，暂不拟合'],
      'R03-3':['轮廓也不合用','该部件转 R01 或 R02 重做'],
      'R04-4':['只需定制外形','交回对照图与副本，在此结束']
    };
    const checked=id=>Number.isInteger(checks[id]) ? checks[id]&7 : 0;
    const complete=id=>checked(id)===7;
    const style=(el,tint)=>{
      const [tone,line]=colors[tint];
      color(el,{tone,line}); return el;
    };
    function taskTitle(t) { return t.arm?t.arm+' · '+t.title:t.title; }
    const pill=(cls,text)=>tag('span',cls,text);
    const control=(name,label,action)=>{
      const btn=button(name,label,action);
      btn.type='button';
      return btn;
    };
    function change(id,value) {
      checks[id]=value;
      if(!value) delete checks[id];
      persist('taskChecks',checks);
      remember(id);
      updateProgress();
      if(value===7) notify('已练完「'+jobs.get(id).title+'」');
    }
    function makeNode(id) {
      const t=jobs.get(id);
      const frame=t.frame=style(tag('div','job'+(t.gate?' gate':'')+(t.arm?' option-job':'')),t.tint);
      frame.dataset.job=id;
      const el=t.el=control('job-main','',()=>ui.pick(t));
      el.dataset.id=id;
      el.setAttribute('aria-controls','preview');
      el.setAttribute('aria-label',id+' '+taskTitle(t));
      const code=t.arm ? (t.arm+' '+(t.armNo||'')) : t.route?.end[0]===id ? t.id+' · 汇合' : t.id;
      const caption=tag('span','job-meta');
      caption.append(pill('job-code',code),pill('job-status',t.gate?'复核':''));
      const text=tag('strong','job-title',t.title);
      el.append(caption,text,pill('job-goal',t.goal));
      if(decisions[id]) {
        const [when,what]=decisions[id];
        const rule=tag('span','decision');
        rule.append(pill('condition',when),pill('consequence',what));
        el.append(rule);
      }
      const tick=control('tick','',()=>change(id,complete(id)?0:7));
      tick.innerHTML=icon('check');
      const pin=control('node-tack','',()=>ui.tack(t));
      pin.innerHTML=icon('pin');
      frame.append(el,tick,pin);
      if(endpoints.includes(id)||id==='P10'){
        const onward=control('ta-transfer',id==='P10'?'全套资产 · TA 转换':'资产齐备后转 TA',()=>navigate(jobs.get('T00')));
        onward.insertAdjacentHTML('beforeend',icon('go'));
        onward.title='完整材质和贴图已就绪时，直接进入技术美术';
        frame.append(onward);
      }
      ui.bind(t,frame,()=>performance.now()<pauseHover);
      return frame;
    }
    function phaseTitle(id) {
      const i=phases.findIndex(p=>p[0]===id),[,title,description]=phases[i];
      const row=tag('div','phase-title');
      const span=tag('span','phase-name');
      span.append(pill('phase-no','0'+(i+1)),tag('b','',title));
      row.append(span,pill('phase-help',description));
      return row;
    }
    function buildLane(r) {
      const lane=r.el=style(tag('section','lane'),r.id);
      lane.dataset.lane=r.id;
      const heading=control('lane-heading','',()=>selectRoute(filter===r.id?'all':r.id,true));
      heading.title='单独查看'+r.full;
      const main=tag('span','lane-copy');
      main.append(pill('route-code',r.id),tag('strong','',r.full),pill('route-hint',r.when));
      heading.append(main);
      heading.insertAdjacentHTML('beforeend',illustration(r.id));
      const deck=tag('div','deck');
      for(const id of r.trunk) {
        deck.append(makeNode(id));
      }
      if(r.arms.length) {
        const split=tag('div','split');
        split.append(pill('split-label',r.split));
        for (const arm of r.arms) {
          const path=arm.el=tag('div','arm');
          path.dataset.arm=arm.title;
          for (const [index,id] of arm.ids.entries()) {
            const t=jobs.get(id);
            t.armNo=arm.ids.length>1?String(index+1):'';
            path.append(makeNode(id));
          }
          split.append(path);
        }
        deck.append(split);
      }
      for(const id of r.end){
        deck.append(makeNode(id));
      }
      const startHere=control('lane-nav','↑ 上一步 · P01',()=>navigate(jobs.get('P01')));
      const leave=control('lane-nav',r.id==='R04'?'继续完整角色 · P02 ↓':'完成本路线 · 接 P02 ↓',()=>{
        focusedRoute=r.id;
        navigate(jobs.get('P02'));
      });
      lane.append(startHere,heading,tag('p','lane-intro',r.intro),deck,leave);
      return lane;
    }
    function block(cls,items){
      const wrapper=tag('div',cls);
      wrapper.append(...items.map(id=>makeNode(id)));
      return wrapper;
    }
    function buildTA() {
      const top=style(control('route-select','',()=>selectRoute('R05',true)),'R05');
      top.dataset.filter='R05';
      top.append(tag('small','','R05'),tag('span','','成品转 TA'));
      $('#routes').append(top);
      const fast=control('fast-entry','已有成品？直达 NPR + PBR',()=>selectRoute('R05',true));
      fast.insertAdjacentHTML('beforeend',icon('go'));
      $('#prep').prepend(fast);
      const panel=$('#tech');
      const origin=style(tag('section','ta-origin'),'R05');
      const title=control('ta-hero','',()=>selectRoute(filter==='R05'?'all':'R05',true));
      title.title='切换成品路线与全图';
      title.append(pill('ta-route','R05'),tag('strong','','成品模型直接转换'),pill('ta-goal','使用自己的工程与贴图，跳过起模、拓扑和绑定。'));
      title.insertAdjacentHTML('afterbegin',window.dapsDiagrams.materialIcon);
      const quick=control('fast-prompt','复制整套转换指令',()=>ui.quick(jobs.get('R05-1')));
      quick.insertAdjacentHTML('afterbegin',icon('copy'));
      const shell=tag('div','ta-mast');
      shell.append(title,quick);
      origin.append(shell,block('ta-ready',ready));
      const pick=pill('ta-label','按用途选一档 · 可直接进入');
      const area=pill('ta-label','按实际部件分别校准 · 仅处理存在的分区');
      const exit=tag('div','ta-end');
      exit.append(tag('strong','','成品转换可在这里交回'),tag('span','','继续制作完整角色时，携带新材质与动作结果进入 P14。'));
      const source=tag('div','ta-source');
      source.append(tag('b','','来自 R01–R04'),tag('span','','外观线完成 P10 后可转入 TA。已符合目标风格可直接交付复核。'));
      const pair=tag('div','ta-paths');
      pair.append(source,origin);
      panel.append(phaseTitle('tech'),pair,makeNode('T00'),pick,block('ta-options',options),makeNode('T01'),area,block('ta-regions',regions),makeNode('T06'),makeNode('T07'),makeNode('T08'),exit);
    }
    const stageButtons=[];
    function build() {
      for(const [idx,[key,title]] of phases.entries()) {
        const to=control('stage-link','',()=>jumpStage(key));
        to.append(tag('small','','0'+(idx+1)),tag('span','',title));
        stageButtons.push(to);
        $('.stage-steps').append(to);
        stageSelect.add(new Option('0'+(idx+1)+' '+title,key));
      }
      stageSelect.onchange=()=>jumpStage(stageSelect.value);
      const all=control('route-select','全路线',()=>selectRoute('all',true));
      all.dataset.filter='all';
      all.insertAdjacentHTML('afterbegin',icon('map'));
      $('#routes').append(all);
      $('#prep').append(phaseTitle('prep'),block('prep-row',prep));
      const lanes=tag('div','lane-fields');
      for(const r of routes){
        const select=control('route-select','',()=>selectRoute(r.id,true));
        select.append(tag('small','',r.id),tag('span','',r.title));
        select.dataset.filter=r.id;
        $('#routes').append(style(select,r.id));
        lanes.append(buildLane(r));
      }
      $('#lanes').append(phaseTitle('lanes'),lanes);
      buildTA();
      $('#parts').append(phaseTitle('parts'),makeNode('P02'),block('foundation',['P03','P04']),block('items',['P06','P05','P07']),makeNode('P08'));
      const left=style(block('line look',['P09','P10']),'look');
      const right=style(block('line motion',motionLine),'motion');
      left.prepend(pill('line-caption','外观线'));
      right.prepend(pill('line-caption','动作线'));
      const columns=tag('div','two-lines');columns.append(left,right);
      $('#parallel').append(phaseTitle('parallel'),columns);
      $('#delivery').append(phaseTitle('delivery'),makeNode('P14'),makeNode('P15'));
      const end=tag('div','tail');
      end.append(tag('strong','','P15 · 交回创作者确认'),tag('span','','勾选仅记录学习进度，实际成品由创作者验收。'));
      $('#delivery').append(end);
      $('#resume').onclick=()=>navigate(resumeTask());
      for(const [id,t] of jobs) nodes.set(id,t);
    }
    function resumeTask(){
      const t=jobs.get(last);
      if(filter==='R05')return t?.phase==='tech'?t:jobs.get('R05-1');
      return t||jobs.get('BOOT');
    }
    function refreshResume(){
      const t=resumeTask(),resume=$('#resume');
      resume.textContent=t.id===last?'继续 · '+t.id:filter==='R05'?'开始转换':'开始第一步';
      resume.title=t.id===last?'继续「'+t.title+'」':'查看「'+t.title+'」';
    }
    function remember(id) {
      last=id;
      if(id) persist('taskLast',id);
      const route=jobs.get(id)?.route;
      if (route) focusedRoute=route.id;
      const t=jobs.get(id);
      if(t?.arm) {
        currentChoice[route.id]=t.arm;
        persist('taskBranch',currentChoice);
      }
      if(options.includes(id)) {lookMode=id;persist('taOption',id);}
      if((id==='T01'||regions.includes(id))&&!['TA02','TA03'].includes(lookMode)){lookMode='';persist('taOption','');}
      refreshResume();
    }
    function updateProgress() {
      let count=0;
      for(const [id,t] of jobs) {
        const v=checked(id), tick=$('.tick',t.frame), state=$('.job-status',t.el);
        t.frame.classList.toggle('practiced',v===7);
        t.frame.classList.toggle('partial',!!v&&v!==7);
        tick.setAttribute('aria-pressed',String(v===7));
        tick.title=v===7?'取消本项练习记录':'标记本项已练';
        tick.setAttribute('aria-label',tick.title+' · '+t.title);
        state.textContent=v===7?'已练':v?(v.toString(2).replace(/0/g,'').length+'/3'):t.gate?'复核':'';
        if (v===7) count++;
      }
      $('#tally').textContent='已练 '+count+' 项';
      for(const mark of $$('[data-marker]',mini))mark.classList.toggle('marked',complete(mark.dataset.marker));
      for (const card of $$('article.task-detail')){
        const id=card.dataset.id;
        $$('input.action-check',card).forEach((input,i)=>{input.checked=!!(checked(id)&(1<<i));});
        const mark=$('.job-mark',card);
        mark.setAttribute('aria-pressed',String(complete(id)));
        mark.innerHTML=icon('check')+(complete(id)?'已练完':'标为已练');
      }
    }
    function sync(shown,pins) {
      for(const t of jobs.values()){
        const pinned=pins.has(t.id);
        t.frame.classList.toggle('is-pinned',pinned);
        t.frame.classList.toggle('is-active',shown===t);
        const pin=$('.node-tack',t.frame);
        pin.setAttribute('aria-pressed',String(pinned));
        pin.title=pinned?'取消固定':'固定详情';
        pin.setAttribute('aria-label',pin.title+' · '+t.title);
      }
      const previous=active;
      active=shown?.task?shown:null;
      if(active!==previous){
        if(active){
          focusedTask=active;
          techFocus=active.phase==='tech';
        }
        paintFocus();
        if(!flow.hidden)followScroll();
      }
    }
    function setStage(key) {
      stage=key;
      board.dataset.stage=key;
      stageSelect.value=key;
      stageButtons.forEach((b,i)=>b.setAttribute('aria-current',String(phases[i][0]===stage)));
    }
    function followScroll(){
      // Keep the old reading position until the new column layout is ready.
      if(viewWidth===trail.clientWidth){
        viewTop=trail.scrollTop;
        viewHeight=trail.clientHeight;
        viewY=trail.getBoundingClientRect().top;
      }
      moveWindow();
      const y=trail.getBoundingClientRect().top+Math.min(105,trail.clientHeight*.16);
      if(filter==='R05'){setStage('tech');return;}
      let current=phases[0][0];
      for (const [key] of phases) {
        if(beside&&key==='tech')continue;
        if($('#'+key+' .phase-title').getBoundingClientRect().top<=y)current=key;
      }
      if(beside&&techFocus&&current!=='prep'&&current!=='delivery')current='tech';
      if(trail.scrollTop<4)current='prep';
      else if(trail.scrollHeight-trail.clientHeight-trail.scrollTop<3&&(!beside||!techFocus)) current='delivery';
      if(active&&boxes[active.id])current=active.phase;
      if(current!==stage)setStage(current);
    }
    function scrollToNode(el,offset=22){
      pauseHover=performance.now()+330;
      const delta=el.getBoundingClientRect().top-trail.getBoundingClientRect().top;
      trail.scrollTop+=delta-offset;
      followScroll();
    }
    function moveWindow(){
      const v=$('.mini-window',mini);
      if(!v)return;
      v.setAttribute('y',trail.scrollTop);
      v.setAttribute('height',Math.min(trail.clientHeight,board.offsetHeight));
      const range=trail.scrollHeight-trail.clientHeight;
      mini.setAttribute('aria-valuenow',String(range>0?Math.round(100*trail.scrollTop/range):0));
    }
    function minimap(base,edges) {
      mini.setAttribute('viewBox','-18 -12 '+(base.width+36)+' '+(base.height+24));
      const lines=edges.map(edge=>'<path d="'+edge.getAttribute('d')+'"/>');
      const blocks=Object.entries(boxes).map(([id,box])=>{
        const tone=colors[jobs.get(id)?.tint||id][0];
        const cls=(jobs.has(id)?'mini-job':'mini-branch')+(complete(id)?' marked':'');
        return '<rect class="'+cls+'" data-marker="'+id+'" x="'+box.l+'" y="'+box.t+'" width="'+(box.r-box.l)+'" height="'+(box.b-box.t)+'" fill="'+tone+'" rx="13"/>';
      });
      mini.innerHTML='<g class="mini-wires">'+lines.join('')+'</g>'+blocks.join('')+'<rect class="mini-window" x="0" width="'+base.width+'" rx="18"/>';
      moveWindow();
    }
    let grab=null;
    function mapY(e) {
      return new DOMPoint(e.clientX,e.clientY).matrixTransform(mini.getScreenCTM().inverse()).y;
    }
    function panTo(y){
      pauseHover=performance.now()+180;
      trail.scrollTop=y;
      followScroll();
    }
    mini.onpointerdown=e=>{
      if(e.button!==0)return;
      close();
      const y=mapY(e),offset=y-trail.scrollTop;
      grab=offset>=0&&offset<=trail.clientHeight?offset:trail.clientHeight/2;
      mini.setPointerCapture(e.pointerId);
      panTo(y-grab);
    };
    mini.onpointermove=e=>{if(grab!==null)panTo(mapY(e)-grab);};
    mini.onlostpointercapture=()=>{grab=null;};
    mini.onkeydown=e=>{
      const y=trail.scrollTop,h=trail.clientHeight;
      const keys={Home:0,End:trail.scrollHeight,ArrowUp:y-96,ArrowDown:y+96,PageUp:y-h*.85,PageDown:y+h*.85};
      if(Object.hasOwn(keys,e.key)){e.preventDefault();panTo(keys[e.key]);}
    };
    function jumpStage(key){
      close();
      focusedTask=null;
      techFocus=key==='tech';
      if(filter==='R05'&&key!=='tech')selectRoute('all',false);
      scrollToNode($('#'+key+' .phase-title'),17);
      setStage(key);
    }
    // Measure the usable scrollport, not the window. The stage index, pin shelf and
    // scrollbar all consume space before a second column can be offered.
    function arrange(){
      const w=trail.clientWidth;
      mobile=w<846;
      narrow=w<570;
      beside=filter==='all'&&w>=1050;
      const brief=w<(beside?1560:1050);
      const layout=(narrow?'narrow':mobile?'mobile':brief?'medium':'wide')+(beside?'-beside':'');
      const changed=board.dataset.size!==layout;
      if(changed)board.dataset.size=layout;
      board.classList.toggle('stacked',mobile);
      board.classList.toggle('skinny',narrow);
      board.classList.toggle('beside',beside);
      board.classList.toggle('folded',beside||w<752);
      board.classList.toggle('brief',brief);
      return changed;
    }
    function renderFilter(){
      const selected=routes.find(r=>r.id===filter);
      const direct=filter==='R05';
      board.classList.toggle('direct',direct);
      for(const [id] of phases)$('#'+id).hidden=direct&&id!=='tech';
      $('.ta-origin').hidden=!!selected;
      $('.ta-source').hidden=direct;
      $('.ta-source b').textContent=selected?'来自 '+selected.id+' · '+selected.full:'来自 R01–R04';
      $('#tech .phase-name b').textContent=direct?'成品模型转化与校准':'TA 资产转换';
      $('#tech .phase-help').textContent=direct?'技术美术 · daps-technical-art':selected?'完成 P10 后，可按目标风格转换整套资产':beside?'成品从 R05 开始，制作从 P10 接入':phases.find(p=>p[0]==='tech')[2];
      refreshResume();
      for (const r of routes) {
        r.el.hidden=!!selected && selected!==r;
        $('.lane-heading',r.el).title=selected?'返回四路总览':'单独查看'+r.full;
      }
      $$('.route-select').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===filter)));
      board.classList.toggle('solo',!!selected);
      const title=$('#lanes .phase-name b');
      title.textContent=selected?selected.full:'选择路线';
      $('#lanes .phase-help').textContent=selected?'点击路线标题返回四路总览':'按部件选路，完整角色汇合到 P02';
      for (const t of jobs.values()){
        const compact=!!t.arm&&!selected&&!mobile&&(t.tint==='R04'||board.classList.contains('brief'));
        $('.job-title',t.el).textContent=compact?t.short||t.title:t.title;
        if(t.arm) $('.job-code',t.el).textContent=(compact&&t.arm==='捏身形'?'身形':t.arm)+' '+t.armNo;
      }
    }
    function selectRoute(id,jump) {
      close();
      filter=id;
      focusedTask=null;
      arrange();
      techFocus=id==='R05';
      focusedRoute=id==='all'?null:id;
      renderFilter();
      draw();
      if(jump)jumpStage(id==='R05'?'tech':'lanes');
      if(!active)ui.routeLink(id);
    }
    function reveal(t) {
      if(filter==='R05'&&t.phase!=='tech')selectRoute('all',false);
      if(ready.includes(t.id)&&filter!=='all'&&filter!=='R05')selectRoute('R05',false);
      if(t.route && filter!=='all' && t.route.id!==filter)selectRoute(t.route.id,false);
      if(t.route && filter==='all' && mobile)selectRoute(t.route.id,false);
      focusedTask=t;
      techFocus=t.phase==='tech';
      remember(t.id);
      scrollToNode(t.frame,Math.min(trail.clientHeight*.4,230));
    }
    // Use the last drawn card bounds. By the time a resize observer runs the
    // browser may have already shortened the page and clamped its scrollTop.
    function keepPlace(t,resizing=false) {
      if(flow.hidden||!trail.clientWidth)return;
      const top=resizing?viewTop:trail.scrollTop;
      const h=resizing?viewHeight:trail.clientHeight;
      if(!h||(!t&&top<4))return;
      const visible=n=>{
        const b=n?.task&&boxes[n.id];
        return b&&b.t<top+h-15&&b.b>top+12;
      };
      const tech=stage==='tech'||(beside&&techFocus);
      const near=[...jobs.values()].filter(visible);
      const score=n=>Math.abs(boxes[n.id].y-top-h*.3)+((n.phase==='tech')===tech?0:h);
      const anchor=[t,active,focusedTask].find(visible)||near.sort((a,b)=>score(a)-score(b))[0];
      if(!anchor)return;
      // The tool strip can wrap onto two rows as the pin shelf opens.
      const previousY=resizing?viewY:trail.getBoundingClientRect().top;
      const offset=resizing?boxes[anchor.id].t-top:anchor.frame.getBoundingClientRect().top-previousY;
      return ()=>{
        if(flow.hidden||!anchor.frame.offsetWidth)return;
        focusedTask=anchor;
        techFocus=anchor.phase==='tech';
        const target=previousY+offset-trail.getBoundingClientRect().top;
        const safe=Math.min(Math.max(0,trail.clientHeight-72),Math.max(Math.min(offset,0),target));
        scrollToNode(anchor.frame,safe);
      };
    }
    function resize(){
      if(flow.hidden||!trail.clientWidth)return;
      const w=trail.clientWidth;
      const restore=viewWidth&&viewWidth!==w?keepPlace(active,true):null;
      viewWidth=w;
      if(arrange())renderFilter();
      restore?.();
      cancelAnimationFrame(resizeFrame);
      resizeFrame=requestAnimationFrame(()=>{
        draw();
        followScroll();
        ui.reposition();
      });
    }
    trail.addEventListener('wheel',e=>{
      if(!beside||e.ctrlKey||e.metaKey)return;
      techFocus=!!e.target.closest('#tech');
    },{passive:true});
    trail.addEventListener('scroll',()=>{
      if(ui.hovering())close();
      cancelAnimationFrame(pendingScroll);
      pendingScroll=requestAnimationFrame(()=>{followScroll();ui.reposition();});
    },{passive:true});
    // Generate the connectors from rendered button bounds to keep text selectable at any zoom.
    let inkEdges=[],boxes={},svgW=0;
    function measure(el,base){
      const r=el.getBoundingClientRect();
      return {l:r.left-base.left,r:r.right-base.left,t:r.top-base.top,b:r.bottom-base.top,x:r.left-base.left+r.width/2,y:r.top-base.top+r.height/2};
    }
    const vPort=(a,b,mid=(a.b+b.t)/2)=>{
      if(Math.abs(a.x-b.x)<1)return 'M'+a.x+','+a.b+'V'+(b.t-4);
      const dir=Math.sign(b.x-a.x),k=Math.min(8,Math.abs(b.x-a.x)/2,Math.max(0,mid-a.b-2),Math.max(0,b.t-mid-5));
      return 'M'+a.x+' '+a.b+'V'+(mid-k)+'q0 '+k+' '+dir*k+' '+k+' H'+(b.x-dir*k)+'q'+dir*k+' 0 '+dir*k+' '+k+' V'+(b.t-4);
    };
    const sidePort=(a,b)=>'M'+a.r+' '+a.y+'H'+(b.l-4);
    function draw(){
      if(flow.hidden||!board.clientWidth)return;
      const base=board.getBoundingClientRect();
      svgW=base.width;
      boxes={};
      for(const [id,t] of jobs) if(t.frame.offsetWidth)boxes[id]=measure(t.frame,base);
      for(const r of routes)if(r.el.offsetWidth)boxes[r.id]=measure($('.lane-heading',r.el),base);
      const primary=routes.filter(r=>boxes[r.id]);
      const taBox=measure($('#tech'),base);
      const parts=['P06','P05','P07'];
      const paths=['<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="4" refY="3.5" orient="auto" markerUnits="userSpaceOnUse"><path fill="#a6b7c9" d="M0 0 7 3.5 0 7z"/></marker><marker id="redo" markerWidth="7" markerHeight="7" refX="4" refY="3.5" orient="auto" markerUnits="userSpaceOnUse"><path fill="#ffaf67" d="M0 0 7 3.5 0 7z"/></marker></defs>'];
      function add(from,to,path,style='') {
        const t=jobs.get(to)||jobs.get(from);
        const tint=colors[routes.some(r=>r.id===to)?to:t?.tint||'prep'][0];
        paths.push('<path class="edge '+style+'" data-a="'+from+'" data-b="'+to+'" stroke="'+tint+'" marker-end="url(#arrow)" d="'+path+'"/>');
      }
      function down(from,to,m) { if(boxes[from]&&boxes[to])add(from,to,vPort(boxes[from],boxes[to],m)); }
      function across(from,to) {add(from,to,sidePort(boxes[from],boxes[to]));}
      function internal(ids){
        for(let i=1;i<ids.length;i++)down(ids[i-1],ids[i]);
      }
      if(filter!=='R05') {
        if(narrow)internal(prep);
        else for(let i=1;i<prep.length;i++)across(prep[i-1],prep[i]);
        for (const r of primary){
          const start=r.trunk[0],last=r.path.at(-1);
          if(!mobile || filter!=='all') down('P01',r.id,boxes.P01.b+18);
          down(r.id,start,boxes[start].t-14);
          internal(r.trunk);
          for(const arm of r.arms){
            down(r.trunk.at(-1),arm.ids[0],boxes[r.trunk.at(-1)].b+16);
            internal(arm.ids);
            down(arm.ids.at(-1),r.end[0],boxes[r.end[0]].t-16);
          }
          internal(r.end);
          if(!mobile || filter!=='all')down(last,'P02',boxes.P02.t-23);
        }
        down('P02','P03');down('P02','P04');
        down('P03','P06',boxes.P03.b+16);
        down('P04','P06',boxes.P04.b+16);
        down('P04','P05',boxes.P05.t-18);
        down('P04','P07',boxes.P07.t-18);
        across('P05','P07');
        for(const id of parts)down(id,'P08');
        down('P08','P09',boxes.P08.b+22);down('P08','P11',boxes.P08.b+22);
        internal(['P09','P10']);internal(motionLine);
        // In the parallel view the optional transfer runs in the gutter between
        // columns. All three outputs meet at the shared review below both columns.
        if(beside) {
          const join=boxes.P14.t-24;
          down('P10','P14',join);
          down('P13','P14',join);
          down('T08','P14',join);
          const a=boxes.P10,b=boxes.T00;
          const x=(measure($('#parallel'),base).r+taBox.l)/2;
          const y=a.b-17,land=b.t-17;
          add('P10','T00','M'+a.r+' '+y+' H'+(x-8)+'q8 0 8 -8 V'+(land+8)+'q0 -8 8 -8 H'+(b.x-7)+'q7 0 7 7 V'+(b.t-4),'bridge');
        } else {
          const outer=(from,x)=>{
            const a=boxes[from],b=boxes.P14;
            add(from,'P14','M'+a.x+' '+a.b+' v18 H'+x+' V'+(b.t-19)+' H'+b.x+' V'+(b.t-4),'long-way');
          };
          outer('P13',svgW-5);outer('P10',5);
          const a=boxes.P10,b=boxes.T00,src=measure($('.ta-source'),base);
          add('P10','T00','M'+a.x+' '+a.b+' v24 H'+(mobile?10:src.x)+' V'+(b.t-23)+' H'+b.x+' V'+(b.t-4));
          down('T08','P14',boxes.P14.t-22);
        }
        down('P14','P15');
      }
      if(boxes['R05-1']){
        if(mobile||beside)internal(ready);
        else for(let i=1;i<ready.length;i++)across(ready[i-1],ready[i]);
        down('R05-3','T00',boxes.T00.t-23);
      }
      const folded=board.classList.contains('folded');
      function fan(from,children) {
        const a=boxes[from];
        for(const [i,id] of children.entries()) {
          const b=boxes[id];
          down(from,id,!folded||i<2?a.b+17:b.t-17);
        }
      }
      function skirt(id,to,x){
        const a=boxes[id],b=boxes[to];
        add(id,to,'M'+a.x+' '+a.b+' v16 H'+x+' V'+(b.t-15)+' H'+b.x+' V'+(b.t-4),'shortcut-edge');
      }
      fan('T00',options);
      down('TA02','T01',folded?boxes.TA02.b+16:boxes.T01.t-19);
      const taLeft=Math.min(...[...options,...regions].map(id=>boxes[id].l));
      const taRight=Math.max(...[...options,...regions].map(id=>boxes[id].r));
      const gap=folded?9:13;
      skirt('TA01','T06',Math.max(5,taLeft-gap));
      skirt('TA04','T06',Math.min(svgW-5,taRight+gap));
      down('TA03','T01',boxes.T01.t-19);
      fan('T01',regions);
      for(const [i,id] of regions.entries()){
        down(id,'T06',folded&&i<2?boxes[id].b+16:boxes.T06.t-24);
      }
      internal(['T06','T07','T08']);
      tracks.setAttribute('viewBox','0 0 '+base.width+' '+base.height);
      tracks.innerHTML=paths.join('')+'<g id="rework"></g>';
      inkEdges=$$('.edge',tracks);
      minimap(base,inkEdges);
      paintFocus();
    }
    function paintFocus(){
      for (const path of inkEdges)path.classList.toggle('lit',!!active&&(path.dataset.a===active.id||path.dataset.b===active.id));
      for (const marker of $$('[data-marker]',mini))marker.classList.toggle('inspecting',marker.dataset.marker===active?.id);
      const layer=$('#rework',tracks);
      if(!layer)return;
      layer.replaceChildren();
      if(!active||!boxes[active.id])return;
      const dest=backFor(active).find(id=>boxes[id]);
      if(!dest)return;
      const a=boxes[active.id],b=boxes[dest];
      if(active.phase==='tech'&&Math.abs(a.x-b.x)>3&&Math.abs(a.y-b.y)>8)return;
      const sameArm=active.route && jobs.get(dest).route===active.route;
      const bounds=measure($('#'+active.phase),board.getBoundingClientRect());
      const side=a.x<bounds.x?'l':'r';
      let d;
      if(Math.abs(a.y-b.y)<8){
        if(a.l<b.r)return;
        d='M'+a.x+' '+a.t+' v-10 H'+b.x+' V'+(b.t-4);
      } else {
        const gap=Math.max(5,Math.min(12,(a.r-a.l)*.06));
        const margin=side==='l'?(sameArm?Math.min(a.l,b.l)-gap:Math.max(4,bounds.l-9)):(sameArm?Math.max(a.r,b.r)+gap:Math.min(svgW-4,bounds.r+9));
        if(!sameArm && active.route && filter==='all')return;
        const sign=side==='l'?-1:1;
        const targetSide=side==='l'?b.l:b.r;
        if(!sameArm && a.y>b.y && (active.id==='P13'||active.id==='P12'||active.id==='P10') && Math.abs(a.x-b.x)>80)return;
        if(active.arm && jobs.get(dest).arm && jobs.get(dest).arm!==active.arm)return;
        d='M'+a[side]+' '+a.y+' H'+margin+' V'+b.y+' H'+(targetSide+sign*4);
      }
      layer.innerHTML='<path d="'+d+'" stroke="#ffaf67" stroke-width="1.8" stroke-dasharray="5 4" marker-end="url(#redo)"/>';
    }

    function branchFor(t) {
      if(!t.route||t.route.id==='R03'||t.prev.length<2)return null;
      return t.prev.find(id=>jobs.get(id).arm===currentChoice[t.route.id]);
    }
    function backFor(t) {
      const via=branchFor(t);
      if(via)return [via,t.route.trunk.at(-1)];
      if(t.id==='T00')return filter==='R05'?['R05-3']:filter==='all'?['P10','R05-3']:['P10'];
      if(t.id==='T01'&&['TA02','TA03'].includes(lookMode))return [lookMode,'T00'];
      if(t.id==='T06')return !lookMode?['T00',...regions]:lookMode==='TA01'||lookMode==='TA04'?[lookMode,'T00']:['T01','T02','T03','T04','T05'];
      if(t.id==='P02'&&focusedRoute&&filter!=='R05')return [...t.prev.filter(id=>routeCode(id)===focusedRoute),'P01'];
      if(t.id==='R03-K')return ['R03-3','R03-T'];
      if(t.id==='R04-B6')return ['R04-B2','R04-B3','R04-B4','R04-B5'];
      return t.back;
    }
    function jumps(body,label,ids,cls='') {
      if(!ids.length)return;
      const row=tag('div','task-jumps '+cls);
      row.append(tag('b','',label));
      for(const id of ids){
        const n=jobs.get(id);
        const b=control('link-step','',()=>navigate(n));
        b.dataset.to=id;
        const name=n.route && (label==='选路线'||label==='更换路线'||label==='单件重做')?n.route.title:n.title;
        b.append(pill('jump-code',n.id),pill('jump-title',name));
        row.append(b);
      }
      body.append(row);
    }
    function samples(t,body) {
      if(!t.samples)return;
      const group=tag('details','test-set');
      group.append(tag('summary','',t.id==='P03'?'H01–H09 · 头颈分步检查':t.id==='P13'?'A01–A07 · 动作测试清单':'A08 · 回读检查'));
      for(const item of t.samples){
        const part=tag('details','test-entry');
        part.dataset.sample=item.id;
        part.append(tag('summary','',item.id+'  '+item.title));
        if(item.selection)part.append(tag('p','',item.selection));
        part.append(tag('p','',item.operation||item.test));
        part.append(tag('p','look',item.check||('观察'+item.lookFor)));
        if(item.operation)part.append(tag('p','test-repair',item.repair));
        else jumps(part,'返修',item.repair.split(' / ').filter(id=>jobs.has(id)&&id!==t.id),'backlinks');
        ui.subBrief(part,item.id);
        group.append(part);
      }
      body.append(group);
    }
    function detail(t,body){
      const id=t.id;
      const note=data.notes[id];
      ui.brief(t,body);
      const allParents=t.prev.length>1&&!t.route&&id!=='P02'&&t.phase!=='tech';
      if(allParents)jumps(body,'共同前置',t.prev,'required');
      if(note)body.append(tag('p','route-note',note));
      const steps=tag('div','to-do');
      steps.append(tag('h4','','按顺序做'));
      for(const [i,text] of t.steps.entries()){
        const label=tag('label','check-line');
        const box=tag('input','action-check');
        box.type='checkbox';
        box.checked=!!(checked(t.id)&(1<<i));
        box.onchange=()=>change(t.id,checked(t.id)^(1<<i));
        label.append(box,tag('span','',text));
        steps.append(label);
      }
      body.append(steps);
      samples(t,body);
      function outcome(cls,title,text){
        const p=tag('p','outcome '+cls);
        p.append(tag('b','',title),document.createTextNode(text));body.append(p);
      }
      outcome('pass','检查',t.pass);
      outcome('repair','返修',t.fail);
      jumps(body,'回到',backFor(t),'backlinks');
      const actions=tag('div','actions');
      const mark=control('job-mark','',()=>change(id,complete(id)?0:7));
      mark.setAttribute('aria-pressed',String(complete(id)));
      mark.innerHTML=icon('check')+(complete(id)?'已练完':'标为已练');
      actions.append(mark);
      // Links that are already reachable by a nearer required stage stay in its prerequisites.
      const links=t.next.filter(next=>!['P03:P08','P07:P13','P11:P13','P04:P07','P10:T00'].includes(id+':'+next));
      const another=regions.includes(id)&&regions[regions.indexOf(id)+1];
      if(links.length===1){
        const next=jobs.get(another||links[0]);
        const label=another?'下一分区 · '+next.id:id==='R04-4'?'继续完整角色 · P02':id==='T05'?'合并定标 · T06':'下一步 · '+next.id;
        const go=control('next',label,()=>navigate(next));
        go.dataset.to=next.id;
        go.insertAdjacentHTML('beforeend',icon('go'));actions.append(go);
      }
      body.append(actions);
      if(links.length>1)jumps(body,id==='P01'?'选路线':id==='T00'?'按目标选一档':id==='T01'?'逐区转换，跳过没有的部件':t.route?t.route.split:id==='P04'?'后续任务':'并行任务',links,'forward');
      if(id==='P11'||id==='C01')jumps(body,'已有绑定，直接试动',['C03'],'transfer');
      if(id==='P11')jumps(body,'已验证控件或无需新控件',['P12'],'transfer');
      if(id==='P12'||id==='P13')jumps(body,'控件切换有跳变时',['C03'],'transfer');
      if(endpoints.includes(id)||id==='P10')jumps(body,'整套资产与贴图已齐，可选',['T00'],'transfer ta-skip');
      if(regions.includes(id)){
        jumps(body,'其他分区可并行，跳过没有的部件',regions.filter(x=>x!==id),'transfer');
        if(another)jumps(body,'实际分区全部完成，可直接合并',['T06'],'forward finish-areas');
      }
      if(id==='T06')jumps(body,'需要进一步调整展示光时',['TA04'],'transfer');
      if(id==='T08'&&filter!=='R05')jumps(body,'继续制作完整角色',['P14'],'transfer');
      if(id==='T08')body.append(tag('p','route-note','只做技术美术转换时，在此交回可编辑副本和同机位对照。'));
      if(id==='P14')jumps(body,'做过 TA 转换时也带上',['T08'],'transfer');
      if(id==='R03-3'||id==='R03-T')jumps(body,'单件重做',['R01-1','R02-1'],'transfer');
      if(id==='R04-4')jumps(body,'另开一轮',['R04-1'],'transfer');
      if(id==='P10'||id==='P13')jumps(body,'汇合前核对另一条线',[id==='P10'?'P13':'P10'],'transfer');
      const via=branchFor(t);
      const refs=via?[via]:id==='P02'&&focusedRoute?t.prev.filter(x=>routeCode(x)===focusedRoute):t.prev;
      if(id==='T00')jumps(body,'来自任一路线',backFor(t),'prev');
      else if(id==='T06')jumps(body,'按选定方案复核',!lookMode?refs:refs.filter(k=>[lookMode,...regions].includes(k)&&(!regions.includes(k)||['TA02','TA03'].includes(lookMode))),'prev');
      else if(!allParents)jumps(body,refs.length>1?'来自分支':'上一步',refs,'prev');
      if(t.proof)outcome('proof','留存',t.proof);
      const tool=window.createShapingLesson(id);
      if(tool)body.insertBefore(tool,steps);
      if(['T00','TA02','TA03','T02','T04','T05','T06'].includes(id))body.insertBefore(window.dapsDiagrams.material(id),steps);
      ui.resources(t,body);
      body.append(tag('h4','','关联图解课'));
      for(const lesson of t.lessons) {
        const ref=nodes.get(lesson);
        const link=control('jump reading-link'+(lesson===t.lesson?' related':''),'',()=>navigate(ref));
        link.append(tag('small','',ref.parent.title),tag('b','',ref.title));
        link.insertAdjacentHTML('beforeend',icon('go'));
        body.append(link);
      }
    }
    function useInLesson(item,body) {
      const choices=uses.get(item.id)||[];
      const returning=choices.find(t=>t.id===last);
      const targets=returning?[returning,...choices.filter(t=>t!==returning)]:choices;
      jumps(body,'应用到制作任务',targets.slice(0,3).map(t=>t.id),'transfer');
    }
    build();
    remember(jobs.has(last)?last:null);
    arrange();
    renderFilter();
    updateProgress();
    setStage('prep');
    new ResizeObserver(resize).observe(trail);
    new ResizeObserver(()=>{if(!flow.hidden)draw();}).observe(board);
    return {sync,detail,remember,resize,reveal,keepPlace,useInLesson,selectRoute};
  };
})();
