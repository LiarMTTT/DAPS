# 3D Animation · 三维动作

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Time poses around contacts](#curve) · [Retarget across body proportions](#reach) · [Replay the primary action alone](#play) · [Verify timing and contact after export](#playback)

<a id="curve"></a>

## Time poses around contacts

**Task** `animate` **Stage** `P13` `P12`

**Procedure** Mark contact, compression, lift-off and stable landing. Then set center of mass, hand and foot targets. Lock anchors through support and inspect tangents on turns and reversals. Use motion_curves.py between keys. Time blinks and mouth openings separately where they overlap.

**Check** Review reversals, foot slip, hand clipping and facial pops frame by frame. Distinguish intentional holds from tangent stalls. Keep source timing available.

**If it fails** Change only nearby keys and tangents. If balance is wrong, revise the poses before adding detail.

**Local files** [verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py)

**Research records** [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="reach"></a>

## Retarget across body proportions

**Task** `retarget` **Stage** `P13` `P11` `P05`

**Procedure** Match units, facing and rest pose. Transfer rotations, root travel and limb targets separately. Scale local shoulder or hip offsets by effective chain length, then constrain contacts to the floor or prop.

**Check** Track world-space foot travel, grip distance, reach and pole flips per frame. Check foot placement at different heel heights.

**If it fails** Adjust the root, shoulder, hip or contact timing before considering a documented bone-length change. Recheck rest axes for direction errors.

**Local files** [verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py)

**Research records** [P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="play"></a>

## Replay the primary action alone

**Task** `motion-check` **Stage** `P05` `P11` `P12` `P13`

**Procedure** Disable secondary layers and reopen an independent copy. At identical times in seconds compare endpoints, support, turns, key poses and interpolation midpoints. Track feet, hands, eyes, mouth and root.

**Check** Inspect soles, joint folds, overshoot, expression combinations and loop seams. Restore layers one at a time and find the first divergence.

**If it fails** If it fails with all layers off, inspect curves or rigging. Otherwise keep the passing base motion and identify the failing attachment and interval.

**Local files** [verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py)

**Research records** [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="playback"></a>

## Verify timing and contact after export

**Task** `motion-check` **Stage** `P14` `P15`

**Procedure** Record clip range, frame rate, root policy and footsteps. Reimport into an empty project. Match contacts in seconds and check importer resampling, hierarchy and baked constraints.

**Check** Compare duration, ground and hand contacts, expressions and loop end. Check resting height and root travel for scale errors. Benchmark the same view on the same machine. Separate sampling rate from playback speed.

**If it fails** If the source passes, export only the failing clip again and keep the original curves. Flag untested target playback.

**Local files** [verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py)

**Research records** [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P15-K-GEN-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-gen-01) · [P15-T-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-t-01) · [P12-D-PRO-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-d-pro-01)
