---
name: daps-animation
description: Animate a rigged 3D character in Blender. Check keyframes, IK, contacts, retargeting and GLB or FBX playback.
metadata:
  version: "0.2.0"
  parent: daps
---

# 3D Animation · 三维动作

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Create motion assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to build meshes or fit shapes through bulk vertex edits in place of live art work. Read-only checks and documented DAPS tools retain their stated uses. Inspect real poses and contacts; counts and tool success do not approve the motion.

Animate body poses, timing and contacts. Use [Physics Tuning](../daps-physics-tuning/SKILL.en.md) for dynamic bones, clothing and moving accessories. Do not key mesh points or shape keys to imitate physics.

Check the intended use, approved performance, frame range, controller revision, source action and destination. Keep options open if the target is unknown. Diagnose read-only. Create on a copy in the project’s cache and output directories. Preserve actions, shape keys, rest geometry and weights.

Disable hair and cloth. Compare planted feet, grip anchors and frames around each turn. Separate timing in the source from drift introduced by transfer. For other stages, see the [library guide](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --task motion-check --lang en` from DAPS.

[Pose timing](references/techniques.en.md#curve) · [Retargeting](references/techniques.en.md#reach) · [Main action](references/techniques.en.md#play) · [Exported motion](references/techniques.en.md#playback)

## Performance and transitions

1. Distinguish original key poses, cleanup, retargeting and procedural targets. Record frame rate, units, root motion, support intervals, contact objects and return to rest. Check [animation and engine presets](../daps-rigging/references/presets.md) before using an existing character. Map FK to IK explicitly before transferring an FK action.
2. Block anticipation, onset, contact, hold, recovery and follow-through without secondary layers. For a raised arm, examine the order of weight shift, shoulder, elbow, wrist and fingers before the cuff. For a glance back, compare head, shoulders and torso, adjusting hold and overshoot. Flag missing gaze or facial controls.
3. Check intent in silhouette and at full speed. Keep start, end and key poses identical when comparing timing. At every cut inspect position, velocity, angular velocity, residual cloth motion and contacts. Flatten tangents for stops. Keep speed through moving joins and watch for duplicate holds at adjacent boundaries.
4. Keep sparse native keys and editable curves. [motion_curves.py](scripts/motion_curves.py) handles uneven key spacing, interpolation and frame changes. Unwrap rotations and correct quaternion sign flips. Inspect actual shoulder, elbow and wrist paths between keys. Compare linear interpolation at identical key times. Use acceleration spikes to find frames for artistic review.

## IK and transfer

Set end targets, poles and twist references per chain. Check flips, near extension, minimum and maximum reach, palm rotation, toes and floor planes. Preserve bone lengths. Adjust shoulder or hip placement, support or timing to resolve reach.

Build right-handed orthonormal bases from both rest poses. Verify facing and left/right, then anchor at the shoulder or hip. Scale free end and pole targets by the destination-to-source chain length ratio. Fixed props use the destination scene’s contact anchors in world space. Compare direct and adjusted transfer frame by frame for out-of-reach distance, solve error, support drift and reset. Report chain calibration, full character, prop contact and engine tests separately.

## Handoff

Follow [motion verification](references/verification.md). Return source and candidate summaries, actual curves, first and worst errors, real-time and slow playback. Add [Physics Tuning](../daps-physics-tuning/SKILL.en.md) if requested. Reimport the final export into a clean scene. Check frame rate, offsets, bone names, materials, mesh, skin and reset. Distinguish visual comments from platform tests.
