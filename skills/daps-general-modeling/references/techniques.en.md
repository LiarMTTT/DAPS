# General Modeling · 通用建模

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Build from the main forms](#block) · [Rebuild a cut](#cut) · [Check the silhouette](#form-proof)

<a id="block"></a>

## Build the object from its main forms

**Task** `mesh` **Stage** `P02` `P03` `P04` `P05` `P06` `P07`

**Procedure** Match dimensions and views. Block out the volume, establish the profile and thickness, then extrude, bridge, inset or bevel. Use symmetry or instances for repeated parts. For a shared job keep the agreed interfaces fixed.

**Check** Check the silhouette in a second view, measure mating edges, wall thickness and clearance, and test moving parts at both limits.

**If it fails** Return to the last valid section. Correct scale or profile before adding segments. Keep compatible neighboring parts unchanged.

**Local files** [form.md](form.md) · [mesh_guard.py](../scripts/mesh_guard.py)

**Research records** [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P02-D-PRO-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-d-pro-01) · [P02-T-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-t-01)

<a id="cut"></a>

## Repair local geometry after cuts

**Task** `mesh` **Stage** `P08`

**Procedure** Keep cutters unapplied and retain the cage. Compare on copies. Reconnect short edges and thin slivers around the opening. Run narrow support loops along highlights. Identify which parts of designed cavities should actually close.

**Check** Inspect neighboring normals, poles, sections and shading. Toggle subdivision for pinches. Compare source and evaluated polygons separately.

**If it fails** Replace pinching diagonals with hand-built connecting strips. Restore the pre-cut state if keys, interfaces or locks change.

**Local files** [failures.md](failures.md) · [mesh_guard.py](../scripts/mesh_guard.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="form-proof"></a>

## Compare silhouettes and gaps at one scale

**Task** `shape-review` **Stage** `P02` `P03` `P04` `P05` `P06` `P07`

**Procedure** Lock orthographic scale, axes and origin. Trace target outlines and negative space against adjacent layers. Pick local landmarks on the actual part. Record widest and narrowest points, tangent changes and uncovered areas.

**Check** Rule out occlusion from the far side or rear oblique. Compare matched images and sections. Report worst locations separately from averages.

**If it fails** Register again when pose, framing or object identity differ. Keep only reproducible differences and leave visual approval to the artist.

**Local files** [shape-review.md](shape-review.md) · [shape_review.py](../scripts/shape_review.py)

**Research records** [P01-K-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-gen-01) · [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01)
