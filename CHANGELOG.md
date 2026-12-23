# 版本记录

## DAPS v1.0.0

这是 DAPS 独立仓库的首个完整版本。总版本从 0.9.0 进位至 1.0.0。各 Skill 和 Blender 插件独立编号。

- 支持从想法、单图、多视图、局部模型、标准素体或完整角色开始。角色建模负责大形与返修目标，手工建模处理局部几何，拟合与拓扑按需要接入。
- 内置离线知识库和按问题查询的入口。16 个阶段涵盖立项、造型、衣发、拓扑、纹理、材质、绑定、表情、动作、优化、导出与交付复查。
- 50 道工序对应 82 条做法。77 条关联角色研究资料，5 条来自独立的 Live2D 流程。可以按记录编号反查实际使用方法。
- 增加 Blender 发束共享范围和左右表情键重组的只读检查。精确选区工具从同级手工建模专项读取网格模块。
- 知识库的 3 项工程参数保留待测状态。对资源、阈值和使用条件需依据实际项目复核。工具检查结果不代替创作者和目标端验收。

| Skill | 版本 | 重点 |
| --- | --- | --- |
| [DAPS 总技能](skills/daps/references/techniques.md) | 1.0.0 | 按症状分派任务，按变更范围选复测，查询可见专项版本与实作方法。 |
| [角色建模](skills/character-modeling/references/techniques.md) | 1.0.0 | 覆盖从无资产起步到重导交付的 16 阶段，新增左右表情键组合检查。 |
| [角色设定图](skills/character-reference/references/techniques.md) | 0.2.0 | 区分可见、遮挡和推定区域，按相机和尺度复核多视图冲突。 |
| [手工建模](skills/daps-manual-modeling/references/techniques.md) | 0.4.0 | 按部位选起网和接面方法，新增发束连通域、保护点和共用截面检查。 |
| [素体拟合](skills/daps-base-mesh-fitting/references/techniques.md) | 0.3.0 | 先判同构和复用条件，再分开处理骨段、软组织、头颈接口与身份偏差。 |
| [TA 技术美术](skills/daps-technical-art/references/techniques.md) | 0.2.0 | 分开排查脸部碎影、内描边、透明叠层和色差，保持单项对照。 |
| [拓扑检查与优化](skills/daps-topology-optimization/references/techniques.md) | 0.2.0 | 区分源网、求值和导出三角面，按局部走线、键位移和同姿截面复测。 |
| [网格纠错](skills/daps-mesh-repair/references/techniques.md) | 0.2.0 | 辨别设计开口、孤立边与实际坏面，限制误焊范围。 |
| [UV 与纹理](skills/daps-uv-texture/references/techniques.md) | 0.2.0 | 分层查缝、比较切法与留白，区分几何伸缩、纹样滑移及导出缺面。 |
| [骨骼与蒙皮](skills/daps-rigging/references/techniques.md) | 0.2.0 | 区分关节轴心、串层权重与体积损失，核对导出骨和影响数。 |
| [三维角色动作](skills/daps-animation/references/techniques.md) | 0.2.0 | 用接触事件对齐姿势、重定向与回放，比较时间和落点。 |
| [衣发跟随](skills/daps-secondary-motion/references/techniques.md) | 0.2.0 | 分层重放主动作与跟随，定位甩动、碰撞和求解顺序。 |
| [模型接手评估](skills/daps-model-assessment/references/techniques.md) | 0.1.1 | 补充修复成本、外来模型的灰模试姿与关节样片判据。 |
| [Live2D](skills/daps-live2d/references/techniques.md) | 0.1.1 | 独立整理拆件、关键形、参数轨迹与回放，保留原二维流程。 |

可选 Blender 网格高亮插件沿用 0.1.0。
