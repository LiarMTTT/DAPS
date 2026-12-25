# 拟合计划与后台建样

此入口只对无头身体建样。命令和计划均须选 `body`，缺项或冲突即停止。不要提交脸部控制量。已有实物头部时分别按[头部](identity.md)或[身体](stature.md)操作，不能通过删除头部绕过保护。

## 输入与登记

使用有权处理的本地 `.blend`。只在独立的 Blender 后台进程读取，不接管已打开的应用。运行前按工作区约定把测试根、临时目录、Blender 配置和缓存指向本批次。关掉自动执行和在线访问。不要装载不可信脚本。所有输出都用新的目录，原件放在输出目录之外。

将原包引用的散装图像按 Blender 图像数据块的文件名放在本批次源文件旁，先核对压缩包条目和字节摘要。内嵌图像按打包原字节核对。使用原材质图，不从文件名猜替代底色。建样目标应直接选择最终目录，避免移动后断开相对路径。图像依赖多义或分块贴图未适配时先登记。普通实图交接时保留源文件与其依赖的相对目录。

当前建样器针对米制、+Z 向上、角色左为 +X、正面朝 −Y、双侧已存在的无头静置 T 姿。网格与骨架对象需单位变换，身体由一个有效的 Armature 驱动。接受无形态键或独立的 Basis 相对键。另有整体变换、镜像或细分尚未处理、外部目标、非线性驱动、顶点组遮罩或相对键链时，先在授权范围内整理中性副本，再重新登记。不能为通过检查而对原件应用修改器。

从源码根运行。以下 PowerShell 以当前进程已设置 `BLENDER_BIN`、`DAPS_TEST_ROOT` 为前提。`source.blend` 与对象名换为实际输入。生成阶段的 `--out` 是新目录，父目录已存在。

```powershell
$fit = 'skills/daps-base-mesh-fitting/scripts/fit_blender.py'
$bus = 'skills/daps/scripts/bus.py'
$bg = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1')
$inputFile = Join-Path $env:DAPS_TEST_ROOT 'source.blend'
$reg = Join-Path $env:DAPS_TEST_ROOT 'registration'
$out = Join-Path $env:DAPS_TEST_ROOT 'trial-01'
& $env:BLENDER_BIN @bg -P $fit -- inspect --source $inputFile
& $env:BLENDER_BIN @bg -P $fit -- inspect --source $inputFile --object Body --rig Armature --out $reg
```

第一次读库内名称。第二次写 `inventory.json` 和 `draft.plan.json`。草稿只建议名称能唯一匹配的骨点，歧义、身高和头身比留空。核对骨轴、方向、实际围度和源件授权。把草稿另存为 `plan.json`，填入设定，去掉所有必要字段的空值。不要自动选择购买项、控制键或动作约束。

## 文件内容

顶层 `schema` 固定为 `daps.fit.plan.1`，并设 `"fit_target": "body"`。`source_sha256` 来自整份文件，`object`、`rig` 使用对象名。`landmarks` 是语义到真实骨名的逐一对应，以骨头端作为关节中心。必填 `pelvis spine chest neck head` 和 `shoulder elbow wrist hip knee ankle toe` 各带 `.L`、`.R`。可增加左右手指的各节骨点。不要把同一骨重复分配给不同关节。

- `allow_keys` 仅列这次可调的原件键名。原件有键但本次不动时可为空列表。`Basis` 不作为输入键。`keys` 设定同时落在作者的滑块范围和 0–1 内。关闭隐藏颈部、切肢、穿衣减面等会改变有效表面的键。
- `head_profile` 省略或固定为 `neutral`。只控制验证进程内的头高和颈部量具，不将量具保存到身体工程。用户自备头模走[分件接头或共边焊接](socket.md)。`neck_seed` 可指定已复核的颈口起点，整圈需是上部跨中线的闭环，至少八点，朝角色左侧绕行。种子只负责定位。
- `muted_links` 仅兼容空列表。不得改动作者约束、编辑骨轴或权重。记录原静置矩阵、父子层级、约束与骨架修改器摘要。循环依赖的样本另测顺播和跳帧，见[关节试动](motion.md)。
- `companion_color` 可指定作者另发的配套底图。填写同目录 PNG 文件名 `file`、`sha256`、材质槽名 `slot`、原 UV 层名 `uv`。只接入已核对且空置的底色输入，保留原节点、法线贴图和分面。禁止用近似文件覆盖已有材质。
- `neck_share` 选择各试姿由颈骨承担的旋转比例，0–1。可用 `left right up down combined`，默认 0.32。其余由头骨承担。分摊只影响重开试动，不在母版烘焙动作。分摊值须对当前绑定实测。
- `variants` 是 1–24 个样本。`id` 首字符为大写字母，后续可用大写字母、数字和下划线，最长 12 位。`A/B/C` 同时存在时须保持相同身高、头身比、骨心目标，身体坐标必须有实际差别。前三个样本可见，其余可从大纲视图的显示器开关独立查看。单样本建议用 `U` 或 `B`。

单项示范只用于解释参数，不能代替角色设定。先从只有身高、头身比和原始键的计划做一次重开，再以实测结果填写局部目标。

```json
{
  "id": "U", "height_cm": 170, "heads": 7.4,
  "keys": {},
  "targets_cm": {"hip_z": 91, "knee_z": 52, "wrist_x": 64},
  "cage": {"seat": [1.04, 1.03], "waist": [0.94, 0.98]}
}
```

`height_cm` 为平足地面至颅顶，40–300 厘米。`heads` 为身高除以头高，范围 4–11。内部量具暂将平均接缝放在颅顶下 0.90 个头高，保留源件颈口的相对高低。输入范围是脚本的试验限制，不是人体标准。

| 参数 | 量法和作用 |
| --- | --- |
| `targets_cm` | `ankle_z knee_z hip_z shoulder_z` 为两侧骨头端平均距地高度。`hip_x shoulder_x elbow_x wrist_x` 为左右骨心间距的一半。厘米制。仅作静置网格和骨心投影对照，`projected_static` 不驱动试动。无局部目标时使用 `object_uniform`，只整体缩放。相邻关节按分段单调三次插值，超出可用跨度或左右对调时报错 |
| `cage` | 在髋肩跨度上布置 3 × 3 × 7 线性控制笼。`lower seat waist ribs upper` 各是左右宽、前后深两个倍率，范围 0.80–1.22。首尾层与外部保护点锁定。按遮罩渐变，不保证某条截线刚好达到相同百分比 |
| `face` | 身体方案不设五官参数。旧样例中的非空设置不得带入新方案。内部颈口量具不算角色头部或脸型验收 |

## 创建与交回

```powershell
$plan = Join-Path $reg 'plan.json'
& $env:BLENDER_BIN @bg -P $fit -- build --fit-target body --source $inputFile --plan $plan --out $out
& $env:BLENDER_BIN @bg -P $fit -- verify --fit-target body --source $inputFile --out $out
python -B $bus handback "$out/report.json" --fit-target body --source $inputFile --candidate "$out/candidate.blend"
```

逐条检查退出码，失败时停止相关交接。重测原样本只运行 `verify`，已有证据须一致。改参数时保留原计划，新目录建样。使用同一 Blender 版本重开，跨版本差异需另存复核。手工编辑过候选后，旧报告失效。

`plan.json`、`source.json`、`landmarks.json`、`measurements.json`、`reopen.json` 与 `candidate.blend` 由 `report.json` 关联。项目回执传入项目内相对路径 `report/source/candidate`。交回只验证文件与检查记录的一致性。材质依赖按源件旁的原图摘要复核。几何结论来自独立重开，后续见[复核范围](review.md)。

保留建样时生成的 `scope.build.json`。报告中的 `fit_scope` 必须来自本轮实际建样与重开，包含目标、实际工具和版本、源件与候选摘要、颈口及锁区核对。旧报告只能追溯，不能人工补字段当成新回执。
