# DAPS 总线与 Blender 的四个辅助项目

## 先分清谁负责什么

驾驶员决定优先顺序、制作深度和取舍，可随时在 Blender 接手。总技能按已定范围核对版本与复核条件，按需调用专项。以下四个均为独立的可选外部项目，可以提高操作或研究效率，均不随 DAPS 打包。开源工具和研究材料各自遵循上游许可，OmniFaceRig 材料限非商业研究。单纯读图、诊断或在已保存的副本上展开，不需要把四项全部启动。

| 辅助项目 | 交给它的工作 | DAPS 收回什么、如何判断 |
| --- | --- | --- |
| BlendRelay MCP | 原生视图、手绘批注、当前选择和场景信息 | 核对工程与实例、调用完成状态、机位、时间和世界坐标。重启后同路径可有两个实例，排队中的结果不能进入下一步 |
| Blender Research MCP | 独立采集机位、射线、真实组件和网格指纹。受控执行选区、UV 试展开、追加预览库与事务回退 | 按最新会话和能力版本绑定。核对目标、遮挡、影响面数、前后网格与 UV、当前视角和意图版本。现场写入由一个执行方负责 |
| Mesh Workbench | 在隔离副本上读取首层面号、世界位置、法线与深度，辅助截面和局部形变试验 | 保留对象、相机、像素和表面缓存版本。形变后重新采样。首命中看不到后层，形态层回零只验证那层形变 |
| OmniFaceRig | 在独立研究中观察面部结构、口内分层、UV 和形态目标 | 只回传需要另行验证的问题，例如张嘴时内唇与后壁是否分开。普通 UV 任务默认关闭。这里没有自动给新角色绑定的实现，研究样本及其贴图、形态键不进入生产文件 |

[总线脚本](../scripts/bus.py)调用同一套操作表、版本校验、边链与事务辅助函数。输出是本地计划和校验结果。实际 MCP 请求由当前宿主发出，先确认已提供相应能力。它不启动服务，不安装插件，不借助网页、桌面截图或模拟键鼠代替原生取景。

## 操作顺序

1. **意图与版本**　读当前项目的来源、许可范围、目标版本与禁改区。BlendRelay 返回的实例、工程路径、完成回执须一致。Research 以新的 `connection.ping`、`project.status`、`context.get` 和场景读数为准。记录用户意图版本、场景代次、对象和网格身份、拓扑、修改器、形态、变换、UV 层与真实取样图。
2. **批注与邻层**　批注取世界点，经当前 Research 捕获矩阵投到左上原点的归一化像素。重新射线命中并核对物体、面、可见性和世界误差。以模型单位、采样间距和笔宽决定容差。换机位重投，换几何重新选择。视口中的穿透选择与可见选择分开。需要深度信息时，用同版 Mesh Workbench 样点作交叉验证。
3. **从面到缝**　`match_stroke` 和 `check_scope` 先检查候选面、锁区和越界。邻面转 ANY 边只给出候选集合。用 `seams.inspect` 逐条检查同一静态令牌下的普通共边、两侧面与遮挡。开链指定起端，闭链指定第一步方向。遇到错层、缺边、分叉、多个连通分量或越界时先复选。不能悄悄丢点或扩大范围。
4. **试做与回退**　同一进程共用 `WriterGate`。用 `Preview.prepare` 固定复核过的面组、捕获与选择摘要。在无活动事务时取得写入权，用 `plan_begin`、`plan_uv` 构造请求。发给 Research 完成事务开始与批处理，重读后用 `verify_batch` 核对结果。试验按意图回退并用 `verify_rollback` 核对网格、UV、上下文。已自动撤销时不要二次回退。用户要求保留的已验证修改才提交到内存。另存和覆盖遵循本次授权。
5. **中断与接管**　Research 活动事务期间不要并行建 BlendRelay 检查点或保存。超时先查状态，同一请求重试沿用原幂等键。保存、人工接管、实例变化、回退异常时停止现场写入，重读对象和事务。核实没有活动事务再释放或重建计划。单进程写入锁不能阻止人工操作或其他进程。
6. **静态交接**　按[UV 子技能](../../daps-uv-texture/SKILL.md)给每款模型单独建计划。先核对版本再使用面号。现场试展开与离线绘制模板要分别核验。修改过上游几何后作废旧映射和依赖它的烘焙。
7. **现场展示**　用户要求现有窗口预览时，先检查干净副本和打包库的网格、逐面采样和贴图。核对目标实例、命名冲突和可见状态。可用时，在单独的 Research 事务中通过 `library.inspect` 和 `library.append` 追加事先复核的独立集合，避免改原对象。用 `object.lookdev.inspect`、`mesh.uv.inspect` 和 `viewport.capture` 核对。追加库与 UV 试展开的回退条件不同，不能混用 `plan_rollback`。只在确认仍拥有该事务时按其实际状态收尾。不要强切用户模式或重设视角。视口副本关闭相机渲染，F12 在独立工程检查。

## 本地调用

需要把意图落实到一段真实共边时，按[精确选区与人工接管](selection.md)使用 `plan pick`、独立副本侧栏或只读的 `pick_cli.py`。交回的 `daps.pick.review.1` 只描述这个副本。不能直接拿历史试片的索引或别的实例的选区去切缝。

从总技能目录运行。脚本只用 Python 3.11+ 标准库。以下命令中的可用项由宿主实测后传入，不从配置名推定已连接。

```powershell
python -B scripts/bus.py list
python -B scripts/bus.py plan mesh-check
python -B scripts/bus.py plan mesh-fix --surface --available workbench
python -B scripts/bus.py plan repair --live --annotation --surface --available relay research workbench
python -B scripts/bus.py plan trial --live --busy --available research
python -B scripts/bus.py plan face-study --available omni
python -B scripts/bus.py observe observation.json
python -B scripts/bus.py handback check01/report.json --source deliver01/model.blend
```

- `scope` 可按部位给出只读建议，例如 `python -B scripts/bus.py scope --item 柜门 --motion rigid --impact blocking`。它不连接 Blender，不分派任务，不代替驾驶员选择。已有明确工序可直接看 `plan`。
- `plan assess` 转给[网格体评估](../../daps-mesh-assessment/SKILL.md)，可独立判断结构、用途或修复成本。只读评估时不改网、不转制作。只检查拓扑用 `plan topology-check`。规划命令不发起现场请求。
- 全身重拓扑前后用 `plan assess --stage P08`。在原件和重开候选上分别运行 [assess.py](../../daps-mesh-assessment/scripts/assess.py)，沿用同一对象范围与 `--flow-spec regions.json`，保持内层和形态设置一致。把两份评估与对应的 flow、joint 报告交给 [review.py](../../daps-mesh-assessment/scripts/review.py)，用 `--scope full` 复查原问题、邻区、接口、关节动作及保护依赖。局部用 `--scope local`，不扩大编辑范围。缺少动作或 UV、形态键、权重、绑定证据的项目单列未测。
- 角色重拓扑用 `plan topology-plan`，默认[在高模表面重铺全身底模](../../daps-topology-optimization/references/rebuild.md)。按[全身布线](../../daps-topology-optimization/references/body-flow.md)先看臀部、会阴、胸腋与周边。连续皮面的保留片和重铺片要焊接共点共边，跨接口衔接流向、间距和密度。保留设计开口、分件和独立内层。按动作需要给关节增线。明确局部时用 `--topology-scope local` 只动指定范围，锁定边界和邻层，`topology-trial` 只验局部试片。
- `plan topology-check` 只读检查。按[分区与接口](../../daps-topology-optimization/references/flow-check.md)用 [flow_check.py](../../daps-topology-optimization/scripts/flow_check.py) 核对静态连接。按[关节弯曲](../../daps-topology-optimization/references/joint-check.md)用 [joint_check.py](../../daps-topology-optimization/scripts/joint_check.py) 同姿态复查棱角。重开原件与候选，分别查控制网、细分轮廓、细节和动作，禁止只凭减面或折面总数验收。换网后重建 UV、形态键和权重对应，用 `key-compare` 对照显式锚点，说明未测范围。
- `plan pose-compare` 交给 `daps-topology-optimization` 的 `references/pose.md`。输入两份只换局部对角线的试绑工程，先核对版本、点面映射、UV、权重与骨架，再逐帧比较。`handback` 同时传入 `--source 对照.blend --candidate 试改.blend`。以 `return_drift` 提示回零偏差，`needs_visual_review` 仍需看近景、相邻折线、穿插与同版导出。静态工具的保护条件保持不变。
- `plan rig` 与 `plan rig-check` 调度 `daps-rigging`。准备骨架空间中的关节位置和局部轴参考、父链、顶点归属、动作范围与需要固定的点。先检查原件与候选的静止网格，再逐关节、逐帧试动。`handback` 核对原件和候选的摘要，重算受影响区域与回零结果。`needs_correction` 指向需要修正的证据，`needs_visual_review` 仍须检查外观、衣层和目标端。旧三件套不包含该专项。
- `plan rig-presets` 调度 `daps-rigging` 的 `references/presets.md`。选择动画、UE 或 VRC。四条链均带可拖动手脚目标与肘膝方向。可编辑工程与游戏端的骨架、标记和动作文件分开检查。
- `plan animate`、`plan retarget` 和 `plan motion-check` 调度 `daps-animation`。`plan physics` 和 `plan physics-check` 调度 `daps-physics-tuning`。动作复核返回 `daps.motion.1`，物理调参返回 `daps.physics.1`。向 `handback` 传报告与 `--source 原件.blend --candidate 副本.blend`。调参回执只核对参数，碰撞和回稳需要实际播放。
- `plan dynamic-uv` 和 `plan material-readback` 调度 [动态材质与回读](../../daps-uv-texture/references/dynamic.md)。`daps.uv.dynamic.1` 交回 P10，需传原件、独立候选与同版附件。`playback` 为空时只测了动态变形和接缝。目标端记录、技术核对和视觉采用分别确认。
- `plan` 在装有 Live2D 专项时可转交 live2d、live2d-layers、live2d-rig、live2d-motion、live2d-check，不调用 Blender。其他任务可选 reference、model、mesh、mesh-check、mesh-fix、diagnose、trial、unwrap、paint、repair、verify、preview 或 face-study。`mesh` 交给局部建模，`mesh-check` 和 `mesh-fix` 调用[网格纠错与高亮](../../daps-mesh-repair/SKILL.md)，`diagnose` 和 `repair` 分别用于诊断和修补纹理。没有 Research 时可以离线工作。无有效批注证据时返回 `reselect`。计划不赋予写入权限。
- `observe` 读取 `{"kind":"…","input":{…}}`。relay 输入 sessions、path、instance、reply。stroke 输入带 object、world 的 samples 与同版 capture、hits、mesh、tolerance、reviewed_faces 和可选 locked。surface 输入 camera、sample、revision、name。edge_order 输入含 index、vertices 的 edges 列表以及 start 和可选 toward。只检查边序时不会判定三维归属。真实输入缺失就重读，禁止用占位值代替。
- `handback` 用子技能 scan、fix、build 或 verify 的报告及**运行该命令时的输入工程**核对来源和产物。网格检查交回 P08，核对被保护的数据、定位集合、覆盖范围和纠错副本，复核后按变更范围再走 P09。UV 和纹理交回 P09，核对面覆盖和贴图。build 对应原始工作副本，verify 对应受检文件。图集或工程另有修改后需重跑相关检查。技术结果只到 `needs_visual_review`。

## 搭配效果和复测依据

在一次 Blender 5.3.1 双模型测试中，BlendRelay 的两笔模拟批注转世界坐标，再由 Research 重投影，6 个点均命中。每笔的第三点却落在各自试片外。两组邻边分别有 37、34 条，均分成两段且有分叉。DAPS 判定两笔都要重选。预先核对的另两组 23、31 面能分别试展开并回退。故意让第三步失败时，前两步也被回退。只看 UV 恢复会漏掉网格属性漂移。

Mesh Workbench 在四个位置与独立射线的首层命中一致。两次副本形变回零后顶点一致，旧缓存被拒绝。OmniFaceRig 的 49 组配对样本和一个表情回零只作隔离研究。正式 UV 制作走独立网格和图集，Research 与 BlendRelay 用于预览和读回。本次证据覆盖分段协作，未证明四个工具在同一事务中自动工作，也未验证持续编辑、自动绑定或目标端表现。

该环境的 Research 0.17.5 使用过本地 UV 选区和属性回退兼容修补。换版本后按实际能力重新测试选区同步、原有缝和钉点、失败回退、检查点冲突、旧实例与人工接管。不要把补丁、版本号或这些样本数字当成通用前提。
