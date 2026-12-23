# DAPS

**AI 当力工，你负责纠偏和验收。**　[版本 1.0.0](CHANGELOG.md)　·　[微信 / 支付宝赞助](#赞助)　·　[爱发电](https://ifdian.net/a/MTTTsir)

[上手](#第一次使用)　[技能](#按问题找专项)　[效果图](#制作实测)　[知识库](#知识库与制作台)　[授权](#使用范围)

![DAPS · Digital Art Production Pipelines by MTTT.sir。夏菲在同一斜侧机位下的轻度着色、标准材质和渲染特调](assets/showcase/shading.jpg)

**同一个夏菲模型，同一个 Blender 机位。** 从左到右，先看领带的织纹，再看脸颊的明暗，最后看银发边缘和肩甲上的蓝色反光。[看材质与布光对照](#技术美术)

DAPS 是一套让创作者和 AI 协作制作角色的技能与工具。拿一张立绘，可以从角色设定和大形开始。有现成模型，可以保留骨架和贴图做拟合。角色已经能动，只在转头时穿帮，也可以直接从出问题的那一帧开始。

仓库里有 **1 个总 Skill、13 个专项 Skill**，以及配套的 Blender 脚本、Live2D 制作方法、离线知识库和项目制作台。下方的图来自不同项目和制作阶段。示例角色、素体和原始工程不随包提供。

## 第一次使用

1. 在仓库首页选择 **Code → Download ZIP**。解压后打开 [`skills/`](skills/)，将里面的 14 个文件夹一起放进 AI 工具支持的技能目录。升级前保留旧版。
2. 确认 `daps`、`character-modeling` 等目录彼此同级，各自包含 `SKILL.md`。按宿主说明重新加载技能。可以先让 AI 列出本次实际读取的 DAPS 版本和专项。
3. 选一句接近你手头情况的话，把立绘、工程副本或出现问题的截图一起交给它。只想查资料可以直接看[知识库](#知识库与制作台)。

| 手里有什么 | 可以直接这样说 |
| --- | --- |
| 一个想法，没学过建模 | 用 DAPS 帮我做一个半身角色。我想先看脸和发型，帮我列出第一轮要确定的特征和最少要画的图。 |
| 一张正面立绘 | 先把头身、眼线和发际线标出来。侧脸看不准的地方给两种方案，先别做衣服细节。 |
| 一个可用的角色模型 | 保住原来的脸、表情和骨架，按这套设定改比例。先给我同机位的正侧面对照。 |
| 一个要返修的动作 | 人物抬手时领口花纹被拉长了。先定位最严重的一帧，查清是网格、权重还是贴图，别改原件。 |

## 按问题找专项

总技能 [DAPS](skills/daps/SKILL.md) 会根据用途和已有材料选择工序。可以直接点名专项，也可以从下面的例子找到操作步骤。

### 角色设定与建模

[看头部六视图、脸型拟合和手工发束](#从立绘到头部模型)

- **[角色设定图](skills/character-reference/SKILL.md)**　从母图整理多视图、拆件和表情参考，标出看不见的结构。[侧脸和正面为什么对不上](skills/character-reference/references/techniques.md#register)
- **[角色建模](skills/character-modeling/SKILL.md)**　确定相机、比例、轮廓和角色辨识点，确认这一轮该改哪里。[先核头身和衣发大形](skills/character-modeling/references/techniques.md#mass)
- **[接手评估](skills/daps-model-assessment/SKILL.md)**　检查外来模型，比较沿用、局修、重铺和重做的成本。[用关节试姿判断能否保留](skills/daps-model-assessment/references/techniques.md#salvage)
- **[素体拟合](skills/daps-base-mesh-fitting/SKILL.md)**　用现有头身匹配目标脸型、骨段和轮廓，检查颈口与表情。[用同一原头比较拟合方案](skills/daps-base-mesh-fitting/references/techniques.md#face)
- **[手工建模](skills/daps-manual-modeling/SKILL.md)**　从单片起网，挤出、桥接、调截面，制作发束、衣片和道具。[只改耳前这一束](skills/daps-manual-modeling/references/techniques.md#strand)

### 网格与画面

[看网格高亮](#接手生成模型)　·　[看领口返修](#动作中的领口返修)　·　[看材质试光](#技术美术)

- **[拓扑优化](skills/daps-topology-optimization/SKILL.md)**　检查走线、密度和新增三角面，比较改线前后的变形。[固定骨架和姿势测折角](skills/daps-topology-optimization/references/techniques.md#pose)
- **[网格纠错](skills/daps-mesh-repair/SKILL.md)**　高亮退化面、交穿和断边，在副本试修并复扫。[区分设计开口与破洞](skills/daps-mesh-repair/references/techniques.md#scan)
- **[UV 与纹理](skills/daps-uv-texture/SKILL.md)**　切缝、展开、补绘图集，追查错位、接缝和动作中的纹样变形。[分清几何拉伸与图案滑移](skills/daps-uv-texture/references/techniques.md#strain)
- **[TA 技术美术](skills/daps-technical-art/SKILL.md)**　试光、分区着色、烘焙和渲染特调，分别控制脸、眼、头发、衣料与配件。[只变一个条件看效果](skills/daps-technical-art/references/techniques.md#same)

### 绑定与表演

[看两种回望和衣发跟随](#回望与衣发跟随)　·　[看 Live2D 表情](#live2d-表情)

- **[骨骼与蒙皮](skills/daps-rigging/SKILL.md)**　设骨位、轴向、IK 和权重，检查衣袖粘连、肩部塌陷和手腕扭曲。[查跨层权重](skills/daps-rigging/references/techniques.md#layer)
- **[三维动作](skills/daps-animation/SKILL.md)**　设计关键姿势和节奏，迁移动作后核对接触点与落脚。[按臂长迁移手腕目标](skills/daps-animation/references/techniques.md#reach)
- **[衣发跟随](skills/daps-secondary-motion/SKILL.md)**　给长发、袖摆、裙摆和挂件加跟随，查急停回弹和穿插。[侧发钻肩时分层回放](skills/daps-secondary-motion/references/techniques.md#isolate)
- **[Live2D](skills/daps-live2d/SKILL.md)**　独立处理二维分层、遮罩、网格关键形、参数联动与运行包复播。[眨眼时检查中间关键形](skills/daps-live2d/references/techniques.md#rig)

## 制作实测

### 技术美术

**夏菲的衣服有了织纹，嘴线却快看不见了。** 为了找出原因，先固定原灯、相机和着色方式，单独修正嘴周、皮肤纹理和法线。对照下图的嘴角、鼻梁和脸颊，可以看到这一步在换灯之前做了什么。

![夏菲正面近景。左侧为 TA03，右侧在相同灯光下保留嘴线、减轻鼻梁高光和嘴周红晕](assets/showcase/skin.jpg)

再切换正面主光、侧光和逆光，检查眼睛在阴影里是否清楚，发丝与耳机的高光能否分开。

![TA04 同一正面机位下的正面主光、侧光与逆光](assets/showcase/lighting.jpg)

[TA 专项](skills/daps-technical-art/SKILL.md)保留四种做法。**TA01** 用头部试片排查原色、法线和透明层，**TA02** 保留轻度卡通明暗，**TA03** 把皮肤、衣料和金属分开烘焙与着色，**TA04** 继续调肤质、虹膜、银发和布光。这里确认的是 Blender 静帧效果，进引擎和连续动作要另测。

### 从立绘到头部模型

**先画清楚侧面，再决定发束怎么分。** 桐敷沙子的头部参考保留了六个视角。正面看刘海分缝，侧面看眼尾和鬓角的空隙，顶视图看发束从哪里长出来。右边的拆解图把发顶、刘海、侧发和后发分开，方便逐件制作。

![桐敷沙子头部六视图和发型内外层拆解](assets/showcase/reference.jpg)

**有合适的素体，可以保留原来的绑定。** 下图从左到右依次是目标神态、Willa 原头、多视角联合拟合。先看眼裂、嘴角和下颌，再用侧脸、闭眼和低头姿势复查。

![原画、Willa 原型、联合拟合结果三栏同屏对照](assets/showcase/face.png)

这一例比较了四种拟合方法。沿正面下颌轮廓取十个高度测量，下颌轮廓的均方根误差从 **3.29 像素降至 1.13 像素**。模型沿用了原 UV、骨轴和权重。斜侧眼部仍有偏差，这个数字只说明下颌的贴合程度。

**手工建模接着做发型。** 角色建模先定主束走向和遮挡范围，手工建模再调控制网。下图是发型 R9 的侧面、正面和斜侧面。脸型已确认，发型仍在复核。

![手工发型 R9 的三视角实渲，可以比较靠近脸颊的两级鬓角和发饰](assets/showcase/hair.jpg)

<details>
<summary>看鬓角线框与局部返修的取舍</summary>

![R8 与 R9 双侧控制网对照，单独显示两束鬓发](assets/showcase/hair-wire.png)

旧版的长束在眼尾高度突然变窄。把这一段接顺后，侧面 80 个采样点的平均绝对偏差从 5.78 mm 降至 1.46 mm。但另一套覆盖全发型的 92 点检查从 2.87 mm 变成 3.05 mm，额前鼓度和冠部两侧还要再看。

[查清实际改到哪一束](skills/character-modeling/references/techniques.md#hair) · [检查共用截面与扭折](skills/daps-manual-modeling/references/techniques.md#strand-proof)

</details>

### 接手生成模型

**网格高亮以后，先看相交的两层各是什么。** 下图用 Tripo 和混元的两份角色模型做检查。黄色圆环定位到贴图上的问题，隔离相邻面后，黄色线段显示实际交线。腰饰嵌进衣料和本来就要搭接的包边，处理方式不同。

![Tripo 与混元的腰饰和包边，分别展示贴图定位与隔离后的网格交线](assets/showcase/mesh.png)

这条路线先评估可复用的部分，再在副本里修网、复查 UV。可编辑源网格优先保留四边面，非必要不用三角面。目标引擎需要三角化时，在导出副本上做并复测动作。

### 回望与衣发跟随

**同样是回头看一眼，犹豫和果断差在哪？** 在同一份 R06 模型上，先错开头和肩的起动时间，再逐层打开袖摆、长发与后裙的跟随。下图按两段动作的起点对齐，能看到同一时刻的转身进度。

![同一角色的犹豫回望和果断回望并排试播](assets/showcase/motion.png)

<details>
<summary>看全身绑定、肘部改线和长发穿裙排查</summary>

![全身绑定检查界面，左侧显示骨架，右侧比较两种走线下的肘部折角](assets/showcase/rig.png)

- **绑定**　64 根控制骨和对应的变形骨分开。重开后检查 325 帧，同一处肘部改线在垂手时折角减小，屈肘时反而增大。两种姿势都要保留。
- **衣发跟随**　调整后裙方向和活动余量，再逐帧检查。长发与后裙疑似相交的面从最多 376 对降到最多 2 对。继续追查发现，16 个标为裙装的面实际连接着发束。把 32 个点改绑回发梢后，这一组候选归零。

[复查变形](skills/daps-topology-optimization/references/techniques.md#pose) · [分层重放跟随](skills/daps-secondary-motion/references/techniques.md#isolate)

</details>

### 动作中的领口返修

**领口上的紫色细边，怎么一转身就变成了宽带？** 左右都是第 329 帧。看金属扣下方，沿着紫边一直看到腋下。这个案例只调整了 133 个点的蒙皮权重，网格、UV、动作和 12 张贴图都保持原样。

![第 329 帧同一机位的领口。左侧紫边拉宽，右侧调整权重后变细](assets/showcase/collar.jpg)

复播 421 帧，受影响领边的最大拉伸从 **12.393 倍降至 1.879 倍**。调整前的峰值在第 329 帧，调整后在第 328 帧。右手和左袖仍有各自的拉伸、压缩问题。

### Live2D 表情

**单眨、笑闭、合齿笑和张口笑分开做。** 先把眉眼和口腔拆成能独立检查的部件，再沿参数从一个表情走到另一个表情，检查半睁时的睫毛、嘴角、牙齿和舌面。

![Live2D 正面局部试作的六组表情，包括单眨、笑闭与张口](assets/showcase/expression.png)

<details>
<summary>放大看合齿笑与张口露齿</summary>

![两种笑容的口腔、正脸和眉眼对照](assets/showcase/smile.png)

正面五官试作使用 55 件素材和 16 个参数。口腔往返检查取了 101 档开度，比较张开和闭合路径上相同开度的画面。这里展示局部联动和运行回放，完整头肩、面捕及目标软件的交付效果仍需单独验证。

[分层与遮挡](skills/daps-live2d/references/techniques.md#layers) · [参数轨迹](skills/daps-live2d/references/techniques.md#motion) · [运行包回放](skills/daps-live2d/references/techniques.md#runtime)

</details>

## 知识库与制作台

[角色建模知识库](skills/daps/references/library/README.md)覆盖从立项到交付的 16 个阶段。可以按[问题](skills/daps/references/library/00-使用与检索/Q-按问题排查.md)查，也可以沿[单图示例](skills/daps/references/library/07-跨阶段专题/A5-单图示例与跨阶段返修.md)看一次返修会牵连哪些工序。下载后双击 `skills/daps/references/library/打开知识库.html` 就能离线阅读。

![离线知识库首页，按阶段、关键词和专项检索操作卡、参数、测试方案与出处](assets/showcase/library.png)

想试试 **DAPS 怎么选专项**，在仓库根目录用 Python 3.11 或更高版本运行下面两条只读命令。无需启动 Blender。

~~~sh
python -I -B -X utf8 skills/daps/scripts/bus.py kb "领口花纹在抬手时被拉长"
python -I -B -X utf8 skills/daps/scripts/bus.py plan dynamic-uv --stage P09
~~~

第一条会找到 [UV 与纹理的动态检查](skills/daps-uv-texture/references/techniques.md#strain)。第二条列出操作步骤、检查依据和本地工具。遇到别的问题，把引号里的话换掉，再看返回的 `primary.plan`。

<details>
<summary>看另外三条实际查询和离线项目制作台</summary>

| 你说的话 | 总技能找到的做法 |
| --- | --- |
| 只有一张立绘，没有模型 | 角色建模 · [先确定相机与比例](skills/character-modeling/references/techniques.md#camera) |
| 耳前鬓角没改，耳后反而动了 | 角色建模 · [核对真正被修改的发束](skills/character-modeling/references/techniques.md#hair) |
| 转身急停后鬓角甩进脸里 | 衣发跟随 · [分层重放并比较时间轨迹](skills/daps-secondary-motion/references/techniques.md#isolate) |

[离线制作台](skills/daps/references/project.md#使用离线制作台)分别记录制作、专项复核和创作者确认。比如左肘的权重改过，下一次打开工程就知道还要回看袖口屈肘。下图由仓库内的[示例计划](skills/daps/assets/project-plan.example.json)导出。

![DAPS 示例制作台，分开显示左眼、左肘、袖口和披风的任务与待检查项](assets/showcase/board.png)

</details>

## 工具与反馈

- **三维制作**　使用 Blender，本版后台测试用 5.3.1。部分图像处理需要 Pillow。[四个可选辅助项目](skills/daps/references/blender.md)分别获取。安装网格高亮插件时只选单独构建的插件 ZIP。
- **二维制作**　图集和 Live2D 脚本建议使用 Node.js 22.15+。只查知识库用浏览器即可。
- **报告问题**　请在 [Issues](https://github.com/LiarMTTT/DAPS/issues) 附上 DAPS 与专项版本、软件版本、最短复现步骤和对比截图。动作问题请标出帧号、机位和要保留的部位。请勿上传客户原件、账号或凭据。

<details>
<summary>核对版本、检查安装和构建独立 ZIP</summary>

在仓库根目录执行。最后一条只在内存中检查安装包。需要写出文件时，为它追加 `--out` 和仓库外一个尚不存在的目录。

~~~sh
python -I -B -X utf8 skills/daps/scripts/bus.py list
python -I -B -X utf8 skills/daps/scripts/bus.py kb-check
python -I -B -X utf8 tests/check_bundle.py
python -I -B -X utf8 scripts/release.py
~~~

1.0.0 应列出 13 个专项，知识库完整性为 `verified`。基础测试覆盖 14 个 Skill、50 道工序、82 条方法和 162 组工序与阶段的对应关系。主包和 Blender 网格高亮插件独立构建，均不包含本页展示图与收款码。

</details>

## 使用范围

DAPS 自有内容对个人非商业使用全部免费。用这套方案接单、制作付费资产或用于团队商业生产，请先另行办理商业授权。独立适用开放许可的组件、第三方工具和素材遵循各自许可，详见[随附组件与外部资料](THIRD_PARTY_NOTICES.md)。

## 赞助

如果 DAPS 帮你完成了第一个角色，或者少返工了一次，欢迎通过[爱发电](https://ifdian.net/a/MTTTsir)或下方收款码支持后续开发。金额随意，感谢支持。

| 微信 | 支付宝 |
| :---: | :---: |
| [<img src="assets/support/wechat.png" alt="微信赞助 DAPS，点击查看大图" width="232">](assets/support/wechat.png) | [<img src="assets/support/alipay.png" alt="支付宝赞助 DAPS，点击查看大图" width="232">](assets/support/alipay.png) |

点击图片可查看大图。赞助完全自愿，不影响个人使用，也不包含商业授权或付费服务。请勿在 Issues 中公开付款截图或个人信息。

[返回顶部](#daps)
