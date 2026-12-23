# UV & Textures · UV 与纹理

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Locate a seam by layer](#localize) · [Compare two cuts on one island](#seam) · [Set padding at the final sampling size](#unwrap) · [Align patterns to existing edges](#draw) · [Repair only faulty pixels and necessary dilation](#patch) · [Verify atlas and bake inputs on reopen](#verify) · [Review a repair from the same camera](#preview) · [Separate geometry stretch from pattern drift](#strain) · [Separate missing geometry, culling and alpha order](#readback)

<a id="localize"></a>

## Locate a seam by layer

**Task** `diagnose` **Stage** `P09` `P10`

**Procedure** At the same point switch between checker, unlit color, neutral gray showing normals and final material. Inspect corresponding corners up close and sampling at viewing distance.

**Check** Broken checks point to geometry or UVs. Wrong color points to assignment or dilation. A ridge only in grazing light calls for vertex normals, tangents and bake diagonals.

**If it fails** Change one variable. If every pass shows a geometry fault, return to the source mesh before repainting.

**Local files** [seams.md](seams.md) · [tools.md](tools.md)

**Research records** [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="seam"></a>

## Compare two cuts on one island

**Task** `trial` **Stage** `P09`

**Procedure** On a copy save seams, original UVs, pins and selection. Compare a concealed cut on an inner arm, hairline, nape or garment joint with a shorter cut at the same scale.

**Check** Compare checker angles, area change, patterns crossing seams and visible length. Confirm island limits and restore all attributes on rollback.

**If it fails** Keep the old island or split only the high-curvature segment if fewer seams distort the face or hands.

**Local files** [seams.md](seams.md) · [uv_workflow.py](../scripts/uv_workflow.py)

**Research records** [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="unwrap"></a>

## Set padding at the final sampling size

**Task** `unwrap` **Stage** `P09`

**Procedure** Choose the sampled UV layer. Mark hard edges, seams and sides requiring independent bakes. Reserve unique space for asymmetry. Divide the target pixel gap by width for U and height for V. Verify whether the packer expects a one-sided or total gap.

**Check** Measure closest borders in the saved atlas and inspect mip levels. Compare face, hand and torso texel density. Find flips and unapproved overlap.

**If it fails** Repack affected islands with adequate sampling space and edge dilation. Recalculate gaps for every resolution.

**Local files** [seams.md](seams.md) · [uv_workflow.py](../scripts/uv_workflow.py)

**Research records** [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P09-D-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-d-gen-01) · [P09-D-GEN-02](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-d-gen-02) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="draw"></a>

## Align patterns to existing edges

**Task** `paint` **Stage** `P09` `P10`

**Procedure** Mark trim and hair direction. Straighten chains only on islands approved for rearrangement. Align them to straight color or ink columns. Separate asymmetric AO and repeated motifs as needed.

**Check** Inspect grazing close-ups and distant thumbnails for stepping, alignment and fringes. Sample both sides in a consistent direction and check transparent edge colors.

**If it fails** If straightening distorts a large area, restore the island and draw the line instead. Test support loops only with mesh-edit permission.

**Local files** [paint.md](paint.md) · [paint_set.py](../scripts/paint_set.py)

**Research records** [P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="patch"></a>

## Repair only faulty pixels and necessary dilation

**Task** `repair` **Stage** `P09` `P10`

**Procedure** Use the source and matching UV coverage to isolate the design, bleed and protected pixels. Correct orientation across the seam and paint the repair on a new layer.

**Check** Compare channels, unaffected pixels, original alpha, nearby islands and downsampled results. Verify image references.

**If it fails** Restore the original immediately on protected changes. For motion-only seams inspect dynamic UVs. For light-only artifacts inspect normals.

**Local files** [paint.md](paint.md) · [texture_job.py](../scripts/texture_job.py)

**Research records** [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01)

<a id="verify"></a>

## Verify atlas and bake inputs on reopen

**Task** `verify` **Stage** `P09` `P14`

**Procedure** Open the saved copy independently. Check slots, UV names, coverage, dimensions, color spaces, paths and actual pixels. Lock diagonals on an independent low-poly tangent bake copy. Retain the editable mesh.

**Check** Compare relief under identical light on low mesh, bake copy and reimport. Test channel orientation with a known sample before flipping any channel.

**If it fails** Repair missing paths and bindings first. Re-bake only areas affected by mismatched tangents, diagonals or cage.

**Local files** [tools.md](tools.md) · [model_io.py](../scripts/model_io.py)

**Research records** [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="preview"></a>

## Review a repair from the same camera

**Task** `preview` **Stage** `P09` `P10`

**Procedure** Lock camera, exposure, view transform and lighting. Save original, candidate base color and material preview. Check normals, hems, hair alpha and cross-seam patterns at an angle.

**Check** Review sampling and sharpness close up, then patches, strands and flicker at the final distance. Record unlit and rendered views separately.

**If it fails** Restore comparison conditions if they changed. If the preview passes but delivery fails, inspect actual references and saved files.

**Local files** [tools.md](tools.md)

**Research records** [P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P10-T-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-t-01)

<a id="strain"></a>

## Separate geometry stretch from pattern drift

**Task** `dynamic-uv` **Stage** `P09` `P13` `P08` `P07`

**Procedure** Fix topology, UV layer, action and sample times. Track the same triangles or corners. Compare edge length ratios and area changes against rest. Sample equal distances from the seam in matching physical directions.

**Check** Inspect cuff silhouette, checker and pattern together. If geometry and pattern stretch together, check weights first. If checks hold but colors split, inspect the seam. List blank and degenerate samples separately.

**If it fails** Restore comparable mapping after order or diagonal changes. Preserve material boundaries and expose joint errors before considering color smoothing.

**Local files** [dynamic.md](dynamic.md) · [dynamic_plan.py](../scripts/dynamic_plan.py) · [dynamic_check.py](../scripts/dynamic_check.py)

**Research records** [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="readback"></a>

## Separate missing geometry, culling and alpha order

**Task** `material-readback` **Stage** `P14` `P09` `P10`

**Procedure** Reimport the same file into an empty project and compare with the target. Verify object and face presence before testing opaque unlit, single-sided and original transparent materials. Check base color, data maps and channel bindings.

**Check** Record visibility and slots for source, reimport and destination separately. Inspect color management, skinning, overlapping layers on turns, normals and the actual target shader.

**If it fails** Check export selection for absent geometry. Verify curve export support and inspect sections after conversion on a copy. For disappearing backs inspect winding and culling. If opaque works, route transparency to TA. Preserve source and materials.

**Local files** [dynamic.md](dynamic.md) · [model.md](model.md)

**Research records** [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)
