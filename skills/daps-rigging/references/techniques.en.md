# Rigging & Skinning · 骨骼与蒙皮

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Place pivots before transferring weights](#center) · [Separate pivot error, weight leaks and volume loss](#volume) · [Check weight transfer at contacts](#layer) · [Verify export hierarchy and influence limits](#export) · [Derive presets from one rig](#profile)

<a id="center"></a>

## Place pivots before transferring weights

**Task** `rig` **Stage** `P11` `P12` `P05` `P04`

**Procedure** Place deform joints at the actual shoulder, elbow, knee, knuckle and ankle pivots. Separate controls from export bones. Choose IK poles from the natural bend plane. Assign eyes, teeth and rigid heels explicit followers.

**Check** Rotate one bone from rest. Compare compression, extension and locked neighbors. Check teeth and eyeball anchors during expression changes and heels during toe rises.

**If it fails** If a single rotation bends incorrectly, check local axes, parent and rest matrix. Regenerate only on a copy with source and old controls retained.

**Local files** [verification.md](verification.md) · [bind_copy.py](../scripts/bind_copy.py)

**Research records** [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P11-D-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="volume"></a>

## Separate pivot error, weight leaks and volume loss

**Task** `rig-check` **Stage** `P04` `P11`

**Procedure** Freeze the bad pose with secondary motion off. On a test copy move only the local pivot. Restore it, then vary only neighboring influences. Test distributed twist or a partially following helper separately for concentrated twist or joint collapse.

**Check** Compare contours and sections at rest, midpoint, extreme and reset. Look for distant influences, empty normalized groups, lock changes and duplicate driving.

**If it fails** Revert each worse variable. If bone placement and weights are sound but a right angle remains, test local topology under the same action.

**Local files** [verification.md](verification.md) · [rig_check.py](../scripts/rig_check.py)

**Research records** [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P11-D-PRO-02](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-pro-02) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="layer"></a>

## Check weight transfer at contacts

**Task** `rig-check` **Stage** `P05` `P07` `P12` `P13`

**Procedure** Once the body passes, enable garments, hair, accessories and expressions individually. Limit donor faces to the same side, layer and region. Inspect nearest faces at armpits and touching legs. Check hardware, teeth and heels separately.

**Check** Raise an arm, grip, rise on toes, turn and open the mouth. Compare corresponding inner and outer influence ratios, distant drag and rigid distortion.

**If it fails** Restore old weights before narrowing and repeating a transfer. Rest clipping goes to pattern or shape review. Physics-only clipping goes to Physics Tuning.

**Local files** [verification.md](verification.md)

**Research records** [P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="export"></a>

## Verify export hierarchy and influence limits

**Task** `rig-check` **Stage** `P14`

**Procedure** Compare source rig, export copy and clean import for names, parents, axes, units and maximum influences. Only if required, cap deform weights on a copy, clean tiny influences and normalize.

**Check** Save same-frame comparisons before and after truncation. Check zero-weight vertices, protected groups, hand and foot contacts, twist helpers and facial bones.

**If it fails** For reimport differences, inspect export selection and transforms. For target-only failures, check influence truncation and retarget settings there.

**Local files** [verification.md](verification.md) · [rig_check.py](../scripts/rig_check.py)

**Research records** [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-D-GEN-02](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-gen-02) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="profile"></a>

## Derive presets from one rig

**Task** `rig-presets` **Stage** `P11` `P14`

**Procedure** Keep the original rig and units. Build separate copies for animation, UE or VRC as needed. Map spine, limbs, IK, poles, helpers and export layers explicitly. Determine bone counts from this character.

**Check** Move each control. Check left and right, elbow and knee flips, soles and viewpoint. Compare the exported tree with usable constraints.

**If it fails** If a constraint is unsupported, test an alternative or bake it on that target copy. Keep master controls.

**Local files** [presets.md](presets.md) · [apply_profile.py](../scripts/apply_profile.py)

**Research records** [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P11-D-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-pro-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)
