# Technical Art · 技术美术

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Isolate broken facial shadows and internal outlines](#face) · [Sort bangs, eyebrows, lashes and hair tips](#alpha) · [Keep masks separate from physical parameters](#mask) · [Check that only one variable changed](#same) · [Trace color and normal changes across applications](#engine)

<a id="face"></a>

## Isolate broken facial shadows and internal outlines

**Task** `ta` **Stage** `P10`

**Procedure** Lock the camera, exposure and color transform. On the same clay mesh, compare original normals with smooth directions from a simple face proxy. Limit corner transfer to the forehead, cheeks and eyelids. Exclude the mouth cavity, inner ear and underside of the chin. Test open and closed eyes before restoring full shading.

**Check** Sweep light azimuth and elevation. Look at the nose and cheek boundary, half-closed lids and profile. Test narrower lines only in dark creases and a separate outline-shell depth offset for inner lines. Save each result.

**If it fails** Undo global line thinning if the silhouette breaks. For expression-dependent shadows, restore the original normals and restrict the transfer. Only write vertex colors to a channel the shader defines for the intended purpose.

**Local files** [workflow.md](workflow.md)

**Research records** [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P10-K-PRO-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-pro-01) · [P10-D-PRO-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-d-pro-01) · [P10-D-PRO-02](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-d-pro-02) · [P10-T-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-t-01) · [P14-D-PRO-02](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-pro-02)

<a id="alpha"></a>

## Sort bangs, eyebrows, lashes and hair tips

**Task** `ta` **Stage** `P06`

**Procedure** From one angle, show bangs, brows and lashes, face, then all layers. Use opaque overrides to rule out physical clipping. Compare alpha sorting, cutouts and soft edges on a copy. For visible brows through hair, check for a dedicated region mask.

**Check** Rotate continuously to spot popping. Inspect edges close up, then check shimmer and scalp gaps from a distance. Keep other materials fixed.

**If it fails** If clipping removes fine strands, revert and inspect the alpha distribution. Use a separate mask if a region ID would overwrite roughness or metallic data.

**Local files** [workflow.md](workflow.md)

**Research records** [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P10-K-PRO-02](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-pro-02) · [P10-D-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-d-gen-01) · [P10-T-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-t-01)

<a id="mask"></a>

## Keep masks separate from physical parameters

**Task** `ta` **Stage** `P09`

**Procedure** Record each map’s color space, channels, UV set, shader input and existing consumers. Inspect cloth regions, tension, thickness and patterns as single-channel grayscale. For thin fitted fabric, test one mask, angle-dependent edges and distance attenuation of fine normals.

**Check** Toggle coverage, thickness, view angle and pattern independently. Check weave and highlights nearby, moiré at a distance, then skin color, reflectance and clothing recolors.

**If it fails** Keep geometry for pieces with a real silhouette or independent movement. Restore any original PBR inputs a proposed mask would occupy.

**Local files** [workflow.md](workflow.md)

**Research records** [P10-K-PRO-02](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-pro-02) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P14-D-PRO-02](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-pro-02)

<a id="same"></a>

## Check that only one variable changed

**Task** `ta-check` **Stage** `P10`

**Procedure** Use comparison.md to match source revision, camera, resolution, pose, exposure, environment, materials and output transform. Compare normal changes separately from shader or light changes. Pass real images and settings to ta_check.py.

**Check** Read back dimensions and hashes. Confirm independent captures with only the intended change. Check the reported area and controls, then record the least favorable angle.

**If it fails** If revisions differ, a frame was reused or multiple variables changed, withdraw the causal claim. Restore the last baseline and rerun that pair.

**Local files** [comparison.md](comparison.md) · [ta_check.py](../scripts/ta_check.py)

**Research records** [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P10-K-PRO-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-pro-01) · [P10-T-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-t-01)

<a id="engine"></a>

## Trace color and normal changes across applications

**Task** `ta-check` **Stage** `P14`

**Procedure** Use one pose for the local render, reimport and target. Compare unlit base color and channel views first, then a matched neutral light. Record vertex colors, normal space and masks actually consumed by the shader.

**Check** Compare blinks, side light, transparency order and silhouette. Distinguish unknown channels and missing shaders from measured color shifts.

**If it fails** For target-only issues, check shader bindings and import settings first. Leave untested targets open and verify the target project’s own RGBA assignments.

**Local files** [comparison.md](comparison.md)

**Research records** [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P14-D-PRO-02](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-pro-02) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)
