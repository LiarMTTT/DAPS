# 动态材质与导出回读

总线 `plan dynamic-uv` 分派动作中的接缝和形变复查，`plan material-readback` 分派导出与实际目标端对照。可从静态模型、绑定后的角色或已做好的动作接手。先定目标软件、版本、渲染管线、格式、帧率与复核范围。保存原件、最先出错的帧、最差帧、修正后的同帧及回零。变更只在独立副本上做。

## 用同一张图分清问题

| 观察 | 先查什么 | 可以交回的结论 |
| --- | --- | --- |
| 实体模式的颜色不对 | 活动图、显示方式、场景灯光与色彩管理。换成无光照底色再看 | 只有工作视口异常时修显示，保存对照图。不要先改像素 |
| 近景干净，拉远或斜看串色 | 渲染 UV、采样方向、岛间留白、延边、mip 层级、压缩和过滤 | 先在独立试片查原始像素与线性过滤。用真实目标尺寸和平台压缩复验 |
| 颜色沿衣片边界突然变化 | 按原面分部位和材质槽，再核对实际取样图与两侧 UV | 不同材质的共边保留，配色、包边、条纹、睫毛等设计边也不能自动涂平 |
| 同一条线在抬手时变宽 | 逐帧看底色、固定三角形热图及接触，保持动骨全开，逐链对照主控和解算轨迹定位牵引源 | UV 和纹理没动时先回查走线、层次和权重。局修交给对应工序 |
| 进入目标端后袖片露空、头发反光跳变 | 把背面剔除、材质槽顺序、法线切线、压缩、ORM、蒙皮丢权重分别查清 | 固定动作对照默认导入与修正版本，再只切一个参数。记录平台实播和未覆盖项 |

抬臂先看腋下包边、内袖与腕口，回望看侧领、后肩与发束。按用途参照 [A02 与 A08](../../character-modeling/references/建模执行规范.md)。整身测量、局部返修、实机回放和创作者认可分开记。

## 只读复查

以下在源码仓库根执行，路径变量指向已核对的独立工件和当前批次。`$Python` 为装有 Pillow 的 Python 3.11+，`$Blender` 为独立 Blender 可执行文件。项目内测试根、临时目录、日志、用户配置与缓存应在启动前隔离。Blender 5.3.1 已用自带 NumPy 验证，工具复用同批的 [UV 读取脚本](../scripts/uv_materials.py)及相邻建模专项的共享脚本。不要在创作者打开的 Blender 窗口里运行。

```powershell
$uv = 'skills/daps-uv-texture/scripts'
$bus = 'skills/daps/scripts/bus.py'
$bg = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1')
$images = Get-ChildItem -LiteralPath $TextureFolder -File -Filter '*.png' | ForEach-Object { $_.FullName }
& $Python -B "$uv/dynamic_plan.py" --source $Before --candidate $After --images @images --object $Mesh --range $Start $End --out $Plan
& $Blender @bg --python "$uv/dynamic_check.py" -- --source $Before --candidate $After --plan $Plan --out $Audit
& $Python -B $bus handback "$Audit/report.json" --source $Before --candidate $After
```

- 输入为两份独立保存的 .blend，允许字节完全相同的复核副本。帧区间含两端，至少两帧。选同一对象、同一绑定姿势、同一骨架与整数帧动作。只接受单层 Armature、非实例网格。需要形态键、布料缓存、程序化材质、带透明度的图或多格 UV 时分出相应试件，用专项做补充对照。
- 当前自动核对路径为直接输入 Principled 的不透明底色与 RGB ORM。底色用 sRGB，ORM 用 Non-Color，G 接粗糙度、B 接金属度，R 连 glTF Material Output 的 Occlusion。采用同一活动的 0–1 UV、Linear、Extend，材质与取样在区间内固定。两版存储方式一致。交接时外置图用相对路径，放在候选目录内。原件外置依赖也应另行归档和复核。
- `--images` 只给实际用到的底色与 ORM 原始 PNG。按源文件和独立解码的顶向下 RGB8 分别取摘要。在 Blender 先核对实际像素，直接字节不匹配才对 sRGB 测试线性转码。两种都不匹配则停止。保持 ORM 原始数值。
- 不传权重参数时全部锁住。只有对应绑定工序明确了修改区，才可给计划命令追加 `--weight-vertices`，文件为允许变化的零起点顶点编号数组。`--regions` 接受区域名到静置三角形编号数组的 JSON 对象。区域从该版本网格的 `loop_triangles` 建立，不能直接填原面号。切换对象、三角划分或改网必须重新映射。先冻结修改范围，再试做候选。
- 默认每条同材质 UV 断边取 5 个内点，检查第 0 到第 4 级。可用 `--steps` 与 `--mip-levels` 调整。图宽高需被最大层级对应的降采样倍率整除。生成使用新的计划文件和空缺的输出目录。任一步失败都应停下查原因。

## 读报告和返修

1. `profile.json` 给出网格、静置角法线、实际采样、骨架和姿势摘要，记录帧率、单位和首尾点差。`frames.json` 每帧记录源件和候选，核对骨架姿态、对象矩阵、逐角 UV、面材质和保护区坐标。权重变化范围直接查 `changed_weights`。
2. `frames.json` 的区域行按顺序为最长主轴、最短主轴、两者对应的静置三角编号、长于 2 倍和短于半长的三角数。对固定三角形从未变形网格到每帧局部曲面求两条主长度比。第一帧并不一定是绑定姿势。`area_min` 为最小面积比，`tessellation` 记录求值后编号对应的划分变化。高亮阈值只用于筛查，过细三角形要回看原面和实际可见性。另查翻面和穿插。
3. `edges.json` 只按原多边形的共边配对，统一两侧的顶点方向。开边、非流形、绕序异常另计。同材质断边分别存各层各采样点中最大的通道差，底色先在线性空间过滤再编码，ORM 保持数据值。此处模拟固定层级的盒式降采样与双线性读取。真实硬件导数、各向异性和压缩另验。`protected` 中跨槽边界不参与自动混色。
4. 需要修贴图时保留边界、遮罩与设计细节，走[局部补绘](paint.md)。需要修权重时按共边和结构限制影响范围，交回[骨骼与蒙皮](../../daps-rigging/SKILL.md)。比较改动区、邻区、全身、遮挡、接触和回零。若试改牵动了未授权区域，丢弃试改结果，保留原件与失败证据。

## 空场景与实际目标端

固定视角、时间、单位与色彩条件。从独立候选导出需要的格式，在新场景导回。用对应的三角角点、UV、材质名、层级和绑定姿势重建映射。拆点后不可仅按顶点序或最近位置匹配。以源帧号和时间对齐片段，逐帧量最大点位差，另看法线、切线手性、极小权重、帧率、回零与贴图摘要。无光照底色和中性光各拍一遍。目标端再比较默认导入、修正后和单因素对照。版本、管线或宿主改变都要重测。

### 可选 Unity Built-in 预览

已验证 Windows、Unity 2022.3.22f1、Built-in、Linear、Generic 的单网格、单片段流程。使用单独的空项目。只拷贝当前候选的 FBX、相对贴图和随附的[着色器](../assets/unity/DapsORM.shader)与[编辑器命令](../assets/unity/Editor/DapsMaterialImport.cs)。各自保留在同一目录及其 `Textures`、`Editor` 子目录。一个项目只需要一份相同编辑器脚本。

```powershell
& $Blender @bg --python "$uv/dynamic_unity.py" -- --report "$Audit/report.json" --source $Before --candidate $After --fbx $Fbx --out $NewManifest
```

- FBX 主名及图名标签用字母、数字、下划线或短横线。每个材质一对同尺寸方形图，按 `Textures/标签_BaseColor.png` 与 `Textures/标签_ORM.png` 命名，边长为 32–8192 的二次幂。使用双面、非透明、单 UV、线性蒙皮、单位缩放为 1、物体与骨架世界矩阵为单位矩阵的工作副本。导出保留法线和切线。约定 FBX 前向 -Z、上向 Y，本流程 Unity 静置位置为 Blender 的 (-X, Z, -Y)。先核对坐标约定，其他轴向须适配。
- 生成器只核对已检查的副本并记录 FBX 摘要。将新清单以 `DapsMaterial.json` 放到 FBX 旁。把目录放入目标项目 Assets 下，等待编译，右键清单选「DAPS → 生成带动作的材质预览」。命令会重设所选 FBX 和贴图副本的导入选项，创建独立预览目录与材质、控制器及预制体。必要时按 UV、静置位置和骨名在派生网格恢复丢失的小权重。比较前后位置及完整动作。不能把生成清单或创建预制体记作实播。
- 特制预览着色器只用于检查双面、颜色、金属度、粗糙度、遮蔽和单一主光。未覆盖其他渲染管线、手机预算、Humanoid 映射、角色平台或 NPR。目标项目另做性能和外观验收。

### 交给总线

`report.json` 默认只记录动态核对，`delivery` 为空。已有真实目标端结果时可把回读记录与指定文件绑定成新报告。使用 [dynamic_delivery.py](../scripts/dynamic_delivery.py) 以候选目录为根校验附件，原报告不动。

```powershell
& $Python -B "$uv/dynamic_delivery.py" --report "$Audit/report.json" --source $Before --candidate $After --receipt $Playback --evidence @Evidence --out "$Audit/with-playback.json"
& $Python -B $bus handback "$Audit/with-playback.json" --source $Before --candidate $After
```

`$Playback` 为 `daps.uv.readback.1` JSON，含候选摘要 `candidate_sha256`、`range`、`fps`、`triangles`、`slots`、`imports` 数组、`target` 对象、`views` 数组和空的 `signoff`。每次回读写明 `asset` 相对路径、`sha256`、`frames`、`fps`、按帧排列的最大点差 `errors`、全段 `max_error` 和 `uv_error`。目标端另给 `name`、`version` 和 `movie`，资产须与某次导回一致。每个机位记录 `frame`、`camera`、`flat`、`neutral`、`reopen` 和 `target` 四张图。`@Evidence` 传导出件、截图、视频和需要绑定的其他文件，不重复传回读记录、源件或候选。

总线核对文件摘要、版本、帧序、极值和附件覆盖，项目回执同步登记贴图与回读文件。`recorded_only` 表示目标端有实测记录，`needs_visual_review` 保留外观与用途判断。数据真伪、穿插可见性、性能与最终采用都需查看对应证据。
