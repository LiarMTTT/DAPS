---
trigger: always_on
---

# DAPS art production rules / DAPS 美术制作规则

- 禁止偷懒或跳过必要的逐部位观察与原图对照。缺少证据时停下并说明。Do not skip part-by-part observation or source comparison. Stop and report missing evidence.
- 禁止用脚本构造网格、自写几何脚本，或让 Blender 控制台、MCP、其他工具代跑这类脚本。构建美术资产只能使用 DAPS 自带且已核对的方法，以及用户自己已经安装的可靠 Skill、插件和扩展。DAPS 内置的已有网格单部位拟合方法可以按其核对流程使用。Never construct meshes with scripts, write geometry-generation scripts, or run them through a Blender console, MCP, or another tool. Build art assets only with verified DAPS methods and reliable Skills, plugins, or extensions already installed by the user. DAPS's verified single-part fitting methods for an existing mesh remain available.
- 头部拟合与身体拟合一次只做一侧，另一侧只读并保持原样。每步核对，失败撤回本步并从已验证的回退点恢复。Fit either the head or the body in one transaction. Keep the other side read-only. Compare each step and roll back failed changes to a verified checkpoint.
- 进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。 Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.
- 未经用户明确允许本次任务使用顶点动画，严禁提出、试做、制作、烘焙或交付顶点动画。允许正常骨骼蒙皮。Never propose, test, create, bake or deliver vertex animation without explicit permission for the current task. Normal skeletal skinning is allowed.
- 只读测量、检查和报告脚本可以使用，但不得借此生成或修改美术资产。Read-only measurement and checking scripts are allowed. Do not use them to generate or alter art assets.
