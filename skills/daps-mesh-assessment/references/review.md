# 重铺前后的网格体评估

[English](review.en.md) · [工单字段](intake.md) · [身体主环与返工](../../daps-topology-optimization/references/body-flow.md)

## 先查原件，再看改动

1. 先把每条反馈记录为「区域与层／视角或姿势／可见问题／应保留的功能／相邻过渡带／复查方法」。一张图能看出拥挤、突跳和长尖面，不能证明背面、焊缝或权重。回到原件核实。外层下腹、会阴与独立功能层分开。胸部中心、根部、胸骨、肩腋分开。臀沟、臀峰、臀下和腿根分开。
2. 选同一姿势的可编辑控制网作布线基准，原高模作贴合、剪影与细节基准。只有雕刻时，先记录高模形体、动作需求及候选自身布线，缺可比控制网时跳过差值。三角扫描件可用常规评估，无需强套四边面角度指标。
3. 在[分区文件](../../daps-topology-optimization/references/flow-check.md)登记原问题、相邻带、原来均匀的对照区和分层。先写有理由的改善项 `improve` 和防退步项 `guard`。关节增加支撑时不要求该处面数下降。候选的 `joins` 填实际连续皮面的有序点号，原件评估只读区域框。保留片已共点时核对共享边，未共点时在制作阶段焊接两侧并统一布线。设计开口、分件与独立层单记依据。
4. 两份工单分别绑定自己的摘要、组名与点号。保持用途、目标、预算和动作清单一致。场景选择 `scope` 与重铺范围 `topology_scope` 分开。`motion_areas` 逐部位记录动作覆盖。例如 `{"屈膝":{"Body":["左膝","右膝"]}}`。同名动作只有一侧合格、整件静置合格，都无法补上另一侧记录。人工观察留在 `checks`，脚本不会从角度自动填写。

## 从网格体评估专项目录运行

下面示例使用同名对象、同一保存姿态和名为 Inner 的功能层。换成实际名称。无内层去掉对应选项，比较基形时去掉 `--saved-shape`。一次一个可比控制网，输出均用新路径。首次评估只需第一条 Blender 命令。没有工单可先用 `--purpose` 与 `--target`。常规扫描不依赖拓扑模块，分区模式使用同套的拓扑优化专项。姿势见[关节表](../../daps-topology-optimization/references/joint-check.md)。

```powershell
$bg = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1')
$top = '../daps-topology-optimization/scripts'
$match = @('--object','Body','--saved-shape','--inner-material','Inner')
& $env:BLENDER_BIN @bg -P scripts/assess.py -- Original.blend before @match --flow-spec areas.json --brief original.json
& $env:BLENDER_BIN @bg -P scripts/assess.py -- Candidate.blend after @match --flow-spec areas.json --brief candidate.json
& $env:BLENDER_BIN @bg -P "$top/flow_check.py" -- Original.blend Candidate.blend @match --spec areas.json --report flow.json
& $env:BLENDER_BIN @bg -P "$top/joint_check.py" -- Original.blend Candidate.blend poses.json --object Body --report joints.json
python -I -B -X utf8 scripts/review.py before after --scope full --flow flow.json --joint joints.json --report review.json
```

局部用 `--scope local`。无实际动作证据时省略关节命令和 `--joint`，记录原因。分区阈值改动须三次使用相同的 `--angle-deviation` 和 `--area-ratio`。重铺后若对象改名，分别指定各自对象，布线对照用 `--base-object`，动作对照用 `--candidate-object`。

## 判断与交回

- 先看两份评估的「控制网分区」，再看合并文件。工具核验两份回执、摘要、对象、帧、姿态模式、分区与逐项统计。输入不匹配先重测。核对 `dependencies`。少了图层、非空组、驱动路径、键或关键依赖须查改名与映射。数量和名称相同也要查内容和实际动作。
- 看 `regions`、`joins` 与原线框。优先核实仍在原位的偏斜面、密度跳变、邻区退步、未配平接口及转线。移动角点会让原位匹配消失，不能据此判定修复。没有留片可注明原因。未申报的接口无法检查。
- `motion.by_region` 分列姿势峰值差最坏与最好、相对各自静置的最大增量差。只统计至少一版有位移的记录。随整肢刚性移动也有位移，必须核对关节确实转动。峰值边与增量边可不同。逐帧回看首次毛糙的位置、极限、组合和回零，再排查支撑线、权重、修正键和法向。单键翻面提示减少不代表绑定动作改善。
- `blocked` 指有明确对照目标未满足、接口异常、基础问题新增或依赖缺失等需要核实。其他结果为 `needs_review`。两者都不签收。技术报告不覆盖所有接口、连续动画、体积、穿插、着色、UV 内容和高模细节。交回逐区结论、证据和未测项。

## 从批注校准

**先沿线追踪，再判断极点。** 大腿前后、小腿、臀侧、肩胛至上臂、胸下肋侧、腰骶中线和颈根是常见漏检处。在同层、曲率和受力相近的表面上，顺着纵横边带穿过批注区，找突然中断的环线、孤立菱形、连续折返和先挤紧再放宽的面带。记录转线服务的轮廓、开口或关节结构。三价、五价点本身不能定错。追到何处恢复平顺，比较邻排间距、转向和试弯高光，必要时把检查范围扩到两圈以外。

只有截图时保留原图与视角，标为待回到模型定位。不能从像素推定点号、价数或焊接状态。对照区优先取同侧、相似曲率与负载的未标注区域，再由人确认是否应保留。镜像两侧单独检查，不能把另一侧直接当成正确样本。

保留文件指纹、底模面号、细分父面、命中坐标、姿势、机位和文字。先校验版本与面号，再从底模面沿共边向外查一圈和两圈，分开统计核心、过渡带和对照带。跨版本按同层表面位置复核，禁止照搬面号。对「问题」和「保留」都取样，分开记录漏报与误报。在另一姿势或另一区域重测后再调整通用阈值。没有人工样本时只交回待校准项。

全身留片按有向面环追踪重铺交界，并另查保留拓扑中实际移动过的范围。逐边核对双面反向共边、点扇连通、密度与转向。跨功能层的接口按原件对应点另列，记录最差局部，即使整体分布改善。峰值改善但关节 P95 退步时标为待复核，追加单指、组合动作及帧间凹折与穿插检查。
