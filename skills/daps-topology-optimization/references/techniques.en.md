# Retopology · 拓扑优化

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Locate the first new triangle or defect](#edit) · [Plan loops around moving boundaries](#flow) · [Separate cage density from export budget](#density) · [Change one connection at a time](#patch) · [Verify shape keys by displacement](#keys) · [Compare folds and sections on one rig](#pose)

<a id="edit"></a>

## Locate the first new triangle or defect

**Task** `topology-check` **Stage** `P08` `P04` `P12`

**Procedure** Save before and after control meshes. With stable vertex correspondence, compare ordered face loops, triangle sets, open edges and non-manifold candidates. Toggle subdivision and triangulation independently to separate source changes, modifier evaluation and display tessellation.

**Check** Compare local face counts, connectivity and existing triangle locations. Check diagonals and protected regions even with unchanged totals. Verify intended openings, normals, UVs and keys.

**If it fails** Without stable mapping, report each state independently. Send duplicate or internal faces to repair. Test worse edge flow on a sample.

**Local files** [edit-check.md](edit-check.md) · [edit_check.py](../scripts/edit_check.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="flow"></a>

## Plan loops around moving boundaries

**Task** `topology-plan` **Stage** `P03` `P04` `P07`

**Procedure** Follow eyelid and mouth opening paths. Preserve arc length on stretched shoulders, elbows and knees. Reduce bands gradually on the compressed side. Match clothing to underlying motion only where fitted. Move poles and redirects away from folds, eye corners and silhouette peaks.

**Check** Walk the boundary. Verify counts, orientation, anchors, seams and key influence. Name the action each new loop should improve.

**If it fails** Keep the mesh without a clear gain. Agree on transfer and reset comparison before changing vertex order in active areas.

**Local files** [operations.md](operations.md)

**Research records** [P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01)

<a id="density"></a>

## Separate cage density from export budget

**Task** `topology-plan` **Stage** `P08` `P14`

**Procedure** Recover the cage before subdivision. Map silhouette, joints, keys, UV boundaries and density reduction zones. Try one loop strip in a low-curvature, low-motion region. Store export triangulation and diagonals separately.

**Check** Use identical framing for silhouette and highlights at near and far distances. Recount real export faces and materials, replay deformation and compare bones, keys and normals.

**If it fails** Restore any area that loses shape or a key. Remove invisible duplicate layers first or create a separate export branch.

**Local files** [operations.md](operations.md)

**Research records** [P00-K-PRO-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-pro-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-D-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-01) · [P14-D-GEN-02](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-02) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="patch"></a>

## Change one connection at a time

**Task** `topology-trial` **Stage** `P08` `P04` `P07` `P14`

**Procedure** Fix boundaries and protected vertices. Keep an unchanged copy and alter one internal diagonal or strip. For vertex additions or removal record explicit correspondence and corners. Compare on the same rig in the same pose.

**Check** Reopen and inspect borders, neighboring normals, UV seams and working keys. Attribute correction helps interpolate. Check the actual grid and bake.

**If it fails** Revert for moved locks, folding, drifting patterns or lost keys. Test geometry separately from weights.

**Local files** [patch.md](patch.md) · [optimize.py](../scripts/optimize.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="keys"></a>

## Verify shape keys by displacement

**Task** `key-compare` **Stage** `P12` `P08` `P14`

**Procedure** For matching topology, check order and semantic anchors. Compare each key relative to its basis. For different meshes sample displacements through explicit surface correspondence, inspect weights and both seam sides, and list unmapped points.

**Check** Compare zero, half, unilateral, bilateral, mouth opening and smile combinations. Report per-point and worst residuals with protected areas separate.

**If it fails** Keep unmapped points unknown. For concentrated eyelid or lip errors, check cross-layer projection and remap on the same surface while retaining source keys.

**Local files** [keys.md](keys.md) · [key_compare.py](../scripts/key_compare.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-D-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-d-pro-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P12-T-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-t-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01)

<a id="pose"></a>

## Compare folds and sections on one rig

**Task** `pose-compare` **Stage** `P11` `P04` `P08` `P13`

**Procedure** Keep action, local space, point and face correspondence and sampling times identical. Compare edge ratios, sections and fold angles on both sides of each joint. Retain frames just before and after the first failure.

**Check** Check loading, middle bend, extreme and reset. Locate peak deviations to catch a problem displaced to the next ring.

**If it fails** If both collapse, check pivots and weights. If only the candidate fails, undo that connection while preserving approved regions.

**Local files** [pose.md](pose.md) · [pose_compare.py](../scripts/pose_compare.py)

**Research records** [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)
