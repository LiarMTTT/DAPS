# Blender 工作区与本地工单

## 选入口

- **原生工作区**用于检查视口、批注、真实选区、UV 编辑、纹理绘制与接管。接有 Research 时按当前兼容版本读取连接、现场、网格与 UV，并遵守宿主的事务约束。批注在 BlendRelay 记录，候选由 Research 重新核实。DAPS 规划顺序，不让多个工具同时写同一现场。
- **保留原材质、绑定或已有 UV 的资产**先复制工程并清点外部图。可在 Blender 直接选边、标缝、调整岛和打包。记录原材质与 UV 采样节点，先在副本对照。需要保留变形器和跨对象节点的工程不能送进静态工具重建。
- **独立静态试片**用本子技能的 [uv_workflow.py](../scripts/uv_workflow.py)。安装包已包含共用模块，源码树从相邻的模拟建模技能读取同版模块。只在新的后台 Blender 进程运行。根据输入，脚本会重设该后台进程中的场景。整模多图集改读[整模制作](model.md)。
- **本地工单**使用本 Skill 的 [texture_job.py](../scripts/texture_job.py)，需要 Python 3.11+ 和 Pillow。它只接受 `daps.paint.1` 审查目录和单个方形 8 位 PNG 底色。镜像复用、UDIM、多层数据贴图、浮点或其他位深另行检查。脚本不会操作现场、发图或自动签收。

## 静态试片

以下示例从本子技能根目录运行，模型和产物路径换成项目工作区内的路径。示例中的 python 需有 Pillow，可按[整模示例](model.md)选择 DAPS 环境。先在副本中选好面，回到对象模式保存。只在明确要求丢弃原 UV、材质和图片的静态 FBX 或单 FBX 压缩包上使用 `prepare`。已有 `base.blend` 时跳过导入。每次写入使用新目录。

```powershell
$uv = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1','-t','2','--python','scripts/uv_workflow.py','--')
$job = 'scripts/texture_job.py'
& blender @uv select selected.blend pick01 --part '外袖左侧' --capture
& blender @uv trial selected.blend patch01 --plan pick01/selection.json --size 2048 --padding 8
python -B $job inspect patch01
```

`select --capture` 按已保存面组选取，可指定 `--lock` 面和 `--seam` 内部共边。若改用 `--seed` 扩选，才可用 `--stop` 边和 `--rings`。角度与环数只限制扩选。把选区和缝放回 Blender 复核之后再试。手动调岛后将副本留在候选所在目录，指定真实层重新生成审查目录。

```powershell
& blender @uv review patch01/adjusted.blend patch02 --layer DAPS.Paint --size 2048 --padding 8
```

以下假设继续用 `patch01`。若改到 `patch02`，所有命令都必须跟着切换。尺寸和外扩仅为命令示例，用项目实际值替换。无法通过时查看 `audit.json` 和原面对应关系，先返工。有模板仍要看 `candidate.blend`。确认为新绘后可另建空白画布。

```powershell
& blender @uv canvas patch01/candidate.blend canvas01 --manifest patch01/template.json
```

## 从审查记录到绘制

先看 `inspect` 输出的 `scope`、`layer`、`template`、`warnings`、`worst_source_faces` 和实际画面。将本次观察写入项目的 `review.json`。以下是空表，缺项不能发单。带有原件映射的试片填 `patch`，其余图集填 `atlas`，后者也不能证明整身已经覆盖。记录文件用 UTF-8。

```json
{
  "template": "",
  "layer": "",
  "scope": "",
  "orientation": "",
  "seams": "",
  "exceptions": {}
}
```

`orientation` 写明哪端朝上、用哪个视角核过。 `seams` 写出跨接边的实际笔触和锁区。若有 `branches`、`slits`、`uncut_marks`、`unmarked_cuts` 或 `single_face_islands`，先判断能否接受。需要修就退回。保留的例外在 `exceptions` 用相同键逐项说明位置、用途与检查依据。没有警告就保留空对象。脚本只查键名和非空内容。

新绘命令使用已确认的绘制说明与参考。若用 `draw.blend`，记得将外部绘制图另存为新的 `color.png`。脚本不会产出这张图。

```powershell
python -B $job prepare patch01 --review review.json --reference design.png --brief '按已确认的方向绘制袖片，袖口与外侧花纹连续' --out new01.json
python -B $job check patch01 --job new01.json --reference design.png --result color.png --out check01.json
```

局部补绘改用以下参数。原图和结果必须为同尺寸、同 RGB 或 RGBA 模式、相同 ICC 配置。遮罩是独立的 8 位单通道 PNG，纯黑保留、纯白可改，两种值都要有。保护区逐通道比较，包含透明像素下的 RGB 和 Alpha。

```powershell
$repair = @('--reference','design.png','--original','old.png','--mask','editable.png')
python -B $job prepare patch01 --review review.json @repair --brief '只接续外袖缺口里的条纹，保护袖章' --out fix01.json
python -B $job check patch01 --job fix01.json @repair --result fixed.png --out checked-fix01.json
```

## 回贴、重开和整体验证

以下展示补绘路径。新绘将 `fixed.png` 换成 `color.png`、`fix01.json` 换成 `new01.json`、`@repair` 换成 `--reference design.png`。每一步成功后才进入下一步。

```powershell
& blender @uv bind patch01/candidate.blend bound01 --manifest patch01/template.json --paint fixed.png
python -B $job check patch01 --job fix01.json @repair --result fixed.png --bound bound01 --out reopen01.json
& blender @uv assemble selected.blend whole01 --patch bound01
```

`bind` 在 Blender 保存再打开 `paint.blend`，核实节点、采样层和相对路径。`check --bound` 对照它留下的重开记录与当前文件，本身不会启动 Blender。`assemble` 只用于同源、有逐面映射的试片。检查 `context.blend` 的分配范围、跨图边和未覆盖面。仍需看[接缝与打光](paint.md)。工具返回 `needs_reprojection_and_review` 表示待回贴，`needs_visual_review` 表示待看片。原始图稿来源、所有未声明的例外和实际视觉质量均需另核。

所有工单写入采用新文件，已有同名输出会停止。若参考、图集、映射、遮罩或原图变动，就重新审查、重新准备工单。
