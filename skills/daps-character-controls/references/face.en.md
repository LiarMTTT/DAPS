# Facial controls, gaze and visemes

[简体中文](face.md) · [Inspection and testing](workflow.en.md) · [Character Controls](../SKILL.en.md)

Start with a reproducible action such as a right wink while both eyes keep looking at the same point. Trace eyelid closure, eyeball direction and periocular correctives separately. Label sides from the character's perspective and flag mirrored previews. For `controls-check`, test temporarily in an isolated process. For an authorized `controls` setup, connect existing outputs on a recoverable copy.

<a id="face-rig"></a>

## Facial Rig · Find the input that drives the expression

1. **Establish the baseline.** Record the frame, action, parent space, object and bone collections, visibility, selectability, local channel locks, defaults, soft ranges, limit spaces and constraint order. Distinguish character neutral, current-frame values and reset defaults. Blink may start at zero and gaze follow at one. Preserve existing expressions, appearance keys and asymmetry.
2. **Trace one path.** Follow a selectable handle, pose bone or custom property through driver variables, constraints, corrective keys, deform bones and the mesh. Identify the object, data-block and channel. Check each key's relative basis, mask, mute and solo state, plus any animation or drivers already occupying the output. Up on a board may use local Y, Z or a negative direction.
3. **Measure each stage.** Try a small motion inside the usable range, then halfway, the endpoint and reset. Test both signs of a bipolar axis, the corners and edge midpoints of a pad, and intensity steps at a fixed pad position. Change one input at a time. Record the request, evaluated input after constraints, key deltas, output bone rotations and local displacement on both sides. Compare left only, right only, both, staggered weights and the shared control added on top.
4. **Choose where to intervene.** If one input moves both lids, verify the intended coupling and availability of separate outputs. Preserve existing controls when adding handles. Give shared motion, side offsets, follow and overrides distinct groups. Choose one place to combine each output and document addition, replacement, attenuation or exclusion. Replay existing motion with new offsets neutral. Route missing shapes to modeling, pivots or weights to rigging and speech timing to animation.
5. **Isolate failures.** Check the F-Curve, driver validity, target resolution and actual response separately. Keep script auto-execution disabled. Blender supports a subset of [simple expressions](https://docs.blender.org/manual/en/5.0/animation/drivers/troubleshooting.html). Record blocked dependencies without running embedded scripts or evaluating their expressions yourself. If the direct evaluated mesh has zero vertices, check instances. Confirm source, world transform, unique correspondence and topology order before comparing by index. Otherwise use verified landmarks.

**Observed example.** Each of 71 drivers on one board had a sample where its target key reached 1. Half travel on the left blink produced about 0.5 on both sides. Half travel on the right affected only the right at about 0.5. Half travel on each together gave 0.5 left and 1 right. Mouth corners worked independently in the positive direction and had no deformation in the allowed negative range. Report supported directions and coupling separately from driver count.

<a id="look-at"></a>

## Look At · Measure targets, eyeballs and lids separately

- **Locate the controls.** Find eye pivots, the signed tracking axis, shared and individual targets and their parent spaces. [Damped Track](https://docs.blender.org/manual/en/latest/animation/constraints/tracking/damped_track.html) points a specified local axis toward a target. Follow subsequent copy, additive and limit constraints. Identify the actual eye bones, pupil geometry, lid correctives or material offsets.
- **Exercise the controls.** Keep the target in front of the eyes and away from the pivots. Move the shared goal slightly left, right, up and down. Then move each side alone and try slight convergence and divergence. Test gaze properties with the goal fixed. Measure aim error on the tracking axis, final eye rotations relative to the head, both pupil displacements and lid follow. When the head turns, retain world and head-relative readings.
- **Separate switches.** Test per-eye follow, automatic lid correction and target follow of the head independently. Record initial settings, endpoints and intermediate values. Compare world and head-relative target drift under the same small head turn. For a pose-preserving switch, compute the target in the new space and compare gaze before and after on a copy. A read-only check records the jump.
- **Check extremes.** Blink while looking sideways in either direction, up and down. Check the lid seal and iris from the front, then lashes and eye intersections at an oblique view. Check convergence with a near target and watch for automatic gaze and manual rotation adding twice.

In one extreme side glance, the tracking bones rotated about 46° and 45° while final eye bones rotated about 40° and 30°. The eyes continued to rotate with automatic periocular correction off. Other similarly named direction properties moved only the eyelid or had no response in that setup. Check the goal, tracking bones, final eyes and visible result in order.

<a id="visemes"></a>

## Jaw, lip closure and visemes

| Test | What to check |
| --- | --- |
| Brows and lids | Try inner and outer brow raise and brow lowering on each side. Add widening, squinting and blinking. Identify paired keys, independent inputs and coupling between brow and upper lid |
| Mouth corners | Separate unilateral raising, lowering, stretching and translation of the entire mouth. Compare direct activation of the other side's key with motion transmitted by continuous lip geometry |
| Jaw and seal | Try each alone, then cross normalized steps of 0, ¼, ½, ¾ and 1. Measure jaw rotation, upper teeth stability, lower teeth and tongue follow, lip separation and intersections. Hold jaw opening fixed to check prerequisites for lip closure |
| Visemes | Test available open, spread, rounded, bilabial, labiodental and tongue shapes individually. Compare adjacent visemes at half weight, speech with jaw opening, smiling speech and blinks during speech. Record sums, saturation and gaps in coverage |
| Blending and reset | Compare each input alone, both together, release of one and full restoration. Trace shared outputs and existing correctives before setting priorities or limits. Keep original visemes and export names |

**Two observed combinations.** One board used the same shape key for jaw and A. Half of each reached full weight. On another rig the lip-close key matched jaw opening multiplied by lip closure at 25 sample points. Two half inputs produced 0.25. That rig also had two banks of 17 matching viseme suffixes. Both moved the mouth. Every full input in one bank left the main mesh's shape key values unchanged. Calibrate each source separately. Landmark distances help locate a problem. Inspect silhouette, teeth, tongue and actual contact as well.

For intersection checks, fix upper and lower lip triangle sets at neutral. Exclude shared vertices and marginal touches. Compare new and resolved intersecting triangle pairs. One sample had 120 pairs initially and 90 at full jaw opening with full lip closure. None of those 90 pairs occurred in the baseline. A lower total can conceal new crossings. Review their location, depth and camera visibility before recommending a repair.

<a id="standards"></a>

## Choosing and mapping production systems

| System | Scope and verification |
| --- | --- |
| [Rigify Facial Rig](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) | For a segmented Blender face, inspect shared endpoints, individual and shared eye targets, jaw and mouth lock. Before building, verify [eye pivots, lip loop junctions, teeth and tongue](https://docs.blender.org/manual/en/latest/addons/rigify/bone_positioning.html). Check optional features on the actual generated version |
| [AdvancedSkeleton Face](https://animationstudios.com.au/help/asBuildRig.html) | In Maya, check Face Pre, Face Fit and Build AdvancedFace. A different body rig can use a [specified head joint](https://www.animationstudios.com.au/help/facePreAdvanced.html). Use [AutoFit](https://www.animationstudios.com.au/help/asFaceAutoFit.html) on recognized topology and inspect lids, lips and jaw. Save a version and review retention of weights, added joints, drivers and custom controls before rebuilding. Verify [creating ARKit targets and connecting the FaceRig](https://www.animationstudios.com.au/help/facePreARKit.html) as separate steps |
| [FACS](https://www.paulekman.com/facial-action-coding-system/) | Describe observable local movement with action units. Compare with neutral and record side, intensity changes and combinations. One closed-eye frame cannot establish a complete blink. An AU label supplies no rig channel, emotional interpretation or conversion formula |
| [Apple ARKit BlendShapes](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation) | Sides are face-relative. Coefficients run from 0 at neutral to 1 at maximum movement. Calibrate mirroring with one wink. For a leftward glance check lid actions associated with `eyeLookOutLeft` and `eyeLookInRight`, then verify eyeball rotation independently. `jawOpen` and `mouthClose` describe jaw opening and independent lip closure. Calibrate baseline, gain, range and combinations on the receiving rig |
| [MetaHuman Facial Description Standard](https://dev.epicgames.com/documentation/metahuman/mh-standards-docs) | Verify the side, region and dependencies of each control curve. [eyeBlinkL](https://dev.epicgames.com/documentation/en-us/metahuman/mh-standards-docs/eyeBlinkL) can represent a blink or closure. [mouthLipsTogetherUL](https://dev.epicgames.com/documentation/en-us/metahuman/mh-standards-docs/mouthLipsTogetherUL) affects the upper left lip and requires jaw opening. Establish the jaw before testing regional closure. Check target curves and combined poses |
| [VRM 1.0 Expressions](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/expressions.md) | Check actual bindings for optional `aa / ih / ou / ee / oh`, unilateral or shared blink and expressions. Inspect [LookAt type](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/lookAt.md). Bone mode distinguishes inner and outer ranges. Expression mode uses shared directional weights. For `overrideMouth / overrideBlink / overrideLookAt`, test `none / blend / block` and both sides of binary thresholds. Verify application support for custom visemes separately |

**Handoff fields.** For each row, include source and version, action, anatomical side, input range and neutral, actual control and space, dependencies, mixing rule, output key or bone, regional response, opposite-side motion, reset error and pending checks. Separate direct, composite, missing, currently inactive and untested mappings. For transfer, replay isolated actions, combinations and resets on the target. Check side, amplitude, timing and dropped channels. Keep documentation comparisons, offline Blender measurements, handling, camera appearance, lip sync and runtime compatibility as separate evidence.
