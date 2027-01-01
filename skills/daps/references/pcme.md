# DAPS 与 PCME 原生接口

从 [总技能](../SKILL.md) 目录运行 [bus.py](../scripts/bus.py)。PCME 是可选的本机宿主。使用安装 PCME 依赖的 Python，指定 `DAPS_PCME_ROOT` 为可信的 SDK 目录。已配置的工作区可以直接使用。工程名、回执和用户输入都不能用来指定要加载的代码。

## Windows x64 快速接入

1. [DAPS 1.4.0](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/DAPS-1.4.0.zip) 配套 [PCME 1.6.1 · Windows x64](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/PCME-1.6.1-Windows-x64.zip)。[发行页](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0)提供两包的校验值。解压 PCME 时保留同级的 `交付` 和 `PCME`。打开 `交付/PCME.exe` 即可使用工作台。桌面程序自带运行环境。
2. DAPS 的原生适配器使用 Python 3.12 x64。在解压目录打开 PowerShell，用下面的命令创建独立环境。将同一个 Python 解释器和 `DAPS_PCME_ROOT` 传给运行 DAPS 的 Agent 进程。该变量指向 SDK 目录，内含 `pcme_sdk.py`、`pcme_geometry.py` 和 `lib/daps_receipt.py`。

```powershell
$env:DAPS_PCME_ROOT = (Resolve-Path '.\PCME').Path
py -3.12 -m venv .venv
$python = (Resolve-Path '.\.venv\Scripts\python.exe').Path
& $python -m pip install -r "$env:DAPS_PCME_ROOT\requirements.txt"
```

3. 在同一个窗口切换到 DAPS 总技能目录。源码版位于 `skills/daps`，Skill 压缩包中位于 `daps`。第一条查询离线工序，第二条读取正在运行的工程。后文命令中的 `python` 可替换为 `& $python`。

```powershell
& $python -I -B -X utf8 scripts/bus.py pcme workflows --task model --stage P14
& $python -I -B -X utf8 scripts/bus.py pcme status
```

4. 升级后，用 `pcme status` 核对 `sdk_version` 和正在运行的 `version` 均为 `1.6.1`，再检查 `stage_compatible` 与当前权限。旧工作台仍在运行时，先由使用者保存并退出，再启动新版。仅替换 SDK 不会更新在线引擎。
5. 使用 MCP 时，参考包内 `PCME/clients` 的配置模板，将命令替换成 `交付/engine/pcme-core.exe` 的绝对路径，并保留客户端参数。使用 SDK 直接做通用编辑时，按 `c.tools(v, task="foundation")` 查询工具，其中 `v` 是当前工程修订号。示例见 `PCME/通用建模与工程管理.md`。角色生成参数库未随包提供。

**DeepSeek Harness（DSH）**　从 DAPS 总技能目录运行 `python -I -B -X utf8 scripts/bus.py pcme --actor dsh status`。每次调用 PCME 都要带上 `--actor dsh`，省略时默认使用 `codex`。试改和提交必须使用同一客户端标识。直接使用 SDK 时写 `Client(actor="dsh")`，无窗口沙盒用 `Sandbox(blank=True, actor="dsh")`。MCP 使用 `PCME/clients/dsh.example.yml` 中的 `--client dsh`。

## 直接启动与工具查询

只在用户要求打开工作台时运行 `pcme launch`。默认按 SDK 相邻的 `交付/PCME.exe` 定位，独立安装可以指定环境变量 `DAPS_PCME_EXE` 为配套程序的本机绝对路径。程序旁应含 `engine/pcme-core.exe`。命令先读在线工程。已打开同一工程时复用，其他工程、人工接管或超时均保留现场。读取 `ready`、`action`、`project` 与 `context` 后再继续。启动本身不授权写入。

下列命令从总技能目录执行。把 `项目名.pcme` 换成本机工程库中的文件名或本机绝对路径。库外文件按工作台规则导入副本。省略 `--open` 沿用工作台启动设置。用 `--blank` 请求空工程时，先创建或载入模型再查询。命令不使用桌面自动化。

```powershell
$bus = 'scripts/bus.py'
$session = & $python -I -B -X utf8 $bus pcme launch --open '项目名.pcme' --timeout 45 | ConvertFrom-Json
if (!$session.ready -or !$session.available) { throw '请核对当前工程和工作台状态' }
$v = $session.revision
& $python -I -B -X utf8 $bus pcme tools --revision "$v" --task foundation
& $python -I -B -X utf8 $bus pcme tools --revision "$v" --preset base_precision --operation move
& $python -I -B -X utf8 $bus pcme display --revision "$v"
& $python -I -B -X utf8 $bus pcme model-state --revision "$v"
& $python -I -B -X utf8 $bus pcme scan --revision "$v" --mode auto --layers all --limit 12
& $python -I -B -X utf8 $bus pcme foundation --revision "$v" --tool object --params '{"action":"tree"}'
```

扫描结果用 `--scan-id` 和 `--start` 续页。按需区分 `--surface base`、`control` 与 `evaluated`。原生目录包含工作台全部基础工具。总线的 `foundation` 开放物件树、网格检查、形态列表、格式查询、工程状态、视口状态与标尺等只读动作。选区操作传 `--tool select --task pick --stage P08` 或 P09，核对换角结果后重读修订。模型编辑仅对允许的工序开放 `precision`、`object`、`mesh`、`shape` 四组工具。其余文件和偏好操作保留在原宿主。

在已经核准并检查选区的工作副本上，下例只生成候选。

```powershell
& $python -I -B -X utf8 $bus pcme foundation --revision "$v" --task mesh --stage P02 --tool precision --params '{"action":"move","offset":[0,0,0.1]}' --max-move-mm 0.11
```

## 实时光影

PCME 1.6.1 的 GPU 材质和实体视口读取已应用的摄影棚设置。按 `L` 查看摄影棚，按 `Ctrl+Q` 切换四视图。打开「视口显示与隔离」中的阴影，再检查摄影棚输出、各灯的投影开关和物件的渲染开关。环绕、平移和缩放时投影随视角更新。悬停底栏的 GPU 指示可查看显卡、灯数、投影灯数和阴影图状态。

用上文的 `$bus` 和当前修订号 `$v` 只读核对工程。`lights` 列出灯具设置，`illumination` 给出指定帧的实际采样。将 12 替换为工程时间范围内的帧号。未提交的候选不会改变工作台的正式灯光。

```powershell
& $python -I -B -X utf8 $bus pcme studio --revision "$v" --query summary
& $python -I -B -X utf8 $bus pcme studio --revision "$v" --query lights
& $python -I -B -X utf8 $bus pcme studio --revision "$v" --query illumination --frame 12
```

- 最多启用 16 盏平行光、点光、聚光或圆盘面光。视口使用漫反射和过滤阴影图。反射、透射、完整节点材质及面光源软阴影请用 `F9` 复核。
- Windows x64 默认优先选用高性能显卡，AMD 与 NVIDIA 共用 Direct3D 11 路径，要求功能级别 11_0。已实测 AMD Radeon RX 7900 XTX，NVIDIA 待实机验证。要指定显卡，在工作台关闭后从 `交付` 目录运行 `.\PCME.exe --gpu=amd` 或 `.\PCME.exe --gpu=nvidia`。显卡参数属于工作台。总线启动时可预先设置进程环境变量 `PCME_GPU`。
- 指定显卡不可用、多层半透明、扫描点模式或变换预览等情况会回退到 CPU。CPU 在场景静止后计算简化投影。用底栏查看实际绘制方式和回退原因。

## 参考图、全链物理与专项复核

这组查询仅在已有对应三维工程时使用。设定集制作、原解算器、实际控件、目标端回放及 Live2D 各自独立。

- `reference` 先用 `pcme reference --revision R` 查询参考平面。需要配准时添加 `--pairs '[{"id":12,"pixel":[145,32]},{"id":78,"pixel":[144,680]}]'`，替换为本版稳定顶点和参考平面上实际轮廓点。坐标原点是工程参考图左上角像素中心。用 2 至 32 个不同点求同轴等比缩放与平移。报告列出当前误差、点集跨度、建议比例、偏移及拟合后逐点残差。只代表给定点对。比例未知时保留像素误差，不推算真实尺寸。未加载图片、投影重合或轴向不符时补资料。建议不会应用到工程。
- `physics`、`physics-check` 和 `motion-check` 使用 `pcme physics --revision R --clip 0 --frame 12` 核对从该片段起点到目标帧的完整解算。省略片段和帧号时核对当前姿态。按 `next` 用 `--start` 继续读链，`--limit` 只限制返回量。列出每链解算、碰撞测试、实际接触和未测试的根骨。缺失或不完整时保留阻断，零次碰撞测试不能证明没有穿插。保持全套原动骨与依赖，原宿主另验逐链回写、动作接触与回稳。
- `controls-check` 读取原姿势和变形骨组，复位与极向另验。`diagnose`、`verify` 要补查实际图集分辨率下的 `pcme uv --revision R --query quality`。重叠、留边、动态拉伸和目标端显示分别记录。

## 按专项和阶段查工序

直接点名专项时，从该专项目录运行 `python -I -B -X utf8 ../daps/scripts/bus.py` 接下列子命令。查询不启动引擎。

```powershell
python -I -B -X utf8 scripts/bus.py pcme workflows
python -I -B -X utf8 scripts/bus.py pcme workflows --skill 角色建模
python -I -B -X utf8 scripts/bus.py pcme workflows --task model --stage P14
python -I -B -X utf8 scripts/bus.py plan model --stage P12
python -I -B -X utf8 scripts/bus.py pcme geometry --source "输入.pcme" --candidate "候选.pcme" --inspect key-compare
```

`pcme workflows` 按默认阶段统计 53 道工序。22 道只读，1 道只改选区，10 道可试改，20 道保留在原专项。用 `--stage`、`--skill` 和 `--task` 缩小范围，`--all` 用于离线核验。`write_stages` 列出可试改的阶段。

按所有阶段统计，总技能和 13 个专项接入 33 道工序，其中 21 道始终只读，1 道只改选区，11 道可在指定阶段试改。两种统计的差别来自 `paint`，默认 P09 只诊断，P10 才可试绘。实际权限以在线工程为准。遇到 `specialist_only` 从原专项继续。

| 工序 | PCME 返回的证据 | 仍要复核 |
| --- | --- | --- |
| `reference` | 已加载参考平面、轮廓点和配准误差 | 比例、遮挡和未取样的轮廓 |
| `physics`、`physics-check`、`motion-check` | 全链解算、碰撞测试与接触 | 原宿主逐链回写、回稳和实际穿插 |
| `controls-check` | 工作姿势和变形骨组 | 控件复位、极向和正反解切换 |
| `verify` | 图集分辨率下的 UV 质量 | 重叠、边距、动态拉伸和目标端显示 |
| `pick` | 命中、锁定和选区摘要 | 换角确认深度与意图，不能直接切缝 |
| `mesh` → `shape-review` | 同一局部 Z 高度下的 X 向外宽和覆盖宽 | 同尺轮廓、间隙和装配 |
| `model` → `character-review` | 目标与保护点的前后位移 | 同机位造型、表情与变形 |
| `hair-study`，`hair-model` → `hair-review` | 连通和 UV 岛、单束截面宽厚和分叉 | 对应纵边、扭转、遮挡与随动 |
| `mesh-fix` → `mesh-check` | 原面连接、异常和边界的前后计数 | 独立线段、自交、设计开口和材质 |
| `topology-plan`，`topology-trial` → `topology-check` | 全模拓扑和依赖、局部试片后的连接 | 接口焊接、布线和关节试弯 |
| `assess` | 静置网格、分区和形态键覆盖 | 修改器、姿态与动态证据 |
| `base-register`，`base-check` | 点序指纹、保护点、UV、骨架、权重和键 | 单一拟合目标、颈口与动作 |
| `key-compare` | 同名键相对各自父键的位移差、值、权重和绑定 | 驱动、掩码生效、组合、回零和换网映射 |
| `diagnose`，`material-readback` | 面角 UV 有向面积、跨格、已存材质通道 | 镜像、UDIM、叠岛、动态拉伸和目标端实渲 |
| `unwrap` P09，`paint` P10 | 图层、缝边、固定、变换、展开、排岛、转印、笔触、烘焙和恢复 | 按实际分辨率检查留边和拉伸，复看共用材质面、漏烘和通道 |
| `ta` P10，`ta-check` 只读 | 材质图、机位、采样、发射器、原始通道与同机位首帧重算 | 原图参照、连续帧稳定性和目标引擎差异 |
| `rig` P11 | 骨架层级、辅助组、权重和锁列 | 核对关节限位、归一、锁区和衣物接缝 |
| `controls` P11 | 真实末端、链长与切换误差 | 正反解过渡、极向和局部轴 |
| `animate` P13 | 关键帧、切线、片段回查、全套动骨统计 | 逐链核对原配置、既有动作、接触与回零，独立看动作效果 |
| `rig-check` | 静置连接、变形骨组、加权点数 | 骨轴、归一化、控件、实际动作和回零 |

箭头表示 `handback` 使用已核实的历史选区自动执行的复查。只读任务可单独调用。`model` 在 P02–P08 允许局部候选，其余阶段只读。P12 查形态键，P14 先查材质，再按问题另查绑定和键。`topology-trial` 在 P14 也只读。试算、提交传入和计划一致的 `--stage`。新编辑缺少阶段、跨阶段提交、在线阶段表不符均停写。重放回执和项目工单保留 `stage` 与 `stage_verified`。旧回执可只读重放，阶段标为未经核实。未知比例时继续检查非度量数据，毫米位移另行复测。

## 先读再操作

```powershell
python -I -B -X utf8 scripts/bus.py list
python -I -B -X utf8 scripts/bus.py plan mesh --available pcme relay research workbench --surface
python -I -B -X utf8 scripts/bus.py pcme status
python -I -B -X utf8 scripts/bus.py pcme geometry --source "工作副本.pcme" --inspect assess
```

- `list` 和 `plan` 只读安装信息。省略 `--available` 时检测本机配置，明确给出工具清单时以清单为限。同一清单有 PCME 和 Blender 扩展时，支持的几何阶段优先用 PCME。只有 `pcme status` 读取实际引擎、写入权与版本。缺组件、暂停或过期均停写。
- `native.access` 为 `read_only` 时只读取几何。`pick` 为 `selection_only`，只允许选区。`candidate_only` 支持已授权工作副本的试算和提交。专项方法、复测要求、人工验收和原有保护范围继续生效。
- 单版检查通过 `pcme geometry --inspect <工序>` 自动读取相应附加页。`assess`、`base-register`、`topology-plan` 要求全模。裁切边计入边界。截面只取三点全部入选的三角面，以静置局部 Z 轴的 75%、50%、25% 高度取样。缺面、多段或分叉时复选和换角。
- `character-review`、`key-compare` 和 `base-check` 用同一工程的两份已保存整模。以 `--source` 的选区和锁区为准，可给 `--name` 指定源件区域。默认差异容差 0.01 毫米。目标未变、局部范围缺失、保护点位移和无匹配键都需复核。点号不全时转专项明确映射。
- `mesh`、`model`、`hair-model`、`mesh-fix`、`topology-trial` 可以提交原生几何编辑。UV、绑定和动画使用下面各自的接口。按实际工序选择，禁止挪用其他工序绕过保护区。程序指令采用 PCME 已注册的参数化编辑语言。

### 材质、镜头与特效

PCME 1.6.1 与技术美术 0.3.0 使用 `pcme.studio/1`。`ta` 只在 P10 制作，P06、P09 与 `ta-check` 均为只读。先用 `pcme status` 查宿主和控制权。选区须覆盖目标材质槽的全部使用面，发射器按选中完整面取样。以当前修订号代替 R，C 为试算返回的候选编号。

```text
plan ta --stage P10
pcme studio --revision R --query materials
pcme edit --task ta --stage P10 --revision R --stage-steps '[{"tool":"studio_light","version":1,"params":{"light":"Rim","power":1.4,"direction":[0.6,-0.6,-0.4]}}]'
pcme studio --revision R --candidate C --query render --preview
pcme studio --revision R --candidate C --query particles --frame 12
```

确认画面后按下文 `apply` 与 `handback` 交回。复查原始表面、镜头参数、完整动骨和首帧预览摘要。最终同机位 PNG 与后续帧另用 SDK `render` 和 `particles` 读取，检查图像与轨迹。相机、曝光或时间码改变时重新对照。

In PCME 1.6.1, run `ta` at P10. Inspect the candidate with `pcme studio` and compare a matched camera and exposure before applying. Handback checks the preserved source and a replayed first frame. Verify the sequence, final images and target host separately. P06, P09 and `ta-check` remain read-only.

### 绑定与动画

运行 `pcme status` 核对当前宿主有 `pcme.rig/1` 和目标工序权限。按 `plan rig --stage P11`、`plan controls --stage P11` 或 `plan animate --stage P13` 查专项。骨架、控件和动画修改需要整模可写，不能越过选区或保护点。蒙皮和笔刷只写允许范围。P12 维持单独复核。

```powershell
python -I -B -X utf8 scripts/bus.py pcme rig --revision $v --query bones --limit 8
python -I -B -X utf8 scripts/bus.py pcme rig --revision $v --query playback
$steps = '[{"tool":"pose_fk","version":1,"params":{"bone":"LowerLeg_L","angles":[-20,0,0]}}]'
python -I -B -X utf8 scripts/bus.py pcme edit --revision $v --task controls --stage P11 --rig-steps $steps
python -I -B -X utf8 scripts/bus.py pcme rig --revision $v --query pose --bone LowerLeg_L --candidate $candidate
```

将示例骨名换成当前工程中的实际骨名。`$v` 取最新修订号，`$candidate` 取上一步的候选编号。`playback` 只读当前窗口。查候选动作时给 `sample` 或 `physics` 指定 `--clip` 和 `--frame`。`rig` 可编辑骨架、限位、蒙皮、锁列和权重。`controls` 可做 FK、IK 和保姿切换。`animate` 编辑片段与曲线。混合计划要按工序拆开重放。

保存后由 `handback` 从历史重放并复验，核对 `change.rig` 和 `recheck.rig`。原有动骨必须全开，保留全部链和碰撞配置，不允许临时停层。原宿主的物理依赖不完整时保留原件并记录阻断。新片段只写骨骼曲线。只读观察和技术回执都不构成视觉签收。

### 原生 UV 与纹理

先在 `pcme status` 核对宿主版本和已授权选区。P09 的 `paint` 只诊断。P09 的 `unwrap` 和 P10 的 `paint` 走候选和副本复测，可用 `--preset` 配 `--tool-version 1 --params`，也可用 `--uv-steps` 一次提交 1 至 32 步。以下是 PowerShell 试算，版本号和请求号取自本次会话。

```powershell
python -I -B -X utf8 scripts/bus.py pcme uv --revision "$v" --query quality --scope all --resolution 2048 --gap 4
python -I -B -X utf8 scripts/bus.py pcme edit --task unwrap --stage P09 --revision "$v" --uv-steps '[{"tool":"uv_layer","version":1,"params":{"action":"copy","name":"Layout"}},{"tool":"uv_unwrap","version":1,"params":{"resolution":2048,"gap":4}}]'
python -I -B -X utf8 scripts/bus.py pcme uv --revision "$v" --candidate "$candidate" --query quality --scope all --resolution 2048 --gap 4
```

确认候选后按下文提交、交回，用新修订调用 P10。转印优先 `texture_bake` 的 `source=self`，跨物体用 `obj:名称`。先检查层和通道，再核对漏烘、无像素中心的三角数、有效命中和边距。需要像素时用 SDK 的 `Client.image`，不要把整张图写进 Agent 上下文。

### 原生雕刻与形态键迁移

运行 `pcme status` 确认 `sculpt` 为 `pcme.sculpt/1`。锁定工程副本、选区和修订号。P04、P07、P08 的 `topology-trial` 可试算和更新雕刻层。P12 只读对照，P14 只回查。选区中心适合验证小笔触，精确落点用沙盒坐标和压力轨迹。

```powershell
$steps = '[{"tool":"sculpt_stroke","version":1,"params":{"brush":"inflate","radius":12,"depth":0.1}}]'
python -I -B -X utf8 scripts/bus.py pcme sculpt-layer --stage P08 --revision "$v" --steps "$steps"
python -I -B -X utf8 scripts/bus.py pcme sculpt --revision "$v" --candidate "$candidate" --query keys
```

用试算返回的 `candidate` 回查 `levels`、`mask`、`keys`，需要时用 `--start` 和 `--limit` 翻页。确认后同一修订用同组步骤加 `--apply`，仅更新可撤销层。取新修订，切回最高级并复核。保留含雕刻层的写回前快照，单独执行 `pcme edit --task topology-trial --stage P08 --revision <新修订> --preset modifier_apply --tool-version 1`。检查变动预算后，通过下文 `pcme apply` 提交**写回试算**的候选号，再 `handback` 重放。层试算号和写回候选号不能互换。

P12 用 `pcme geometry --source <写回前.pcme> --candidate <写回后.pcme> --inspect key-compare` 比较完整工程，检查 `coverage` 为 `sculpt_lineage`、逐键误差、权重和绑定。来源不匹配、重放超差、保护区冲突或动作资料不完整时保留原件，交人处理。回执的 `signoff` 为空，表情、组合驱动和试弯仍须核验。

## Python 直接接入

从已安装的总技能 `scripts` 导入 `daps_pcme`。连接现有宿主用 `Adapter()`。宿主自行管理引擎时，可以传入它所持的 `pcme_sdk.Client`。二者都遵守同一写入权。下例只观察已打开工程的当前选区。

```python
from daps_pcme import Adapter

host = Adapter()
state = host.status()
if state['available']:
    rev = state['revision']
    print(host.inspect(rev, 'rig-check', rings=1))
    page = host.geometry(rev, 'uv', 'rig', rings=1)
    print(page.summary())
```

`inspect` 在同一次读取中取齐所需字段并调用专项。`open_geometry(path, 'uv', 'rig', name=...)` 从本机工程读同一格式的页，离线版本不能用于在线写入。原面按 `counts/loops` 还原，`tri/tf` 是对应的三角面及其所属原面，用于求交和评估。`vid/fid` 是稳定编号。局部页的 `vertex_rows/face_rows/corner_rows/triangle_rows` 对应原表的行号。`selected` 和 `locked` 分别记录选区和锁区。刚打开的工程、人工改选和撤销都会更新版本。

## 一个连续的在线操作

以下沿用同一版工作副本。尖括号内的内容须换成上一步回执或当前工程给出的值。示例位移和点数上限仅适用于这处左翼。先按当前任务确认允许的变更。

```powershell
python -I -B -X utf8 scripts/bus.py pcme regions --revision "<当前版本>" --query Wing_L
python -I -B -X utf8 scripts/bus.py pcme select --revision "<当前版本>" --name Wing_L_bone08
python -I -B -X utf8 scripts/bus.py pcme geometry --revision "<选择后的版本>" --rings 1 --parts uv rig
python -I -B -X utf8 scripts/bus.py pcme edit --revision "<选择后的版本>" --task mesh --stage P02 --code "move(selection,Z * 0.1mm)" --max-move-mm 0.11 --max-points 348 --request-id "<试算请求号>"
python -I -B -X utf8 scripts/bus.py pcme apply --revision "<试算基准版本>" --stage P02 --candidate "<通过的候选号>" --request-id "<提交请求号>"
python -I -B -X utf8 scripts/bus.py handback "<回执路径>" --source "<编辑前.pcme>" --candidate "<编辑后.pcme>"
```

`select` 同次给出实际部位名、命中数、锁定数、未锁定数与选区摘要。未锁定数不代表本次试算一定能通过。同名部位使用 `regions` 返回的编号消歧。申请提交后读 `current_revision`，不要复用试算前的版本。

同一笔请求超时重试时保留请求号和全部参数。换操作换请求号。`--actor` 在 `pcme` 与子命令之间，按实际客户端填写。试算拒绝时读 `trials[].failed`，先复查位置和原因，保持原检查与限制。协作和单步模式等待驾驶员决定。自主模式下已经获准提交时可在 `edit` 使用 `--apply`。撤销或重做分别使用 `pcme undo` 和 `pcme redo`，均需当前 `--revision`。

## 交回与边界

保留编辑前工程、候选 `.pcme`、同名 `.pcme.history` 和 `.pcme.daps.json`。已有未保存变更时，使用 `saved.daps.source` 指明的输入快照。总线复核原件与副本摘要，从历史独立重放并复测。位移、拓扑或依赖的专项复核不通过时不收件。原始比例未确认时单列无法按毫米复核的限制。项目变更单的 `receipt` 只填 `source`、`candidate` 和 `report` 三个项目内相对路径，历史由报告清单定位。技术核查通过只登记待验收。无需把整份模型、贴图或逐点数组放入对话。

Blender 专项按已验证的交接副本继续，沿用真实骨架和解算配置。不能把 `.pcme` 改扩展名交给只读 `.blend` 的工具。贴图交接只覆盖已存通道。缺少原图时标记缺项。Live2D 使用独立的运行工程。

`recheck` 复用重放时的前后快照和选区。`inspect_before_continuing` 要逐项查前后异常，`reselect_or_review` 要缩小选区或复核取样，`scale_unknown` 和 `mapping_required` 表示缺少比例或点号映射。`remaining` 提醒后续专项。新工单使用重放结果写入 `pcme_recheck`。有未决项时，`project status` 和续接说明保留复查原因。旧工单没有这项证据时沿用原记录。

## English quick reference

Use [DAPS 1.4.0](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/DAPS-1.4.0.zip) with [PCME 1.6.1 for Windows x64](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/PCME-1.6.1-Windows-x64.zip). Verify the [release checksums](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0). Keep `交付` and `PCME` side by side. For native DAPS access, run the first PowerShell block above with Python 3.12 x64. In the same shell, switch to `skills/daps` in the repository or `daps` in the Skill ZIP. Give the agent the same interpreter and SDK path. For MCP, use the client templates in `PCME/clients` with the absolute path to `交付/engine/pcme-core.exe`.

After upgrading, use `pcme status` to check that `sdk_version` and the running `version` both read `1.6.1`. Check `stage_compatible` and the active permissions. Save your work and exit an older workbench before starting the new one.

**Real-time lighting.** Press `L` to inspect studio settings and `Ctrl+Q` for four views. Material and solid GPU views use up to 16 active project lights. Check the viewport, studio and light shadow switches and the object's render setting. Hover over the GPU indicator to check the adapter and shadow state. Use `pcme studio --revision R --query lights` for settings and `pcme studio --revision R --query illumination --frame 12` for a sampled frame. Substitute the current revision and a valid frame number. Pending candidates leave the applied lighting unchanged. Use `F9` for full materials, reflection, transmission and soft area shadows.

AMD and NVIDIA share the Direct3D 11 path at feature level 11_0. Testing covered an AMD Radeon RX 7900 XTX. NVIDIA hardware testing is pending. From `交付`, start `.\PCME.exe --gpu=amd` or `.\PCME.exe --gpu=nvidia` to select a vendor. For a new bus-launched process, set `PCME_GPU` first. An unavailable adapter, layered translucency, point scans or transform previews can trigger CPU fallback. CPU previews show simplified shadows after movement stops.

**Task counts.** The main Skill and 13 specialists use PCME for 33 of 53 tasks. Across all stages, 21 are always read-only, one is selection-only and 11 allow trial edits. `pcme workflows` counts default stages and reports 22 read-only and 10 trial-edit tasks because `paint` defaults to diagnosis at P09. Painting trials require P10. The other 20 tasks stay with their specialists.

When asked to open the workbench, use `pcme launch`, optionally with `--blank` or `--open PROJECT.pcme`. It reuses a matching session and leaves other projects untouched. Check `ready`, `action`, `project` and the live permissions. The default executable is `交付/PCME.exe` next to the SDK directory. Set `DAPS_PCME_EXE` to its trusted absolute path for a custom install. The examples above show revision-bound `tools`, `display`, `model-state`, `scan` and `foundation` commands. The four edit groups are precision, object, mesh and shape. Each produces a trial.

Use `pcme reference --revision R --pairs <json>` with stable vertex IDs and coordinates in the stored image. A uniform scale and translation fit needs at least two distinct projected landmarks. Inspect the per-point outline residuals before accepting alignment. No image or mesh is changed. Use `pcme physics --revision R --clip N --frame F` for cumulative full-chain counts and contacts. Paging limits the response only. Missing dependencies, absent physics and untested collisions remain unverified. Use the original solver for live feedback and settling.

**DeepSeek Harness (DSH)** users should run `python -I -B -X utf8 scripts/bus.py pcme --actor dsh status` from the main DAPS Skill folder. Pass `--actor dsh` on every PCME call. Omitting it selects `codex`. Use the same client identifier for preview and commit. Use `Client(actor="dsh")` for the SDK or `--client dsh` for MCP.

Use the commands above from the [DAPS folder](../SKILL.en.md) with the Python environment used by PCME. Set `DAPS_PCME_ROOT` to a trusted local SDK installation. The [optional adapter](../scripts/daps_pcme.py) prefers PCME for supported geometry when no tool list is supplied or when PCME is included. Plans are offline. Check the running host with `pcme status`. Request a revision-bound selection, inspect it, preview the authorized operation, then submit a passing candidate. Use a fresh request ID for each change and the same ID for an exact retry. A failed or stale request cannot authorize fallback writes.

On PCME 1.2.0 or newer, check `pcme.rig/1` and use `pcme rig` for the saved pose, viewport playback, joint weights or a sampled frame. Send versioned `--rig-steps` to `pcme edit` under the relevant stage. Use `rig` or `controls` at P11 and `animate` at P13. Verify all original spring chains and dependencies. Preserve the source and stop when a dependency cannot be evaluated. Keep P12 review independent.

On PCME 1.1.0 or newer, check for `pcme.sculpt/1` in `pcme status`. Preview `pcme sculpt-layer --stage P08 --revision <revision> --steps <json>` and inspect the candidate with `pcme sculpt --revision <revision> --query keys`. P04, P07 and P08 allow reversible layers via `--apply`. To write the base mesh, save the pre-bake project and request a fresh `topology-trial` with `modifier_apply` at the highest level. Commit its candidate, then replay with `handback`. For P12, compare the complete before/after pair with `key-compare`. Check `sculpt_lineage` and all key errors. Leave missing lineage or unsafe results for human review.

On PCME 1.0.0 or newer, use `pcme uv --revision <revision> --query quality` for bounded metrics. P09 `unwrap` and P10 `paint` accept a versioned preset or a JSON array via `--uv-steps`. P09 `paint` is diagnostic. Check overlap, texel margins and projected misses before handing the candidate back.

Use `pcme workflows --skill "Character Modeling"` and `plan model --stage P14` for stage-specific access. Supply the same stage to the plan, trial and `pcme apply`. Missing stages and cross-stage commits are rejected. Handback and project records keep `stage` and `stage_verified`. A legacy receipt without its stage remains unverified. `model` at P12 and P14 is read-only. `pick` changes selection only. Reserve `--all` for offline audits.

For `character-review`, `key-compare` and `base-check` use `pcme geometry --source <source.pcme> --candidate <candidate.pcme> --inspect <task>`. Optionally identify a source region with `--name`. Compare whole snapshots of one project with matching stable IDs. The default tolerance is 0.01 mm. Check missing scope, unmatched keys or protected motion. Other checks accept single sources.

Keep the exact input, candidate, history and receipt. The `recheck` field of `handback` reports the specialist measurements on the verified selection. Run `handback` to replay the edit and recheck its scope. Technical evidence leaves the work pending visual review. Keep full physics, controls and Live2D with their required hosts. Geometry, binding and image counts cover only the observed stage.
