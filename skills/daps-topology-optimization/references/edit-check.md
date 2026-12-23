# 编辑前后拓扑检查

用在一次挤出、合点、桥接、切分、溶解或局部重铺的前后。先确认当前对象、允许的区域和可回退版本。单纯问原因时只查，不自动修。只有一份网格就先查现状，不推断历史。

**非游戏引擎用途，非必要不用三角面。** 优先让四边面沿主形和活动区连续转向。三角若确实有用，记录部位、维持该结构的理由、改用四边走线的具体代价，以及转面、高光、细分或目标动作的结果。旧资产上的三角要结合表情、UV 与绑定判断。保留四边面母版，避免机械合并或只改成大多边面。

## 编辑过程中直接检查

已有获准操作的 Blender 工具可以按模块导入 [edit_check.py](../scripts/edit_check.py)，把本专项的 scripts 目录加入该进程的 Python 搜索路径。以下片段只读，`obj` 是经过身份核对的原始网格对象。快照保存独立数值，可在同一编辑事务内使用，不改变选区、模式、视图和几何，不会保存工程。

```python
import edit_check

before = edit_check.capture(obj)
current = edit_check.inspect(before)  # 只有当前版本时到这里
# 由原来的执行方完成一次已授权的编辑。
after = edit_check.capture(obj)
report = edit_check.compare(before, after)
```

对象模式取原始多边形，编辑模式直接读当前 BMesh。修改器求值对象会被拒绝。工具不使用渲染器切出的三角。编辑模式的 `edit_iteration` 编号仅为本次快照遍历顺序，不当成保存后的面号。切换对象、更换现场、回退或载入其他版本时重新取样。两版对象必须同名，实际来源和对应部位由调用方确认。

## 两个已保存的工程

在专项目录内执行。先把示例中的文件名和对象名改成工作副本的实际值。默认只向终端输出，另传 `--report 新文件.json` 时仅在已有目录内新建报告，拒绝覆盖。

```powershell
$tool = (Resolve-Path -LiteralPath 'scripts/edit_check.py').Path
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python $tool -- before.blend after.blend --object Hair
```

- 默认 `--role authoring` 用于日常可编辑母版。新增三角时返回 `use_quads_or_document_exception`。用途未定时先保留四边面。
- `--role game-source` 用于已确定要进游戏引擎的源件，复核预算、实际三角方向和动作。仅在核对独立导出副本时用 `--role export-copy`，比较仍列出面数变化，不会将导出需要的三角当成母版违规。角色由操作者指定，工具不根据文件名猜测。
- 若两版有同一套持久顶点标识，可指定 `--id-attribute` 加属性名。模块调用则两次均传 `capture(obj, id_attribute="属性名")`。属性必须为整数点域，单版内无重复，新增顶点使用未占用的新标识。脚本不会代建或修正属性。逐版重排的普通点号不可冒充持久标识。

## 如何读回结果

`before` 与 `after` 列出整件网格的点边面统计、异常数量和每类前 16 项位置。跨版不可照抄异常编号。结构错误先处理，候选问题结合造型与用途复核。

| 输出 | 对应操作 |
| --- | --- |
| `errors` | 零长度边、重边、重复面环、塌缩面、多面共边或绕向冲突。回看哪一次操作引入了问题，按需交给网格纠错专项的 `mesh-check` 做精确定位和高亮。缺边、非法顶点引用或非有限坐标会使本次读取失败，先恢复可靠版本。 |
| `review`、`boundary_edges` | 无面边、面积向量抵消的折面或交叉面需要复查。开放边只计数，发片、衣口和仍要续挤的边都可能有意保留。 |
| `triangles` | `added_faces` 取新版面号，`removed_faces` 取旧版面号，`retained` 为保留数量。按三顶点集合对照，不因改变首角、面顺序或单独反转绕向而判为新三角。 |
| `triangles.basis` | `persistent_ids` 用已确认的标识。没有标识时，仅在两版局部坐标各自唯一且一边包含另一边全部位置时，按位置核对三角覆盖，记作 `unchanged_unique_positions`。这种方法能比较原位续挤或删点，无法证明顶点身份。一侧无三角时可直接判别增减。其余不确定情况标 `unresolved`，仅给最少新增数 `minimum_added`，不能当成零新增。 |
| `missing_dependencies` | 比较 UV 层、形态键、顶点组、修改器和材质槽的名称和数量。改名也会触发复核。发现丢项时先回到工作副本核对，列表为空也需另查权重、UV 坐标、材质指派和驱动。 |

例如将一个四边面切成两个三角，母版记录两个新增三角并提示检查必要性。只增加一个三角化修改器时，母版本身仍是一个四边面。边流不合理时再看[局部试改](operations.md)，改过结构时按需交给[键与绑定对照](keys.md)、[动作复测](pose.md)以及 UV 与纹理专项。保存副本重开后，以新工程重新检查。遇到锁区受损、目标部件漏改、数据丢失或形变恶化时，保留差异记录并返回改前版本。

这项快速检查不覆盖所有极小面、点上断开的面扇、穿插、独立面整体反向、变换、材质效果、权重数值与最终轮廓。需要时继续做完整网格扫描和同姿势目视检查。命令成功只表示读到了结果，`signoff` 始终为空。

## 复测

```powershell
python -I -B -X utf8 scripts/test_edit_check.py
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python scripts/test_edit_check.py
```

[合成测试](../scripts/test_edit_check.py)在普通 Python 下检查新旧三角、缺失依赖和错误分流。在空白后台 Blender 中还会创建内存试片，对照三角化修改器和编辑模式真实切分，退出不保存。
