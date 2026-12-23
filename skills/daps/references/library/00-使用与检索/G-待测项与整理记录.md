[知识库首页](../README.md)　/　使用与检索

# 待测项与整理记录

> 本页记录原报告的数据整理。内置版供各专项查阅，三项工程参数仍待本地实测。

## 三项待本地测量

- [P00-D-GEN-03](../01-设计与造型/P00-立项与验收.md#p00-d-gen-03)　Local_SFW_NSFW_BaseMeshes　vertex_count_and_order_match　Execute probe_basemesh.py locally; never guess offline

- [P04-D-GEN-03](../02-头脸与身体/P04-身体与关节.md#p04-d-gen-03)　Local_SFW_NSFW_Interfaces　neck_wrist_ankle_edge_counts　Measure exact open/section loop counts on local SFW and NSFW base meshes

- [P14-D-PRO-02](../06-输出与维护/P14-优化、导出与回读.md#p14-d-pro-02)　Local_Target_Engine_Shader　vertex_color_rgba_assignment　Verify target project TA shader vertex color channel assignment before final export

## 数据处理

- 原文为公开分享页的报告可见文本。网页控件、登录信息与会话数据不入库。原公式另存为 TeX。阅读版合并了引文组件产生的断行，并将三处公式改排为纯文本。
- tests.csv 中 P08-T-01 的判据列含四个未转义的英文逗号，P11-T-01 的操作列含 Scale=(1,1,1)。按原意重新包裹两列，保持字段内容和顺序，原始行保存在导入方的原文中。
- 其余四个结构化代码块按 UTF-8 原样保存。数据目录中的 README.md 由报告第四部分的说明恢复。外部资源只记录入口。
- 173 个记录 ID 唯一，所有 source_ids 均可定位至 53 条来源记录。检查范围是内部引用和文件结构，未逐项验证外部链接、软件版本、许可、技术说法或测试结果。
- 阶段导读、问题索引和交叉链接为本地整理。报告内的硬性数值、经验规则及案例仍保留原文语境，不作为已确认的工程标准。

## 追溯

角色建模全流程生产体系与 Blender Skill 知识数据交付报告（P00–P15）

Gemini 研究报告 · 内置阅读版。原始报告在导入方另存。

原文 UTF-8 文件 SHA-256　ddff56b157ee7e21f4ab1d9cffda9f50e93bdf01dbdde0b1d020fd782a4b5403

[公式](../原始资料/公式.tex)　[数据说明](../数据/README.md)
