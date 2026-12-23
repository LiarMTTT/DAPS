# Blender 静态 UV 试片工具

在 Blender 原生工作区核对目标、实际切缝与回贴。下文的离线检查页用于辅助复算和查看证据。完整 P09 流程由配套的 `daps-uv-texture` 衔接。

用于有可信源件、要按真实共边重新拆 UV 的静态网格。配合[展开与纹理](uv-texture.md)、[局部操作](console.md)使用。只在新的后台 Blender 进程中调用 [uv_console.py](../scripts/uv_console.py)。脚本会重新初始化场景，不能在用户正在编辑的会话中运行。使用 Blender 5.3.1 自带的 NumPy，无常驻插件、服务或外部下载。浏览器可直接离线打开每一步的 index.html。

## 读取与试做

在本技能根目录下运行。示例用 PowerShell 的参数数组，Blender 路径可用本机绝对路径替代。每条写命令指定一个全新目录。输入优先保留只读原件，切换版本可以直接返回上一步。失败目录保留失败信息，不沿用其中间结果。

```powershell
$b = 'blender'
$uv = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1','-t','4','--python','scripts/uv_console.py','--')
& $b @uv prepare input.fbx base --name CharacterA
& $b @uv inspect base/base.blend --face 0
& $b @uv inspect base/base.blend --plan probe.json
```

1. `prepare` 接收单静态网格 FBX 或只有一个 FBX 的 ZIP。以世界坐标重建，不按位置合点。检查点、边、面和面角顺序，丢弃原材质、图、UV、法线自定义数据。不用于保留绑定或原有 UV。查看 `report.json`、`topology.json` 和重开的 `base.blend`。
2. 打开 `base/index.html`。点击原网格可查前后命中、法线、邻边。正视沿世界 +Y，+Z 为上。拖动旋转、右拖平移、滚轮缩放。按 Shift 加减面，F 聚焦。查错可按异常类型逐处隔离，再恢复整体。“导出探针”保存点击时的相机、归一化像素和可见范围。用上面的 `inspect --plan` 复算，看 `same_faces` 和世界坐标。正交视图基于真实面角三角化，简化着色与材质预览仍需在 Blender 里比对。
3. 选区只沿绕序一致的普通共边生长，遇到已知退化面、重复面、锁区或试缝停止。夹角按一步内的两个面比较，沿渐变曲面仍可能越过部位。先隔离，再按整体遮挡检查。点“追边”，在已选面上逐个点端点，按屏幕走向与三维长度寻找可见共边。看红线，Esc 结束。探针的边号也能切换单边。导出前确认所有试缝位于选区内部。外缘已经是试片边界。
4. 同版 JSON 可重新读入。内部保留 64 步撤销，刷新前导出文件。面、点、边编号从 0 开始。令牌覆盖来源、对象名、坐标、变换、面序、面角连接、三角化、UV 层与活动索引、缝和材质槽。独立选区以 JSON 给出的编号为准。令牌不验证整份工程、任意节点或图稿内容。人工改网后重新取样。

也可以从已识别的真实面号本地扩选，或在 Blender 的工作副本中选面、退出编辑模式、保存后读出。示例编号只演示格式。先打开原页读入生成的 selection.json，核对与预期一致再试展开。多次传入 `--lock 面号`、`--stop 边号`、`--seam 边号` 分别锁面、阻止扩选和标记内部试缝。

```powershell
& $b @uv select base/base.blend pick --part '袖口 / 外侧' --seed 0 --rings 3 --angle 45
& $b @uv select selected.blend captured --part '袖口 / 外侧' --capture
& $b @uv trial base/base.blend trial01 --plan pick/selection.json --size 2048 --padding 8
```

## 展开检查与回贴

- `trial` 在独立副本中只提取所选面。拒绝过期、重复、越界、锁区冲突、多面共边两侧同时入选和异常绕序。保留原点、边、面映射与 `base_*` 网格属性。默认 ANGLE_BASED，另可选 `--method CONFORMAL` 或 `MINIMUM_STRETCH`。打包不自动旋转，`--rotate` 可整体转 90、180、270 度。局部试片独占一个方形图集，多个同图部件须放进同一次试做检查。
- 在 `candidate.blend` 及 `index.html` 查看灰模、方向格和岛。白色箭头沿 +V。点击 UV 反查表面，或选中整岛。试片和整模对照页可按映射导出原始面号。采样层为 DAPS.Paint。调整 UV 时将候选另存到同一目录，切回对象模式，再指定层重新核查。改变几何、点序或映射后应从新起点开始。
- [检查代码](../scripts/uv_audit.py) 按真实共边两端 UV 分量差不超过 1e-6 判连续，独立记录几何开边、跨岛、同岛剪口、分叉、标缝未断与未标断边。按 Blender 最终环三角面检查绝对面积不超过 1e-14、反向、越界、正面积重叠、岛间距不足两倍外扩预算和图集外边距不足。重叠采用包围盒筛选与分离轴检测，切触容差 1e-10。超出密集检测预算会中止，不给通过结论。密度单位是像素每世界单位，拉伸比为两个主方向的缩放比。重叠、反向、越界等异常按单层非镜像目标拦截。镜像、故意复用、透明叠片、UDIM 和独立烘焙需按专门流程判断。
- `blocked` 只保留诊断，不发放模板。查看 `audit.json`，其中三角面号用 `triangle_faces` 找试片面，再用 `mapping.json` 找原面。`needs_visual_review` 表示仍需亲自看拉伸、方向、遮挡、连续笔触和风格。边距预算只用于检查，工具没有自动把颜料扩到岛外。目标最小尺寸另跑一次 `review`。
- [绘制接口](../scripts/uv_paint.py) 为同版试片输出线框、岛分色、覆盖遮罩和方向格。通过检查后才有 `template.json`。按项目允许的方式另画纯底色。用 `canvas` 可拿到空白 `draw.blend` 和同目录的 `paint-here.png`。在 Blender 的纹理绘制模式下操作，单独保存外部图像。模板、工程或分辨率变化要重新核查，外部 PNG 的绘制来源仍需人工核实。

```powershell
& $b @uv review trial01/manual.blend trial02 --layer DAPS.Paint --size 2048 --padding 8
& $b @uv canvas trial01/candidate.blend canvas01 --manifest trial01/template.json
& $b @uv bind trial01/candidate.blend painted01 --manifest trial01/template.json --paint canvas01/paint-here.png
& $b @uv assemble base/base.blend context01 --patch painted01
```

[整模回贴](../scripts/uv_assemble.py) 的 `--patch` 可指定已通过技术检查的试片目录或回贴目录，多次传入以并列查看同版、无共用面的多图集。验证几何、逐面角映射与 UV 摘要，重开 `context.blend` 复查相对路径、贴图尺寸、sRGB 和节点连线。未分配面使用单独灰色材质且 UV 为零占位。跨图、未分配区域边界和多面冲突见 `atlases.json`。不能用局部结果替代整身检查。网页打光是快速近似，法线、粗糙度、遮罩、AO、动画与目标端仍按项目复验。

## 回归

```powershell
& $b --background --factory-startup --disable-autoexec --python-exit-code 1 -t 4 --python scripts/test_uv_console.py
```

[测试脚本](../scripts/test_uv_console.py) 只在独立临时目录使用合成几何和校准色带，检查选区与版本、叠层、共边、面积、重叠、边距、改动后拒绝、回贴、换目录重开和多图集冲突。不能替代角色局部看片。
