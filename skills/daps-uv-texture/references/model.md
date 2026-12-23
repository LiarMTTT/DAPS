# 整模制作与复核

## 先选正确的范围

- **确认版继续补绘**　对照最新版工程、上一轮范围和实际采样图。先用 verify 看使用的图、层和着色，把目标分成保持、局部补绘、重画三类。已有可用 UV 时用 `plan --use-layer`。只修参考图或用户只问原因时留在相应步骤。
- **重新展开**　无可用 UV，或已决定重拆，使用 `plan` 并审查真实共边。已有可保留底图时先保留旧层和旧工程，只有经原网格与新网格逐面角核验后才进行投射或烘焙。旧 UV 遮罩不能直接复用。
- **部分几何**　只对一圈眼睑、一道裙褶等试做时，用[独立试片](tools.md)，不要把未画区域也标成已交付。试片的面编号以 mapping.json 回到原件。
- **复杂工程**　工具处理单个本地静态网格、对象模式、方形单块独立图集和支持的直接着色节点。动画、骨架、形态键、修改器、实例、映射节点、UDIM、刻意重叠和跨物体共图另在保留原工程的副本核对。不要为了运行脚本去掉绑定。多对象共图须合并审查同一张图上的覆盖。

## 同一款模型的完整路径

所需环境是 Blender 自带 NumPy 的后台进程，以及装有 Pillow 的 Python 3.11+。实测 Blender 5.3.1。安装包带通用静态模块。命令从**项目工作副本目录**运行，示例 `$s` 指向本子技能目录，`$b` 可替换为本机 Blender 可执行文件。每轮使用新的输出目录与工单名，发生失败时查看 failed.json 或进程输出。每款模型分别执行。不要在用户现场进程运行这些脚本。

```powershell
$env:PYTHONUTF8 = '1'
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$s = Join-Path $homeDir 'skills/daps-uv-texture'
$b = if ($env:BLENDER_BIN) { $env:BLENDER_BIN } else { 'blender' }
$py = Join-Path $HOME 'AppData/Local/DAPS/BlenderCockpit/tools/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $py)) { $py = 'python' }
& $py -c 'from PIL import Image'
$uv = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1','-t','4','--python',(Join-Path $s 'scripts/uv_workflow.py'),'--')
$paint = Join-Path $s 'scripts/paint_set.py'
$bus = Join-Path (Split-Path $s) 'daps/scripts/bus.py'
& $b @uv inspect source.blend --object Character
```

### 1　清点与分区

下列两条选一条。第一条在副本重新展开，第二条保留指定层。只在授权以纯几何起步时，才用 `prepare input.fbx clean01 --name Character` 提取静态网格并改用 clean01/base.blend。不要对保留路径运行这个导入命令。

```powershell
& $b @uv plan source.blend plan01 --object Character --size 2048 --padding 8
& $b @uv plan source.blend plan01 --object Character --use-layer UVMap --size 2048 --padding 8
```

打开 plan01/mesh.json 和 plan01/plan.json。mesh.json 的 input_sha256 是本次输入工程，source_sha256 是对象记录的更早来源，没有记录时为空。plan.json 中的 source_sha256 对应本次输入工程。核实对象、几何令牌、原 UV、材质、退化面、多面共边、绕向和锁区。多款模型的面号与模板互不通用。检查 plan.json 中的 atlases，保存核过的方案为 reviewed.json。

- 每个分组有 part、faces、size、padding。面号从 0 起，整模所有面各归属一次。无材质时初始只有一组，按[真实部位](seams.md)重新分组。已有 UV 时依据可识别的相同底色图合组，检查隐含共图、镜像和同图不同采样。跨材质的独立图集可同时占用 0–1 空间。
- 重拆时每组的 seams 是组内普通共边编号。保留已有有效缝，逐条沿结构核对，不按高度或固定角度批切。method 可用 ANGLE_BASED、CONFORMAL、MINIMUM_STRETCH，rotate 可为 0、90、180、270。方向要由实际部位决定。保留 UV 的方案无需这些字段。
- 单图边长可选 256 至 4096 的 2 的幂。示例的脸、皮肤、袖与饰品各用 2K，头发与裙装各用 4K，外扩预算分别为 8 和 16 px。这是一次角色案例的取舍。按镜头比例、目标显示尺寸和实际细节调整。每侧预算 p，外框至少 p，岛间至少 2p。
- 褶面粘连、领口横跨多边形、眼角多层共边时，先还原前后关系。沿衣边取正、斜、侧、背面锚点，在真实表面拟合两侧包边。授权改几何时可以原边端点与插值比例登记新点，对照切分前后的法线、面积、轮廓与首命中。改完从新版本重建计划。只改底图时以连续遮罩处理。不要把某一款角色的坐标、配色或宽度作为通用默认值。

### 2　图集与工单

```powershell
& $b @uv layout source.blend sheets01 --plan reviewed.json
& $py -B $paint draft sheets01 --out recipe01.json
```

先查 sheets01/layout.json 的 status。若为 blocked，保留诊断，按编号看 audit.json 的坏三角面、拉伸、边距与原面映射，修后重新导出。通过时逐组检查 candidate.blend、direction.png、wire.png、islands.png、mask.png 与 mapping.json。候选为隔离副本，工作层名为 DAPS.Paint。原采样层在 plan.json 中。覆盖图只说明哪些像素在岛内。

共同边按两端 UV 分量差不超过 10⁻⁶ 判连续，三角化后面积不大于 10⁻¹⁴、意外反向、越界、正面积重叠、缺少覆盖像素的岛和外扩预算不足会拦下出图。过密扫描超出预算时单独处理。对同岛剪口、分叉、单面岛、标缝未断和未标断边逐项看片。需要改的先退回，能保留的记录理由。

编辑 recipe01.json，路径相对于该文件。保留 id、part、size、template 与顺序。action 只取以下三种。

| action | 需要填的内容 | 保护范围 |
| --- | --- | --- |
| keep | original 填当前实际底色 PNG，原有 ORM 也填入 orm。result 和 mask 留空 | 仅限已确认的同 UV 同图，原文件散列不变 |
| repair | original、mask、reference、result、brief、orientation、seams、exceptions。原有 ORM 填 orm | 只修底色。单通道 8 位黑白遮罩，白可改、黑保护。保留遮罩外所有通道、ICC 和原 ORM |
| new | reference、result、brief、orientation、seams、exceptions。original 和 mask 留空。若有 orm，填写 orm_origin | 同版模板新绘，result 使用独立文件名。ORM 另做，记录几何烘焙与材质依据 |

orientation 与 seams 写出实看方向、连续笔触与接边。exceptions 为脚本列出的各项风险填写观察依据。reference 可指允许使用的风格依据或带来源散列的清单。输出图可以在准备工单后再制作。文件缺失或取图不明确时查路径、打包和节点，不能用其他来源的底图充当原件。

```powershell
& $py -B $paint prepare sheets01 --recipe recipe01.json --out job01.json
```

### 3　真实绘制与补全

每组 surface.npz 保存本版实际三角面与表面映射。用 NumPy 的 `load(path, allow_pickle=False)` 读取。source_face、source_slot 对应原面和原材质，source_vertex、source_loop 对应三个原顶点和面角，uv、world_position、world_normal 按同一角顺序排列。用 layout.json 中的 surface_sha256 核实版本。生成素材回贴时，把目标像素中心换成 `((x+0.5)/宽, 1-(y+0.5)/高)`，按 UV 三角面的重心权重还原三维位置和归一化法线。只在属于该三角面的覆盖上采样。共边两面各自取图，极窄三角面再用子像素采样复查。避免按整面均色或从背后的另一层取样。

按[图集绘制规范](paint.md)选择授权的生成工具或真实绘制流程。用当前 UV 的覆盖、边界、分区、笔触方向和原设定来约束绘制。若得到的是独立虹膜、发丝、织物或饰品样本，按本款面角与表面坐标回投，保留生成依据、方向和映射。多视图投射先按深度排除遮挡，再补背面与接缝。不要把素材拼图、方向格或生成视角直接连到底色。

底色用同尺寸 sRGB 8 位 RGB 或 RGBA PNG。按岛做外扩，不把邻岛的颜色扩进来，保护区不能因外扩被改写。独立 ORM 为非颜色 8 位 RGB，红通道为按同版几何烘焙的环境遮蔽，绿为粗糙度，蓝为金属度。不要从画面明暗猜法线或遮蔽。新建材质用不透明直接着色，透明混合、法线或复杂图层另作专项。脚本不会代替绘制、AO 烘焙或自动补边。

```powershell
& $py -B $paint check sheets01 --recipe recipe01.json --job job01.json --out checked01.json
& $b @uv build source.blend deliver01 --layout sheets01 --checked checked01.json --packed-preview
```

检查通过后才构建。新绘工单检查图像与模板，另需看片判断画错部位、质感与方向。局部补绘逐通道核对保护像素。只改岛外的工单需单查外扩。输入、模板、授权遮罩或原图改变后，重新准备工单。检查记录用于发现意外混版，不能证明绘制者身份或素材权利。

build 生成独立静态 model.blend 与相对路径 Textures，灯光和相机只为检查。保留模式按原层回贴，重拆模式使用新层 DAPS.Paint，可用 `--layer` 指定其他新名字。指定 `--packed-preview` 另存可追加的 preview.blend，仅追加其中的 DAPS Preview 集合。现场副本默认不参与 F12。遵循[总技能的现场约定](../../daps/references/blender.md)，无现场授权时只交付文件。

### 4　比对与交回

```powershell
& $b @uv verify deliver01/model.blend check01 --proof
& $b @uv verify deliver01/preview.blend compare01 --compare check01/report.json
& $py -B $bus handback deliver01/report.json --source source.blend
& $py -B $bus handback check01/report.json --source deliver01/model.blend
```

- verify 可直接检查已有工程，多个对象用 `--object`。支持直接 UV 或默认渲染 UV → 图像纹理 → Principled 底色，可选 ORM。自定义节点需原生逐条检查。查看相机、暗面与遮挡后再决定是否修网。
- `--proof` 在独立工作场景输出同机位实体材质色、实体纹理、无光照底色和中性 Cycles。不会保存对原工程的改变。可用 `--direction X Y Z` 指定从目标指向相机的方向，`--frame X Y Z WIDTH` 设世界坐标目标和正交宽度，`--pixels` 与 `--samples` 控制正方形边长和 Cycles 采样。对照各款时按实际变换换算目标。另用当前项目灯光与最低使用分辨率复看。
- 比较按局部几何、实际三角面角 UV、角法线和每个面的图像内容及过滤方式进行。允许对象平移缩放、改名、显示材质拆槽和内外部存储不同。它不比较所有 BSDF 参数、场景光照与最终像素。换目录后再复开。需要 GLB 时另导出，在干净场景回读，核对坐标换轴、V 翻转、三角化、内嵌图和相同机位底色。
- 给总技能交回版本、原件与候选、制作依据、技术报告、实际看过的视角、遗留细节和回退位置。技术通过后仍需看片。绑定、表情、目标引擎和创作者决定分别记录。
