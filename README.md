# DAPS

**Digital Art Production Pipelines by MTTT.sir**　·　v1.0.0

[微信 / 支付宝赞助](#赞助)　·　[爱发电](https://ifdian.net/a/MTTTsir)

拿一张立绘做角色，先看头身和轮廓。已有素体，就从比例和接口开始。角色做完了却在抬手、眨眼或转身时穿帮，可以只查出问题的那一步。

DAPS 把这些工作分给一个总技能和 13 个专项。你决定造型和取舍，AI 根据现有材料安排工序，工具负责量测，最终效果由你验收。

[第一次使用](#第一次使用)　[按问题找专项](#按问题找专项)　[角色知识库](skills/daps/references/library/README.md)　[各项版本](CHANGELOG.md)　[外部工具与图标](THIRD_PARTY_NOTICES.md)

## 第一次使用

1. 在仓库首页点 **Code → Download ZIP**，解压后打开 `skills/`。里面有 `daps` 总技能和 13 个专项。只想看知识库可以直接跳到第 3 步。
2. 把这 14 个目录一起放进所用 AI 工具的技能目录，保持同级。检查能否找到 `skills/daps/SKILL.md` 和 `skills/character-modeling/SKILL.md`。升级前请保留旧版本。
3. 只查做法时，双击 `skills/daps/references/library/打开知识库.html`，按部位、症状或专项搜索。GitHub 网页上可以先看 [Markdown 目录](skills/daps/references/library/README.md)。
4. 交给支持本地 Skill 的 AI 时，按宿主的说明加载这些同级目录。告诉它手上有什么、只查还是要改、哪些部位已确认。需要改工程时先留可回退副本。

> 我只有一张立绘，没有模型。先帮我看头肩比例和侧脸轮廓，把图里看不清、需要我决定的地方圈出来。

> 只修耳前这一束。先查它跟耳后有没有共用曲线或截面，别动脸和已经确认的头发。

> 原地站着没问题，转身急停时马尾会穿进肩膀。先分清是绑定还是跟随的问题。

## 按问题找专项

| 你的情况 | 从这里开始 |
| --- | --- |
| 没有模型，只有想法、立绘或多视图 | [角色建模](skills/character-modeling/SKILL.md)确定大形和辨识点，[角色设定图](skills/character-reference/SKILL.md)整理参考和被遮挡的部分 |
| 拿到外来模型，或手上有合用的素体 | [模型评估](skills/daps-model-assessment/SKILL.md)判断哪些部分值得保留，[素体拟合](skills/daps-base-mesh-fitting/SKILL.md)处理比例、脸型和接口 |
| 需要做头发、衣装、鞋履或重铺局部 | [手工建模](skills/daps-manual-modeling/SKILL.md)执行局部操作，[拓扑检查](skills/daps-topology-optimization/SKILL.md)看走线和变形，[网格纠错](skills/daps-mesh-repair/SKILL.md)区分设计开口和坏面 |
| 纹样拉长，或者闭眼时上眼皮发黑 | [UV 与纹理](skills/daps-uv-texture/SKILL.md)查贴图和动态拉伸，[TA 技术美术](skills/daps-technical-art/SKILL.md)分开看法线、光影与透明层 |
| 抬臂、转身或急停后穿帮 | 从[骨骼与蒙皮](skills/daps-rigging/SKILL.md)、[主动作](skills/daps-animation/SKILL.md)和[衣发跟随](skills/daps-secondary-motion/SKILL.md)逐层复播 |
| 二维角色拆件、眨眼、口型或播放异常 | [Live2D](skills/daps-live2d/SKILL.md)独立处理二维流程 |
| 接手项目、查进度或复查改动 | [总技能](skills/daps/SKILL.md)和[项目记录](skills/daps/references/project.md) |

## 本地试用

安装 Python 3.11 或更新版本后，在包含 `skills` 文件夹的目录运行。以下命令只查本地材料，不启动 Blender、修改工程或联网。

~~~text
python -I -B -X utf8 skills/daps/scripts/bus.py list
python -I -B -X utf8 skills/daps/scripts/bus.py kb-check
python -I -B -X utf8 skills/daps/scripts/bus.py kb "已有素体要做一个不同的腰臀比例，脸型别动"
python -I -B -X utf8 skills/daps/scripts/bus.py plan base-fit --stage P04
~~~

在查询结果中先看 `primary.skill` 和 `primary.method`。计划中的 `method` 给出做法、复查点、失败后的处理和本地工具。完整安装应显示总版本 1.0.0、13 个相邻专项，`kb-check` 返回 `integrity` 为 `verified`。

## 需要哪些软件

- 查阅离线知识库只需要浏览器。访问站外出处时才需要联网。
- 需要本地三维工具时使用 Blender。本版的后台检查使用 Blender 5.3.1。部分 UV 和图像处理功能另需 Pillow。个人工作流可以从已有模型开始，包中没有现成角色、素体、贴图或模型服务额度。
- 单独的 **`DAPS-Mesh-Highlight-0.1.0.zip`** 用于 Blender 网格高亮。需要它时按插件 ZIP 安装，保留其独立版本。完整 Skill 包不安装进 Blender 插件列表。
- 图集与 Live2D 的脚本建议使用 Node.js 22.15+。实际动作与渲染效果需在目标软件中验证。四项可选 [Blender 辅助项目](skills/daps/references/blender.md)独立获取。

## 复核与反馈

反馈时请附上 DAPS 版本、专项名、使用的软件版本、最短复现步骤、实际表现和期待结果。能用简单试片说明问题时，优先使用试片。请不要把未公开角色、账号信息或原始工程贴进公开讨论。

维护者可在仓库根目录运行 `python -I -B -X utf8 tests/check_bundle.py` 核对专项与知识路由。运行 `python -I -B -X utf8 scripts/release.py` 会在内存中复核两个安装包。加 `--out` 和仓库外的新目录才会写入文件。

## 使用范围

DAPS 自有内容对个人非商业使用全部免费。用这套方案接单、制作付费资产或用于团队商业生产，请先另行办理商业授权。独立适用开放许可的组件、第三方工具和素材遵循各自许可，详见[随附组件与外部资料](THIRD_PARTY_NOTICES.md)。

## 赞助

如果 DAPS 帮你完成了第一个角色，或者少返工了一次，欢迎通过[爱发电](https://ifdian.net/a/MTTTsir)或下方收款码支持后续开发。金额随意，感谢支持。

| 微信 | 支付宝 |
| :---: | :---: |
| [<img src="assets/support/wechat.png" alt="微信赞助 DAPS，点击查看大图" width="232">](assets/support/wechat.png) | [<img src="assets/support/alipay.png" alt="支付宝赞助 DAPS，点击查看大图" width="232">](assets/support/alipay.png) |

点击图片可查看大图。赞助完全自愿，不影响个人使用，也不包含商业授权或付费服务。请勿在 Issues 中公开付款截图或个人信息。

[返回顶部](#daps)
