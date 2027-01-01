---
name: daps-animation
description: Animate a rigged 3D character in Blender. Author editable steps, turns, stops, waves and finger poses. Verify support intervals, bend direction, IK, retargeting and GLB or FBX playback.
metadata:
  version: "0.4.0"
  parent: daps
---

# 3D Animation · 三维动作

For P13 `motion-check`, compare all-chain counts, contacts and pose with `pcme physics --revision R --clip N --frame F` and a matching `pcme rig` sample. Verify original motion and target playback separately.

**PCME 1.2.0+**　Use the [native adapter](../daps/references/pcme.md) first. From this Skill directory run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-animation`. Use the same prefix through `bus.py` for each command below. Check the scope with `plan animate --stage P13`. P12 is read-only.

Run `pcme status`, confirm the project and permissions, and set `$v` to the returned `revision`. Refresh it after a selection or project change. Compare `pcme rig --revision "$v" --query physics` with every original chain. Stop if the setup, plugin or solver is missing. To inspect a specific clip and frame, add `--clip "$clip" --frame "$frame"` with the actual clip index and frame number.

For an authorized trial, set `$steps` to a JSON array string containing only `motion_clip` and `motion_key` skeletal curve steps. Include `tool`, `version` and `params` in each step. Preview with `pcme edit --revision "$v" --task animate --stage P13 --rig-steps "$steps"`. Check contacts and settling at matching frames. Replay the saved pair before visual review.

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Create motion assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to build meshes or fit shapes through bulk vertex edits in place of live art work. Read-only checks and documented DAPS tools retain their stated uses. Inspect real poses and contacts; counts and tool success do not approve the motion.

**Project entry.** Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

**Hard rule.** Unless the user explicitly authorizes vertex animation for the current task, never propose, prototype, create, bake or deliver it. This includes writing mesh coordinates over time, shape-key sequences, vertex animation textures (VAT), mesh sequences and point-cache playback to drive action or secondary motion. Do not recreate them in scripts, nodes or shaders. Asking for motion, a live preview or a clipping fix grants no such permission. Record and respect the exact parts and use the user authorized. Preserve existing assets. Read-only measurements, static weights and normal skeletal skinning are allowed.

Animate skeletal poses, timing and contacts. Use [Physics Tuning](../daps-physics-tuning/SKILL.en.md) for dynamic bones, clothing and moving accessories. Key wrist, palm and finger controls in the primary action. Never key the simulated channels. Distinguish kinematic following, live solving, cached playback and preview video. Never present a follow constraint or predetermined swing as gravity simulation.

Check the intended use, approved performance, frame range, controller revision, source action and destination. Keep options open if the target is unknown. Diagnose read-only. Create on a copy in the project’s cache and output directories. Preserve actions, shape keys, rest geometry and weights.

**Travel and gestures.** Use [separate support intervals](references/verification.md#travel-en) per foot. Reset each world anchor on contact. Measure slip, sinking and air gaps separately on the evaluated soles. Read the [weighted finger joints](scripts/motion_windows.py) relative to the palm and preceding phalanges. Plan palm orientation, spread and finger offsets separately. Share action events and anchors with the running natural-gravity solver. Keep its output out of the primary action.

Read controls and simulated outputs together. Compare planted feet, grip anchors and frames around each turn. Separate timing in the source from drift introduced by transfer. For other stages, see the [library guide](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --task motion-check --lang en` from DAPS.

[Pose timing](references/techniques.en.md#curve) · [Retargeting](references/techniques.en.md#reach) · [Main action](references/techniques.en.md#play) · [Exported motion](references/techniques.en.md#playback)

## Performance and transitions

1. Distinguish original key poses, cleanup, retargeting and procedural targets. Record frame rate, units, root motion, support intervals, contact objects and return to rest. Check [animation and engine presets](../daps-rigging/references/presets.md) before using an existing character. Map FK to IK explicitly before transferring an FK action.
2. Block anticipation, onset, contact, hold, recovery and follow-through with every dynamic chain active. For a raised arm, examine the order of weight shift, shoulder, elbow, wrist and fingers before the cuff. For a glance back, compare head, shoulders and torso, adjusting hold and overshoot. Flag missing gaze or facial controls.
3. Check intent in silhouette and at full speed. Keep start, end and key poses identical when comparing timing. At every cut inspect position, velocity, angular velocity, residual cloth motion and contacts. Flatten tangents for stops. Keep speed through moving joins and watch for duplicate holds at adjacent boundaries.
4. Keep sparse native keys and editable curves. [motion_curves.py](scripts/motion_curves.py) handles uneven key spacing, interpolation and frame changes. Unwrap rotations and correct quaternion sign flips. Inspect actual shoulder, elbow and wrist paths between keys. Compare linear interpolation at identical key times. Use acceleration spikes to find frames for artistic review.

## IK and transfer

Set end targets, poles and twist references per chain. Check flips, near extension, minimum and maximum reach, palm rotation, toes and floor planes. Preserve bone lengths. Adjust shoulder or hip placement, support or timing to resolve reach. Check elbow and knee bend direction even when the end reaches its target. Use adjacent frames if near extension makes the direction indeterminate.

Build right-handed orthonormal bases from both rest poses. Verify facing and left/right, then anchor at the shoulder or hip. Scale free end and pole targets by the destination-to-source chain length ratio. Fixed props use the destination scene’s contact anchors in world space. Compare direct and adjusted transfer frame by frame for out-of-reach distance, solve error, support drift and reset. Report chain calibration, full character, prop contact and engine tests separately.

## Handoff

Follow [motion verification](references/verification.md). Return editable curves, important contacts, problem frames and playback. For requested exports, reopen the same revision and align by elapsed time. Check offsets, bone names, materials, skin, root travel and the intended end pose. Require return to origin only for a specified reset or matching loop. Keep visual and platform reviews separate. Preserve accepted performances.
