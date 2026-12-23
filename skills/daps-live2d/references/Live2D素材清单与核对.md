# Live2D 素材清单与核对

先读[制作与验收规范](Live2D素材集制作与验收规范.md)。本页用 Node.js 22.15 的本地命令，从部件追到模型、动作和复测材料。以含 SKILL.md 的目录为起点。所有素材路径相对素材根目录，使用 / 分隔，禁止链接、盘符和向上跳转。工具只读文件，结果写到标准输出。正式制作先确认完整标准集。

## 从旧工程起步

```sh
node scripts/check-assets.mjs --project sample --revision r1 --objects local-data/objects.json --json
node scripts/check-assets.mjs --project sample --revision r1 --objects local-data/objects.json --print-manifest
node scripts/check-assets.mjs --project sample --manifest inventory.json --cap character --strict --json
```

1. 第一条回顾已有工程。默认输入为 assets/model.json、export/runtime/model.psd2live.json、export/runtime/model.model3.json，可用 --assets、--mapping、--model 改名。缺对象记录时省去 --objects，此时遮罩未知。检查[适配器](../scripts/live2d-inventory.mjs)按源层名称与 drawable 的关联，特别复查侧别是角色侧还是画面侧。重名或无映射应先解决。
2. 第二条输出可编辑清单。将输出另存 UTF-8 的 inventory.json。首次导入只列现存部件。按设计预先补齐应有表、补绘和指定动作，冻结本版计划。后续不可用重新扫描结果覆盖应有表。缺源 PNG 导致导入中断时，用上一版清单对照当前目录定位。没有旧工程时按下表手填。
3. 第三条正式核对。character 指由相邻的 character-reference 维护的角色目录。独立安装时可省略 --cap 检查现有部件和运行文件，缺标准确认上下文时 --strict 不会放行。将工作单 assetReview.standardVersion 填入 standardVersion，工具会重读实际确认状态。省略 --cap 只作回顾。先读报告取得版本指纹，再向 checks 登记实际留证并复查。源件、绑定或导出变更后重新取证，不能只刷新指纹。
4. 在组表查 expected 应有、present 有效源件、mapped 已登记网格、visible 指定姿势已交记录、art 人工意见记录、missing 缺件、untested 未测、stale 过期和 failed 退回。各栏可以重叠。按 problems.item 找 items 里的来源层、网格、动作和 issues，按 evidence 查实测文件和意见。运行引用问题另见 runtime 和[引用比较工具](../scripts/check-live2d.mjs)。

## 可编辑清单

| 位置 | 字段与规则 |
| --- | --- |
| 根 | format 固定为 live2d-assets/1。revision 为本轮版本字符串，standardVersion 为标准集版本。model 指向 .model3.json。canvas.width、height 是原稿像素尺寸。 |
| 计划 | requiredIds 是稳定实例编号数组，requiredGroups 为编号到部位的对照。删掉实物或整行也能查缺。未列组的缺件归 unassigned。每版同时记录变更原因、工时、返修次数和上版位置。 |
| inputs | 每条含 file、sha256。纳入实际使用的源稿、布局、映射、对象导出与部件。摘要按文件原始字节计算，使用小写 SHA-256。 |
| items | 每件保留 id、name、group、side、sourceLayer、sourceVersion、file、sha256、rect、meshes、poses。来源版本默认沿用 revision。编号跟随实例，不因同像素合并左右。side 用 left、right、center、unknown，同一项目统一侧别。rect 用原稿左上原点的 left、top、width、height。 |
| 用途 | disposition 为 use 新用、reuse 复用或 retired 未采用。替换款共用 variantGroup，仅一件可 active 为 true。隐藏款仍需留证。underlayIds 列出移开本件后应露出的补绘实例。另记安装点、可动范围、接缝、参考图号、历史版本和实际取用部位。 |
| meshes | 一个实例可对应多个网格。每条含唯一 id、父级 parent、绘制顺序 order、驱动名数组 drivers、遮罩网格编号数组 masks。无父级或顺序不详填 null。空遮罩数组表示已知无，null 表示未知。工具查错侧、悬空及循环，具体曲面、参数和遮挡效果仍须实播核对。 |
| poses | 每件需复测的姿势名数组，如 ["左眼单眨","视线右极值","回正"]。一件多网格对每个网格逐姿登记。切换款先激活对应款，留存切换前后画面。 |
| checks | 空数组表示尚未取证。每条记录 kind、revision、hash、file、sha256、reviewer、note、result。result 为 pass 或 fail。记录文件附工具版本、操作、参数、同姿独显与合成、最差帧和回程。一个检查只留一条当前结果，历史另存。 |

### 每项证据的指纹

- 部件可见用 visible，另填 itemId、meshId、pose。人工意见用 art-review，另填 itemId。两种都使用报告相应 items 行的 hash，包含源层、直接遮罩与补绘依赖。局部改件优先复测直接受影响项。共用工程输入或运行包改变时整版重新核实。
- 整体证据使用报告根 hash。分别交 native-reopen 原生重开、editor-open 官方打开、editor-edit 实改关键形、editor-reopen 另存关闭重开、editor-export 再导出、playback 测试副本实播、clean-playback 正式候选无标记实播。不同阶段分别核对证据内容。只有原生记录时官方验证仍为未测。
- 提交一项的字段示例见下。替换全部占位内容。记录真实性、软件界面、动作是否真的可见和驾驶员意见由复核人逐份核对，程序只验证文件及版本对应。

```json
{"kind":"visible","itemId":"iris_L","meshId":"iris_L_1","pose":"左眼单眨","revision":"待填","hash":"该件报告指纹","file":"evidence/blink.md","sha256":"该文件摘要","reviewer":"待填","note":"填写实测参数、最差帧、画面和复查位置","result":"待测"}
```

## 结果与返修

普通模式遇结构错误、缺失、错侧、失效或退回返回非零。--strict 还拦截未测、未知遮罩、无动作和未挂接。ok 表示无已发现的硬错误，complete 表示本表无已发现缺口。submitted 只表示记录匹配，driverAccepted 始终为 false。程序不能发现从未登记的设计要求、伪造截图、画风偏移或错误的动作意图。

遮挡露白先看 underlayIds 和原位，回源件补绘。错侧和错序回绑定。指定姿势不见先对照驱动与遮罩，再查宿主输入。改形回标准和源层复核。每次保留原版，修正后复现同一动作并回正。按批推进，禁止跳过标准确认。

PNG 检查覆盖非交错 8 位灰度、RGB、灰度加透明度及 RGBA，按实际像素报告透明度与边界。限制为单边 16384、2400 万像素、64 MiB。索引色、tRNS、其他位深或超限需另行核实，保留原稿。
