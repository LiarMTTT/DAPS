# Live2D · 二维角色制作

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Identify the 2D starting point](#receive) · [Reconstruct occlusion](#layers) · [Inspect intermediate keyforms](#rig) · [Trace parameter playback](#motion) · [Follow package references to real playback](#runtime)

<a id="receive"></a>

## Identify the 2D starting point

**Task** `live2d` **Stage** `2D`

**Procedure** Align revisions of source art, separated layers, project and runtime package. Select static targets, layering, parameters, motion or player checks. Keep the original canvas and left/right convention.

**Check** For existing projects reproduce the pose first. Static references establish occlusion and missing fills.

**If it fails** Limit review to readable layers when revisions cannot be matched. Keep frozen work read-only.

**Local files** [Live2D素材清单与核对.md](Live2D素材清单与核对.md) · [check-assets.mjs](../scripts/check-assets.mjs)

<a id="layers"></a>

## Reconstruct occlusion

**Task** `live2d-layers` **Stage** `2D`

**Procedure** Composite transparent parts at their original positions. Disable bangs, eyelids and face masks one at a time. Check skin, sclera and hair bases revealed by a turn. Follow layers.md and pack-layers.mjs for canvas and order.

**Check** Compare neutral, closed eyes and turns. Inspect inner corners, double outlines, alpha gaps and color breaks.

**If it fails** Correct alignment and masks first. Repaint only missing content on the affected layer. Keep all other cutouts and originals.

**Local files** [layers.md](layers.md) · [pack-layers.mjs](../scripts/pack-layers.mjs)

<a id="rig"></a>

## Inspect intermediate keyforms

**Task** `live2d-rig` **Stage** `2D`

**Procedure** Lock ranges, vertex order and protected regions. Sample between adjacent keyforms. Test blinking, mouth and turns separately, then combine half-closed eyes with a three-quarter view. Check displacement with rig.mjs.

**Check** Find mid-transition triangle flips, mask shifts, uneven eye closure and reset errors. Inspect the whole interval even if both ends look correct.

**If it fails** Isolate the failing interval, restore locked points and edit the local keyform. Keep the existing 2D deformation mesh.

**Local files** [rig.md](rig.md) · [rig.mjs](../scripts/rig.mjs)

<a id="motion"></a>

## Trace parameter playback

**Task** `live2d-motion` **Stage** `2D`

**Procedure** Follow motion.md for parameter names, timing and neutral requirements. Separate action, expression and automatic blinking. Use motion.mjs to inspect samples and loop joins.

**Check** Inspect first, last, intermediate and first post-loop values. Record any expression meant to persist at the end.

**If it fails** If layers work alone but fail together, check parameter override order before touching artwork.

**Local files** [motion.md](motion.md) · [motion.mjs](../scripts/motion.mjs)

<a id="runtime"></a>

## Follow package references to real playback

**Task** `live2d-check` **Stage** `2D`

**Procedure** Use check-live2d.mjs to check the descriptor, model, textures and motions against each revision. Reopen and verify file hashes independently.

**Check** Matching references establish package consistency. Log the player, pose and observed playback separately.

**If it fails** Fix missing files and version mismatches first. Leave playback and artist approval pending without real evidence.

**Local files** [Live2D制作细节与完成前检查单.md](Live2D制作细节与完成前检查单.md) · [check-live2d.mjs](../scripts/check-live2d.mjs)
