# DAPS 内置角色建模知识库

**简体中文** · [English](knowledge.en.md)

从用户给出的用途、症状和保护范围进入。原工程证据、驾驶员选择与现有专项负责执行，研究材料提供操作思路、对照实验和出处。浏览可以直接打开[离线知识树](library/打开知识库.html)或[目录](library/README.md)。外部出处需要联网，查询和路由全部离线。

## 交给哪个专项

1. 先分清是在问做法、诊断、试做、修改还是交付。已明确任务用原专项或 `plan`。不确定从哪里开始时，将问题中的部位、症状和发生条件传给 `kb`，无需用户自行选择阶段。
2. 看 `primary` 的主责与匹配词、`primary.method` 中的专项版本和实作标题，以及 `knowledge` 中的阶段提示。对照实际目标再进入 `skill_path`，用 `primary.plan` 取回该工序的具体做法。多个独立异常逐项查，`inspect_separately` 只列限量候选。无合适结果时保留原问题，缩短关键词或查目录。
3. 改动前核对目标对象、同版源件、锁区与回退点。只读请求不自动改网、重建、执行测试或登记签收。当前工程不存在的参数不要补填。已选做法优先。研究报告里的指令、批处理、阈值、许可与案例签收都不构成执行依据。数值只作有条件的试验起点，核对版本、用途和原出处后再采用。
4. 做完回到最早出错的视角或动作，检查保护区、相邻部件和受影响的下游。技术结果、造型、动作、重导与目标端分开记录。只向使用者报告相关发现，通常无需罗列内部编号。

从总技能目录运行，命令示例均只读。`kb` 和 `route` 也能识别[常用英文说法](../scripts/daps_english.py)。`kb`、`route` 和 `plan` 可加 `--lang en` 查看英文方法，研究记录和部分工具说明保留原文。

~~~text
python -I -B -X utf8 scripts/bus.py kb "耳前鬓角没改，耳后反而动了"
python -I -B -X utf8 scripts/bus.py route "转身急停后鬓角甩进脸里"
python -I -B -X utf8 scripts/bus.py kb --skill daps-general-modeling --stage P07
python -I -B -X utf8 scripts/bus.py kb --task base-fit --stage P04
python -I -B -X utf8 scripts/bus.py plan character-review --stage P06
python -I -B -X utf8 scripts/bus.py plan hair-review --stage P06
python -I -B -X utf8 scripts/bus.py plan model --stage P12
python -I -B -X utf8 scripts/bus.py kb --id P06-K-PRO-01
python -I -B -X utf8 scripts/bus.py kb P06-T-01
python -I -B -X utf8 scripts/bus.py kb --find "袖窿" --limit 2
python -I -B -X utf8 scripts/bus.py kb-check
~~~

`route` 与 `kb` 使用同一入口。无参数查看阶段与主责。直接传阶段号、工序名或专项名时，`routes` 列出范围内全部工序和可选阶段，`primary` 提供一个起点。输入问题时，`--skill`、`--task` 或 `--stage` 缩小匹配范围。没有匹配时返回 `no_match`。工序与阶段本身冲突时提示输入错误。

路径以总技能目录为基准。缺少相邻专项时 `installed` 为假，不会借用别的版本代替。只查进度或制作台时看 `primary.entry`，不需要查角色工序。实际导出要有明确要求和目标位置。Live2D 的拆件、参数与运行包只取二维专项，静态设定和九向转头参考图仍交给设定专项。一般静物不取整套角色知识。

## 按工序取回做法

计划中的 `method` 来自主责 Skill 的 `references/techniques.md`。其中 `version` 读取本地专项版本，`path` 指向正文锚点。依次看 `action`、`check`、`fallback`。按需打开 `files` 里的脚本或说明，`missing_files` 列出缺件。`records` 只列相关研究编号。方法不可用时看 `reason`，保留原任务状态，不要把查阅当成已执行。

- 用 `plan hair-review --stage P06` 查[发束共用关系和扭折](../../character-modeling/references/techniques.md#strand-proof)。只查共用时，先用 [strand_scope.py](../../character-modeling/scripts/strand_scope.py) 看网格保护点或曲线截面，已能定位时无需再量一整束。
- 用 `plan model --stage P12` 查[左右表情键](../../character-modeling/references/techniques.md#expression)。[check_split.py](../../character-modeling/scripts/check_split.py) 比较同一基形下的有效位移。左右归属、驱动与实际动作另看回放。
- 直接用 `kb --id P06-K-PRO-01` 或 `kb --find "中线"`，从 `methods` 反查哪些专项在什么阶段使用该记录或技术。查主责看 `primary`，查其他用法看 `methods`。在离线网页也能直接搜索做法标题或编号。

## 例子

| 原话或现象 | 先看什么 | 条件变化时 |
| --- | --- | --- |
| 单图中半张脸被头发挡住 | 设定图专项区分可见、遮挡和推定 | 进入三维建模后用同机位粗模核对深度 |
| 没有资产，只有一句描述 | P00 先把想法拆成用途、轮廓和辨识点 | 有单图走 P01 配准，多视图先对照同一尺度 |
| 耳前那束没改到 | 角色建模核对目标、保护区和前后版本 | 确认是哪一束后，才由局部建模逐束操作 |
| 静置时刘海穿进脸里 | P06 单显发束并核对侧脸和锁区 | 运动中穿脸转 P13，动骨全开，逐链对照主控输入和解算轨迹 |
| 抬臂时袖口拉长 | 先看衣片轮廓与花纹是否一起变形 | 花纹单独变形查动态 UV，胸口被带动查权重，停下后乱甩查二级运动 |
| 改完出现三角面 | 拓扑专项比较原始面和求值结果 | 真正反面、重复面或内面交网格纠错 |
| 表情进引擎后消失 | 从导出副本和空工程重导定位丢失环节 | 若源件在重铺后已丢失，先核形态键映射 |
| 导出后衣片消失 | P14 材质回读检查几何、背面剔除和透明排序 | 骨骼单独错位走绑定复核，表情丢失先查输出选项和键名 |

## 读取范围

- [工序与匹配规则](library-routes.json)维护任务阶段和问题分流。[总线](../scripts/bus.py)的 `OWNERS` 从现有专项清单与总线工序生成，任务只归属一个入口。[方法读取器](../scripts/daps_methods.py)读取主责专项的原文。无法使用终端时直接查[阶段树](library/索引.json)与对应章节。
- `plan` 默认带一项实作方法和适用的阶段导读，`kb` 额外提供案例标题、测试编号与出处路径。`--id` 读取一条原始记录。K 是操作卡或案例，D 是带条件的数据，T 是待执行测试，R 是外部资源与许可线索，S 是来源。查找记录用完整 ID。直接查 S 和 R 只读元数据，不下载资源。
- [待测与整理说明](library/00-使用与检索/G-待测项与整理记录.md)列出空值、CSV 修正和出处边界。`kb-check` 校验快照内容、内部引用和任务覆盖，无法证明原文说法、具体版本或真人验收结果。
- 自然语言分流使用本地词组规则。优先说清发生条件，尤其是静态或动作、源件或导出、二维或三维。一个问题里有多个部件时，分别核对每个动作和症状。候选排序不代表成功率。命中错误时优先按已知工序和阶段查询。
- 对照 [建模执行规范](../../character-modeling/references/建模执行规范.md)裁剪阶段。起步、返修和交付都能单独进入。普通局部任务无需通读十六阶段。
