# Mesh Assessment · 网格体评估

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Compare total repair and rebuild costs](#budget) · [Assess mesh structure and deformation](#accept) · [Test shape preservation at one joint](#salvage)

<a id="budget"></a>

## Compare total repair and rebuild costs

**Task** `assess` **Stage** `P00`

**Procedure** List ready, incomplete and uncertain parts by head, body, clothes and hair. For each route record shape differences, reuse conditions, maps, keys, binding and target tests that would need repeating.

**Check** Use one camera and action. Include hidden pieces and approved expressions that would need rebuilding. Treat reported hours as context for a new estimate.

**If it fails** When evidence is thin, name the smallest test most likely to settle the decision. Save reusable parts and list uncertainties.

**Local files** [intake.md](intake.md) · [decision.py](../scripts/decision.py)

**Research records** [P00-K-PRO-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-pro-01) · [P04-D-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-pro-01) · [P06-D-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-d-pro-01)

<a id="accept"></a>

## Assess mesh structure and deformation

**Task** `assess` **Stage** `P02`

**Procedure** Inspect the selection, part or whole mesh for face counts and types, density, boundaries and connectivity. Compare the base mesh and evaluated result for edge flow at bends and clearance between parts. On a character, check webbing between fingers, underarms, hair roots and collars. Inspect hidden backs and clearance. Separate fused parts, wrong shapes and texture errors.

**Check** Inspect silhouettes and seams at matching scale on static objects. Test moving parts through the target pose and back to rest. Use a weighted copy if available and reserve temporary rotations for blockouts. Estimate head-body interfaces, face types and UV rearrangement from the actual automatic split.

**If it fails** Limit retopology recommendations to fused parts. If the major shapes remain wrong, compare keeping proportions as reference, partial rebuilding and a full restart.

**Local files** [intake.md](intake.md) · [geometry.md](geometry.md) · [assess.py](../scripts/assess.py)

**Research records** [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P02-K-PRO-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-pro-01) · [P02-D-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-d-gen-01) · [P02-T-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-t-01) · [P09-D-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-d-pro-01)

<a id="salvage"></a>

## Test shape preservation at one joint

**Task** `assess` **Stage** `P08`

**Procedure** Distinguish the cage, evaluated surface and export triangles. Map active regions, boundaries and transferable anchors for each shape key. Compare the worst bend with a smooth control area.

**Check** Use one sample for diagnosis and cost. For a whole-body rebuild compare matching source issues, neighbors and smooth controls. Check welds, flow through joins, abrupt merges and trial bends on both sides. Verify final weights and key mapping after cage approval. Replay onset, intermediate bends, extremes, combinations and reset on each side. Locate the first and worst creases.

**If it fails** Stop once cost differences are clear. If mapping fails, exceeds scope or loses an essential expression, return to the editable source and propose keeping or replacing the part.

**Local files** [geometry.md](geometry.md) · [assess.py](../scripts/assess.py) · [review.md](review.md) · [review.py](../scripts/review.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01)
