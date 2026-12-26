# 几何只读采集合同

计划区按所有正权重点保护，与拓扑专项一致。微小残留权重可扩大保护范围，须另看实际位移。六价起检查相对邻点的连接度突变，七价起单列高连接提示。当前求值表面全空、面积归零或非有限时写入警告，先排查遮罩、形态键和修改器。未启用键的独立采样仅供定位。

扫描入口另记 `dependencies` 的层、组、变形骨与键驱动路径。传入 `--flow-spec` 后增加 `flow`，用世界坐标单列控制网与分层面数，详见[前后复测](review.md)。

调用 `inspect_mesh(obj, regions=None)`。`obj` 必须是对象模式下的 Blender 网格对象；`regions` 是未来拟动作区域列表，单项为 `{name, vertices:[整数顶点号]}` 或 `{name, group:"顶点组名"}`。默认空列表。函数不切换模式、不设置形态键值、不应用修改器、不保存文件。异常输入抛出 `ValueError`。

返回 JSON 可序列化对象，`schema=daps.assessment.geometry.1`。`object` 是对象名；`base` 与 `evaluated` 各有顶点、边、面、三角化后三角形和面积计数。`base.original_triangle_faces` 与 `base.original_triangle_face_fraction` 专指原始三角多边形，区别于三角化后的计数，另有对象空间包围盒；无法取得求值网格时 `evaluated=null` 并写入 `warnings`。`modifiers` 记录修改器类型，`protection` 提示形态键、动画、修改器、顶点组、UV、颜色属性等需保护的数据。

`regions` 的每项包含 `name, source, vertices, triangles, triangle_fraction, density_ratio, area, flags, vertex_sample, triangle_sample, polygon_sample, bounds`；`source` 为 `future_action`、`shape_key` 或 `hotspot`。`bounds` 和样本索引用于定位，`polygon_sample` 是可在原网格中复选的多边形号。`density_ratio` 是该区三角形每单位面积密度与其余区域之比，面积不足时为 `null`，只作提示。形态键记录还带 `key, key_index, parent_key, vertex_group`；密度热点带边界面积比和三角形锚点；高阶极点带 `maximum_valence`，并可标记 `edge_flow_discontinuity`。`coverage` 按所有区域的顶点及三角形并集计算，重叠不累加。

`shape_keys` 每项记录名称、索引、参照键、顶点组、有效影响顶点数、连通块数、位移阈值、空键状态和独立键形变质量。相对形态键以其 `relative_key` 为参照；绝对形态键以序列前一键为参照。尊重键顶点组权重；无组时使用全顶点位移。有效影响由相对最大位移和物体尺寸阈值筛出，避免浮点微扰。风险码 `empty_or_masked_key`、`key_triangle_collapse_candidate`、`key_normal_flip_candidate`、`local_density_transition`、`slender_triangles`、`high_valence_review` 均为复核提示，不能据此自动判废或自动优化。

已有键和计划区都按实际顶点与几何疑点求交。`intersections` 给出相交的疑点、种类和共同点数，`motion_regions` 从堆叠位置反查受影响的键区及计划动作区。仅表示范围相交，不能证明症状来自布线。`incident_native_triangles` 和 `incident_faces` 是接触该区域的原生三角面及全部原面数量，区别于折算预算。一个点即使没有区内三角，也可能牵动四十个三角面。

按键逐个拆开互不连接的区域。质量提示只标到涉及异常三角的区域，同键带动的其他区域不会连带标记。相对键采滑杆两端、各端到零的中点及范围内的 0.5、1，零值作为参照。绝对键只估算相邻两形之间的中点和端点。每键的 `quality.samples` 列出采样值和原多边形号。相对参照三角面积缩至不足一成、法线夹角超过 90° 都只提示复查，正常旋转也可能触发。未采样位置、组合与回程仍可能出错。

区域密度只计算至少两个顶点在区内的三角，单点驱动的内部三角可能为零。`incident_polygon_sample` 另列接触任一影响点的原面，`suspect_polygon_sample` 列出该键区可疑原面。每组最多展示 24 个原面号，不能直接把样本当成完整改动选区。

局限：质量检查只测单个键相对参照键的形状与顶点组遮罩，不模拟多个键、驱动器或动画全过程；绝对键序列中不同帧的实际插值形状未逐帧评估；求值网格只反映当前依赖图状态。局部细分检测使用小三角形连通片及边界面积对比；平滑渐变、占比很大的高密度区域和特殊布线可能不提示。细长三角形与高极点只是局部定位，不替代既有网格纠错工具。没有口、眼或其他部位的硬编码。
