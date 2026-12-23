# Mesh Repair · 网格纠错

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Separate intended boundaries from defects](#scan) · [Limit welding and recheck the surface](#repair)

<a id="scan"></a>

## Separate intended boundaries from defects

**Task** `mesh-check` **Stage** `P08` `P03` `P04` `P06` `P07`

**Procedure** Reveal the inspected object and hide distractions. List one-sided borders, loose edges, edges shared by more than two faces, winding conflicts and anomalous vertices. Trace eye and mouth openings, cuffs and hair cards to expected endpoints. Check degenerate or duplicate faces, inner partitions and self-intersections.

**Check** Use sections, backface culling and normals. Separate close-fitting independent garments from self-penetration. Compare source face IDs with evaluated geometry and list untested areas.

**If it fails** For silhouette overlap, change angle or inspect a section. Preserve openings whose purpose is unclear. Refer new triangles and edge flow to topology review.

**Local files** [repair.md](repair.md) · [mesh_review.py](../scripts/mesh_review.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="repair"></a>

## Limit welding and recheck the surface

**Task** `mesh-fix` **Stage** `P08` `P03` `P04` `P06` `P07`

**Procedure** Work by defect on a separate copy. Merge only confirmed duplicate pairs from the same source. Test a threshold against scene scale and the smallest intentional gap. Isolate both shells before removing excess internal faces, reconnect locally and check normals.

**Check** Compare connected components, boundary loops, corner UVs, key mappings and protected regions. Rotate highlights over boolean openings, folds and thin sheets, then rerun the original scan.

**If it fails** Undo a batch that closes a designed opening, fuses lips or changes another layer. Narrow it to vertex pairs or a local strip.

**Local files** [repair.md](repair.md) · [mesh_review.py](../scripts/mesh_review.py)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-D-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-d-gen-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)
