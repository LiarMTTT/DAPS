# 角色控件路线规范

[English](routes.en.md) · [离线路线图](routes.html) · [角色控件](../SKILL.md)

## 先明确交给谁

选型时先看具体动作和最终接手的人。只问选择时返回一条首选、一条有条件的备选，以及交付前要做的一次试验。若现有绑定已经能做所需动作，优先列保留方案，说明什么缺口才值得换架。只读选型不需要打开模型。

| 要做的内容 | 第一个决定 | 从哪里查 |
| --- | --- | --- |
| 动画短片、角色表演 | 哪些关节要自由摆弧、哪些点必须贴住、谁继续改关键帧 | [四肢与足滚](ik-fk.md) · [身体与头颈](body.md#global) |
| 游戏与过场 | 交付烘焙好的骨动画、运行时控制图或两者 | [跨宿主回读](body.md#handoff) · [扭转与细调](flex.md#twist) |
| 动捕跨体型迁移 | 先对人体关节映射与参考姿，再选接触修正 | [人形和跨软件路线](body.md#route) |
| 直播、虚拟形象 | 明确 VRM 播放器或 VRChat 客户端，定手势、口型、注视与追踪的优先级 | [表情标准与交付](face.md#standards) |
| 面部表演、面捕 | 动作定义、采集系数、目标曲线和角色实形分四层 | [表情驱动](face.md#face-rig) · [口型](face.md#visemes) · [视线](face.md#look-at) |
| 持物、接力、攀爬 | 确定谁带谁、主手和支撑脚、超程时让哪一点 | [手指](hands.md#fingers) · [空间切换](hands.md#space) · [交接](hands.md#props) · [多点](flex.md#multi) |
| 多足、长尾、夸张形变 | 先分步态与长链，再决定用关节、弧段或曲面附着 | [链条与附属](flex.md) |
| 系列生产或接手旧架 | 谁负责重建，旧面板、动作和镜像名称是否仍成立 | [选控与回退](picker.md) · [通道试动](channels.md) |

## 方案按职责组合

- **制作架**　Blender 的 [Rigify](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) 适合保留元骨架后反复生成。[Auto-Rig Pro](https://www.lucky3d.fr/auto-rig-pro/doc/ge_export_doc.html) 可把制作与引擎导出串起来。Maya 的 [mGear](https://mgear4.readthedocs.io/en/master/quickStart.html) 适合组件与选择器复用，[AdvancedSkeleton](https://animationstudios.com.au/help/asBuildRig.html) 适合按身体、面部拟合及重建。先查版本、授权和已有改动的保留方式。
- **原有管线**　[3ds Max 的 CAT 和 Biped](https://help.autodesk.com/view/3DSMAX/2025/ENU/?guid=GUID-8F154028-2349-47BB-934F-C51D038CAF48) 分开对待。多足步态看 CAT，已有 BIP 片段先看 Biped。定制长链和曲面可以直接用 Blender 或 Maya 原生组件。
- **解算与落地**　[HumanIK](https://help.autodesk.com/cloudhelp/2025/ENU/Maya-CharacterAnimation/files/GUID-EDBDA3DB-4715-40EF-9ADF-412F78BFF98E.htm) 优先处理人形重定向与接触。Unreal 端需要程序化调整时，用 [Control Rig](https://dev.epicgames.com/documentation/unreal-engine/control-rig-forwards-solve-and-backwards-solve-in-unreal-engine) 承载控制逻辑，按需要接 [FBIK](https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine)。[VRM](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/expressions.md) 与 [VRChat](https://creators.vrchat.com/avatars/rig-requirements/) 各自验收。
- **面部数据**　[FACS](https://www.paulekman.com/facial-action-coding-system/) 用于描述和审核可见动作。[ARKit](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapes) 提供系数。[MetaHuman Facial Description Standard](https://dev.epicgames.com/documentation/metahuman/mh-standards-docs) 描述目标通道。允许采用其中一层或多层，不要求采集都经过 FACS。以左眨眼为例，先核主体左右，再做通道映射，最后查两侧眼睑和复位。

## 交付一条能执行的路线

按下列字段组织一行或一页。可标未知，避免假定目标软件已经验证。

1. **场景和输入**　给出一帧或一个动作、现有架与宿主版本、允许改变的层和交付平台。
2. **主方案与替代条件**　列核心及选配控件。说明为什么保留或改变原架，制作端、解算端、发布端分别保留什么。
3. **操作者到画面**　指明控件的实际选择路径、局部轴或属性、父空间、求值顺序、受控对象，以及不应改变的对照点。
4. **验收与回退**　原姿 → 正负单输入 → 双侧或多路叠加 → 切换或超程 → 恢复 → 重开或目标端回读。先约定镜头尺度、角差、表面和接触容差。记录未过项与手动回退。
5. **证据**　区分原厂资料、[离线工程连线](workflow.md#maya)、同类架观察、原架实测、临时实验、独立示教、目标端实测及人工审看。已验证的部分可以单独交付。面板可见、输入可动、输出保姿和动画连续分别下结论。

例：双手持物要在引擎临场换手。先沿用现有手 IK，测握点到掌面的偏置和可达性。主手 → 道具 → 副手形成单向链。在交接帧保持世界姿势并核前后帧。若只交离线片段，可改为在原宿主烘焙后重导。实机还要复核插值与真实指尖接触。

## 同一角色交给三个团队

在路线图点“组合”，或点开[双人交接示例](routes.html#mix/acting+prop+game+avatar+capture)。选中多个方向后，共用控件只列一次。条件和验收仍按交付物分开。搜索同时识别整句中的方向和工具别名，结果是选型线索，可以手动增减。

| 谁接手 | 保留什么 | 用什么动作判断 |
| --- | --- | --- |
| 短片动画师 | 分开的两套架、可编辑动作、道具握点和交接事件。先让 B 主手保姿脱离道具，再换道具的驱动者 | 同速过手再松开。检查两手、道具中心、长柄末端、掌指和脚底 |
| 游戏团队 | 固定片段交同步骨动画、根轨迹和道具。运行时交互另交握点和控制权事件 | 引擎回读，换门槛高度、角色比例或握点位置，复核接触、重复跟随和插值 |
| 直播操作者 | 单独的设备通道映射、目标曲线、手势优先级和失跟策略 | 说话、单眼眨、转头和手势叠加。断开输入再恢复，观察哪些通道还有残留 |

DAPS 进入动画或物理时，保留全部原有动骨并全程开启，逐链核对。缺依赖时保留原件，标记受阻的链及原因。以上示例说明交接方法，整段演出与各客户端仍需按项目实测。

## 直接查离线数据

从本专项根目录执行。页面和命令读取同一份内嵌数据，命令不执行网页脚本。加 `--lang en` 看英文。

```sh
python scripts/route.py --list
python scripts/route.py --goal prop
python scripts/route.py --control full
python scripts/route.py --system hik
python scripts/route.py --compare arkit metahuman
python scripts/route.py --find "双人短片，双手交接道具，还要游戏和直播面捕"
python scripts/route.py --combine acting prop game avatar capture
python scripts/route.py --find Picker --json
python scripts/route.py --check
```
