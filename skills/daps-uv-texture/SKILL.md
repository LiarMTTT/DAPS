---
name: daps-uv-texture
description: UV & Textures · UV 与纹理。DAPS 的 UV 拆分与纹理补全子技能。用于 Blender 静态网格或角色的切缝、整模多图集展开、按已有 UV 新绘和蒙版补绘，以及诊断贴图错位、衣边色块、丢图和接缝。可检查动作中的拉伸、压缩和跨缝取样，复核 GLB、FBX 与 Unity 的底色和 ORM。支持接手 Tripo、混元等不同来源的模型。纯设定图、Live2D 平面拆件和骨权重调整走其他工序。 Unwrap meshes, paint atlases, diagnose missing textures and moving seams, and verify UV stretch, GLB, FBX and Unity material imports. 支持 PCME 原生 UV 编辑、转印、绘制、烘焙及副本复核。
metadata:
  version: "0.5.0"
  parent: daps
---

# UV & Textures · UV 与纹理

`diagnose` 和 `verify` 按实图尺寸运行 `pcme uv --revision R --query quality --scope all --resolution 2048 --gap 4`。示例数值按交付要求替换，重叠、边距和导出实渲分开记录。

**简体中文** · [English](SKILL.en.md)　For requests in English, follow the English edition.

**PCME**　已接入时优先走[原生总线](../daps/references/pcme.md)。从本专项目录运行 `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-uv-texture`，再用同一总线的 `plan <工序> --stage <Pxx>` 确认权限。在 PCME 1.0.0，先用 `diagnose` 查原面角和 `material-readback` 查原贴图，再用 `pcme uv` 分页核对层、面域、重叠与留边。P09 的 `unwrap` 可在副本上分层、固定、切缝、展开和排岛。P10 的 `paint` 可转印、绘制、烘焙和还原。P09 的 `paint` 只能诊断。副本须交回重放，检查像素回读、漏烘、色彩空间及同槽其他面。镜像、叠岛与 UDIM 分开判断。自动排岛只处理单张 0–1 图幅。动态拉伸和目标端实渲单独验收。

**制作边界**　禁止偷懒。UV、绘制和纹理资产只用 DAPS 已有且适用的能力、目标软件原生美术工具，或用户已安装并核实可靠的 Skill、插件与扩展。不得临时自写脚本或套壳批量造网格、改顶点拟合来代替现场美术；只读检查与 DAPS 明确用途的 UV 试片工具照文档使用。按原图和实际模型看片校正，岛数与工具成功不代替视觉验收。

**本专项的[实作方法](references/techniques.md)**　用同一姿势切换检查格、无光底色与受光图，对照源件、重导和目标端。按实际分辨率换算间距，保护已有 UV 与非目标像素。

按问题选读　[沿格线、底色与受光分层查缝](references/techniques.md#localize) · [按纹素和最终采样尺寸留白](references/techniques.md#unwrap) · [沿同一条边比较几何伸缩与图案滑移](references/techniques.md#strain) · [区分衣发丢失、背面剔除与透明排序](references/techniques.md#readback)。

**区分采样与形变**　静态裂缝先查展开和贴图边距。只在动作中拉伸时固定同一动作与拓扑逐帧比较。只有导出后异常看 P14 材质回读。灯光改变才出现的问题转技术美术。需要其他工序时再查[知识路由](../daps/references/knowledge.md)，可从总技能目录运行 `python -I -B -X utf8 scripts/bus.py kb --task dynamic-uv`。

从 [DAPS 总技能](../daps/SKILL.md) 接收本次目标、版本和保护范围。直接调用时先自行核对这些信息，沿用总技能的现场规则，不重复启动调度。只问原因时保留原件并停在诊断。用户要求完成制作时，做至可打开、可看、可追溯的结果。

## 动起来之后

出现衣边拉长、图案跳动、目标软件漏面或反光变化时，读[动态材质与导出回读](references/dynamic.md)。先固定镜头分开查显示、采样、归属与变形。用 `dynamic_plan.py` 锁定输入和区间，`dynamic_check.py` 只读比较。材质边界保留，不能按跨缝色差自动补绘。需修权重时交回绑定工序并重播动作。没有实际目标端实录时，保留未测状态。

## 按实际起点选路径

| 看到什么 | 现在做什么 |
| --- | --- |
| 色块、接缝、贴错或丢图 | 对照灰模、实体材质色、真实底图和实光。先查实际连线、采样层、节点活动图和资源路径。按[回贴与色块排查](references/paint.md)分辨显示、像素、网格和法线 |
| 干净网格或需重新拆分 | 核对可编辑几何、正面、点面序、姿态和变形依赖。从要画通的一笔确定保护范围，按[部位与切缝](references/seams.md)隔离检查、追真实共边再展开 |
| 整模、多个材质或多个来源 | 读[整模制作与脚本](references/model.md)。每款分别冻结来源、分图、定方向、核对面覆盖。共同采样一张图的面合并检查，独立图集允许各用 0–1 |
| 已有 UV 或只需补一处 | 先确认图像与实际取样 UV。保留已确认的图案和 Alpha，按[绘制与补全](references/paint.md)区分新绘、局部修复和原样保留。保留绑定与复杂节点时仅改工作副本上的目标图 |
| 局部试片、验证候选缝 | 读[试片与单图工单](references/tools.md)。核对原面映射和邻件，记录未覆盖区域，不拿单岛试片代表整身 |
| 当前打开的 Blender 窗口 | 由总技能按[总线现场规则](../daps/references/blender.md)协调。用专用接口核对同版对象，确认现场可见与实际显示模式。后台工具只运行在新进程 |

## 制作中的决定

- 继承已有成果，先找最新可信的文件、映射与返修证据。分清技术检查过、已看过和创作者认可的范围。旧模型的面号、贴图和素材授权不能自动移到新模型。
- 角色按 P08 → P09 → P10 接手。未冻结的部位可作小范围试片。若贴图边界横穿大面，先决定连续遮罩是否足够。需要分材质时沿实际曲面插点并更新映射，复核形状与遮挡。禁止用逐面取色模拟整张纹理。
- 岛与模板核准后才绘制。保留生成素材、使用依据和实际投影过程。脚本负责展开、检查与绑定，绘制由获准的绘制工具或创作者完成。按现有任务的预算、素材和工具授权执行。
- 重开独立版本，核实全身、近景、背侧、遮挡处和最低显示尺寸。向总技能交回工程、贴图、版本依据、失败视角、保护区变化和遗留问题。变形与目标端按实际测试另记。直接调用也照此交付。

[可选 Soul 陪练](references/soul.md)仅在当前用户要求或已开启时启用。
