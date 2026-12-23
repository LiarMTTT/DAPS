# Blender 精确选区与人工接管

0.2.0 用于找到一段连续、有方向的真实网格边。先核对模型、工作副本、允许的面和保护面。是否采用、切缝、改网、展开和保存分别由创作者决定。此工具只给候选，侧栏里可以明确操作 Blender 的原生选择。

## 在工作副本上操作

从包含 `skills` 文件夹的仓库根目录运行下面的命令。使用完整包时，从解压所得 `skills` 文件夹的上一级运行。将 `blender` 换成本机可执行文件，`work.blend` 换成已确认的独立副本。启动前先把临时目录、Blender 用户目录、缓存和测试根指向当前工作批次。日常操作可以沿用已启动的本次独立窗口。无需安装插件或连接服务。

```powershell
blender --factory-startup --disable-autoexec --offline-mode work.blend --python skills/daps/scripts/daps_blender/pick_panel.py
```

1. 打开三维视口，按 N 进入 **DAPS**。选择一个可见、单用户、无父级和变形依赖的静态网格。保留 UV、材质、原有缝和钉点。共享数据、负缩放、修改器、形态键、绑定或动画会使基础网格与显示结果难以对应，此时保留原件，另查适合的编辑流程。
2. 在编辑模式选允许的面，Tab 回到物体模式，点击 **读所选面为范围**。需要锁区时再选保护面，Tab 返回并读为锁区。两组面应分开。重新登记范围会清空旧锁区，继续前核对面数。只有两侧都在范围内的普通共边才可选。
3. 在单一三维视口里关掉局部视图和裁剪框。点 **逐边点选**，按希望的方向依次左键点每条边的中段，一边一点，回车结束。每次 2 至 256 条。半径按视口像素计，默认 5。太挤时先放大或换角。不要靠加大半径跨过缺口。
4. 薄荷色线是范围，红线是保护区，黄色是候选，绿色是起点，粉色是终点。数字给出取点顺序。辅助线能穿透表面，遮挡以重新投射的结果为准。**旋转到能看清全段的斜面**，点 **换角后复核当前视图**。视线至少相差 5°，仅缩放、平移、翻滚或从正背面观察不足以独立复核。
5. 看过两面、层次和走向后，可点 **仅选中候选边**。它只替换该物体的选择与选边模式。留在物体模式、现场未变时可 **撤回选择**，恢复原有点、边、面选择和选择模式。要自己继续改，用 Tab 进入编辑模式接管，此后使用原生编辑与撤销，旧按钮不会覆盖新选择。

**人工改选**　取点时按 Esc、右键或切出当前窗口可取消。也可按 **暂停并接管**。原请求立即失效。在编辑模式按边选择所需路径，Tab 返回，填入起点顶点号，点 **按起点读取手选边**，再核斜面。顶点号采用 Blender 从 0 起的索引。也可以重新逐边点选。手选仍会核对可见面和边号。跨层、分叉、锁区、闭环、漏边和方向不明都要复选。

**换版或失联**　保存、另存、开文件、撤销或重做都会清空本次计划。换对象、改网、改位置、改 UV、换可见对象、隐藏面或改选择后，重新核对影响范围。重名、同路径或撤回到相同外形都不能恢复旧操作权。外部连接失效或事务忙时停止交接，按[实例和事务约定](blender.md)读回现场。独立侧栏没有网络连接，也不替其他进程维护写入锁。

## 带入和交回取点请求

```powershell
python -B skills/daps/scripts/bus.py plan pick
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python skills/daps/scripts/daps_blender/pick_cli.py -- --source work.blend --object "Mesh"
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python skills/daps/scripts/daps_blender/pick_cli.py -- --source work.blend --request request.json --out review.json
python -B skills/daps/scripts/bus.py handback review.json --source work.blend
blender --factory-startup --disable-autoexec --offline-mode work.blend --python skills/daps/scripts/daps_blender/pick_panel.py -- --daps-request request.json
```

只运行所需的命令。省去 `--object` 和 `--request` 可以先看对象名。后台命令从空白进程只读打开副本，输出路径必须是新 JSON 文件。带入请求时工作副本的活动物体须与请求相同。完整包从 `skills/daps-general-modeling/scripts/uv_mesh.py` 读取共用模块。请保留同级专项位置。

| `daps.pick.request.1` 字段 | 如何取得 |
| --- | --- |
| `schema`、`source_sha256`、`object`、`token` | 协议名、实际工作副本的文件散列、对象全名、该副本的网格令牌。后三项先由 `--object` 核对 |
| `scope`、`locked` | 此版允许面和锁区面索引数组，均不得重复。禁止直接沿用另一版面号 |
| `views` | 1 或 2 个视图。正交框包括世界坐标 `center`、角度 `yaw` 与 `pitch`、世界宽度 `width`、像素尺寸 `size`、完整深度 `depth`。原生捕获可用 `camera` 产生的矩阵记录，须与同版网格令牌一致 |
| `stroke`、`radius` | 第一视图中以左上为原点的归一化坐标对数组，右下为 `[1,1]`。点选半径为 0.25 至 64 像素 |

预置请求只载入第一视图。在复核页手动改选后可复制草稿，点击 **从剪贴板读取网页草稿**。只在点击该按钮时读取文字，只接受预置请求中取点序列的替换。副本、机位、半径或保护条件不一致会停下。重投以后仍须在原生视口换角核对。未加载预置请求时直接在 Blender 标注。

## 怎么读复核结果

- `reselect` 保留原点序和每个点的命中层，列出需重选的位置和原因。沿同一视线有多层候选、深度间距过小或两条边同样接近时，先换角重新点选或缩小已确认的范围。
- `needs_second_view` 已得到有向开链，还需换角。`needs_visual_review` 两面通过了几何核对，等待创作者看片。三种状态都没有切缝授权或签收。
- `daps.pick.review.1` 是保存副本的只读回执。总线核对文件散列、封装摘要和证据一致性，不能据此远程选中。`observe` 可用 `kind=selection`，在 `input.report` 放入内层报告，可附当前 `input.current` 复核现场身份。摘要只能发现内容变化，不能证明提交者身份。

**取证边界**　正交和透视都从屏幕坐标反算射线，记录目标网格的命中层、法线与面号。沿边做首层深度检查，额外检查同一网格投影三角形与边相交的区间，重新投射作验证。其他物体用场景首命中检查，穿越相机平面的三角形及其他物体的极细遮挡仍受采样限制。点选结果还需通过 `seams.inspect` 和顶点周围的连通检查。只支持逐条相连的普通共边，暂不自动补线、生成闭环或推断衣层。R06 两款裙褶已在独立副本实测，耳根、口腔内壁和带骨架变形的角色需要另测。
