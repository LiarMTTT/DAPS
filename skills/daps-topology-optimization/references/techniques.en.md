# Retopology · 拓扑优化

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

Start character retopology with [building the full-body cage on the high-resolution surface](rebuild.en.md). Preserve the source, shape and functions. Give the new cage its own vertex order based on anatomy and motion. Apply selection and vertex locks to local edits. Favor quads and avoid unnecessary triangles outside game engines.

[Reduce geometry on the high-resolution surface while preserving detail](#density) · [Route loops around form and motion](#flow) · [Locate the first new triangle or defect](#edit) · [Change one connection in a local trial](#patch) · [Verify shape keys by displacement](#keys) · [Compare folds and sections on one rig](#pose)

<a id="edit"></a>

## Locate the first new triangle or defect

**Task** `topology-check` **Stage** `P08` `P04` `P12`

**Procedure** Save before and after control meshes. With stable vertex correspondence, compare ordered face loops, triangle sets, open edges and non-manifold candidates. Toggle subdivision and triangulation independently to separate source changes, modifier evaluation and display tessellation.

**Check** Compare local face counts, connectivity and existing triangle locations. Check diagonals and protected regions even with unchanged totals. Verify intended openings, normals, UVs and keys.

**If it fails** Without stable mapping, report each state independently. Send duplicate or internal faces to repair. Test worse edge flow on a sample.

**Local files** [edit-check.md](edit-check.md) · [edit_check.py](../scripts/edit_check.py) · [flow-check.md](flow-check.md) · [joint-check.md](joint-check.md) · [flow_check.py](../scripts/flow_check.py) · [joint_check.py](../scripts/joint_check.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="flow"></a>

## Route loops around form and motion

**Task** `topology-plan` **Stage** `P03` `P04` `P07`

**Procedure** Mark outlines, folds and contacts on the high-resolution surface. Snap quad strips to it. Loop around eyes and lips. Connect shoulder and chest to armpit and back, pelvis to thigh, wrists and ankles to hands, feet and digits. Leave room for stretch and compression at elbows and knees. Reduce density on gentle spans. Match clothing to underlying motion only where fitted.

**Check** Follow major loops through every reused patch. Check welded common edges, direction and spacing across continuous skin. Revisit annotations and neighbors for face shape, density, highlights and trial bends at midrange and extremes. Restore shape keys after full-body cage approval. For local repairs, protect existing keys, anchors and boundaries.

**If it fails** Isolate the intended layer before projecting again. Shift poles and redirects away from pinches on folds and silhouette peaks. Limit trial findings to the area tested.

**Local files** [rebuild.md](rebuild.md) · [body-flow.md](body-flow.md) · [flow-check.md](flow-check.md) · [joint-check.md](joint-check.md) · [flow_check.py](../scripts/flow_check.py) · [joint_check.py](../scripts/joint_check.py)

**Research records** [P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01)

<a id="density"></a>

## Reduce geometry on the high-resolution surface while preserving detail

**Task** `topology-plan` **Stage** `P08` `P14`

**Procedure** Preserve the high-resolution source and build a lean cage directly on its surface. Cover the entire character by default. Respect explicit local boundaries. Allocate density to primary loops and motion. Keep contours, contacts and moving folds in geometry. Reproject or bake fine relief for the target. Handle export-only budgets on an output copy.

**Check** Track original defects, adjacent strips and previously even regions separately. Inspect density transitions, slivers, clustered poles and single-edge joint kinks. Add support where bending requires it. Then check total and exterior budgets. Match cameras across the source, raw cage and subdivision preview. Inspect sections, details, seams and trial bends. Restore shape keys after full-body cage approval, then verify deformation and output.

**If it fails** If the budget is missed, coverage is partial or details are lost, redistribute density on the source and revisit how each detail is carried. Protect functional layers and interfaces. List pending transfers.

**Local files** [rebuild.md](rebuild.md) · [rebuild-check.md](rebuild-check.md) · [rebuild_check.py](../scripts/rebuild_check.py) · [body-flow.md](body-flow.md) · [flow-check.md](flow-check.md) · [joint-check.md](joint-check.md) · [flow_check.py](../scripts/flow_check.py) · [joint_check.py](../scripts/joint_check.py)

**Research records** [P00-K-PRO-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-pro-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-D-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-01) · [P14-D-GEN-02](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-02) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="patch"></a>

## Change one connection in a local trial

**Task** `topology-trial` **Stage** `P08` `P04` `P07` `P14`

**Procedure** Fix boundaries and protected vertices. Keep an unchanged copy and alter one internal diagonal or strip. For vertex additions or removal record explicit correspondence and corners. Compare on the same rig in the same pose.

**Check** Reopen and inspect borders, neighboring normals, UV seams and working keys. Attribute correction helps interpolate. Check the actual grid and bake.

**If it fails** Revert for moved locks, folding, drifting patterns or lost keys. Test geometry separately from weights.

**Local files** [operations.md](operations.md) · [patch.md](patch.md) · [optimize.py](../scripts/optimize.py)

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
