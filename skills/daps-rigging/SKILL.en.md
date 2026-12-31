---
name: daps-rigging
description: Build or inspect Blender character rigs, IK controls, skin weights and export skeletons for animation, Unreal Engine or VRChat. Use PCME to inspect deform groups and skin coverage.
metadata:
  version: "0.4.0"
  parent: daps
---

# Rigging & Skinning · 骨骼与蒙皮

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME 1.2.0+**　Use the [native adapter](../daps/references/pcme.md) first. From this Skill directory run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-rigging`. Use the same prefix through `bus.py` for each command below. Check the scope with `plan rig --stage P11`. `rig-check` stays read-only.

Run `pcme status`, confirm the project and permissions, and set `$v` to the returned `revision`. Refresh it after a selection or project change. Inspect actual joints and locks with `pcme rig --revision "$v" --query bones`.

For an authorized P11 trial, set `$steps` to a JSON array string containing the armature, skin or weight steps. Include `tool`, `version` and `params` in each step. Preview with `pcme edit --revision "$v" --task rig --stage P11 --rig-steps "$steps"`. Check the entire binding, protected columns and bent poses. Replay the saved pair before visual review.

**Production boundary.** Do the art work. Build rigs and skinning with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to construct meshes or fit shapes through bulk vertex edits in place of live art work. Read-only checks and documented DAPS tools retain their stated uses. Inspect actual joint and garment motion; weight counts and tool success do not approve deformation.

Take over at P11. Work on an authorized copy. Preserve the project, rig, actions, UVs, textures, locked groups and shape keys. Separate edit, test and export paths as the project specifies. For diagnosis, return observations, causes and proposed corrections only.

Keep all original dynamic bones active. Test pivots, weights and helper bones separately in a fixed pose. Inspect the body and each clothing layer in the same run. If the fold persists with sound binding, use the same motion for a P08 topology sample. The destination determines permitted influences and export bones.

**Study an author or rebind independently.** Follow [reference study and independent rebinding](references/rebind.en.md). Start with the author's outfit, masks and control response. Treat that result as the reference. For an independent trial, supply only the neutral mesh. Keep target pivots, skin, drivers and posed results out of the first attempt. Save the rig, inputs and test instructions before opening the reference. Keep later attempts separate. Fewer intersections, visible clearance or a volume ratio alone cannot establish quality.

[Joint centers](references/techniques.en.md#center) · [Volume loss](references/techniques.en.md#volume) · [Weight leakage](references/techniques.en.md#layer) · [Export bones](references/techniques.en.md#export) · [Rig presets](references/techniques.en.md#profile). See [library routing](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --task rig-check --lang en` from DAPS.

## Build or inspect the rig

1. Read the P08 rest pose, mesh correspondence, landmarks, character sides, units and facing. Record motion limits, protected areas, influence cap and test actions. Reproduce a failure on the matching rig first.
2. Place the root, pelvis, spine, neck, head and limb joints. Add required fingers, twists, sleeves, hair and helpers. Record heads, tails, axes, parenting, constraint spaces and root motion. Rotate along each long axis and verify the actual mirrored direction. Transform neighboring axes to a common space before comparing them.
3. Separate animation controls and export deform bones. Use connected surfaces, normals, limb axes and selections to list allowed bones before blending. Separate the inner arm, side of the chest and shoulder girdle. Track opposing surfaces between fingers, legs and clothing edges. Test suspect points against the skeletal centerline, masks and unilateral motions before making authorized edits. Preserve protected groups when normalizing to the target limit.
4. For an independent, unbound single mesh, [bind_copy.py](scripts/bind_copy.py) takes explicit bones and vertex weights and builds FK controls, deform bones, constraints and skinning. Existing rigs, drivers, shape keys, shared data, non-identity transforms or modifier stacks need a copy adapted to the original dependencies. Validate those separately.

## Presets with IK

For Unreal Engine, VRChat or animation follow [presets and handoff](references/presets.md). All three need movable hand and foot targets and elbow and knee poles. Make separate destination copies from the same master. Keep actions and distinguish controls from output bones. For third-party rigs, confirm sides, chains, axes and reference pose. Require an explicit mapping before pairing.

Use the original FK check for FK rigs. Send IK curves and limb solving to [3D Animation](../daps-animation/SKILL.en.md). Send hair and clothing response to [Physics Tuning](../daps-physics-tuning/SKILL.en.md).

## Isolate the cause

| Symptom | Inspect | Retest |
| --- | --- | --- |
| Reversed limb or twisted wrist | Rest axes, constraint spaces, inheritance, double transforms | Hold weights fixed. Rotate one joint locally and change one pose parameter at a time. |
| Arm pulls the waist or legs cross-drive | Region, opposite-side weights and parent | Compare vertex IDs, effective bones and travel. Watch head and waist during arm motion and the support leg during a lift. |
| Stuck armhole, sleeve sweeping a skirt, exposed skin | Body, bands, sleeve, cuff and trim separately | Match poses and compare axes, transition weights and follow-through. Inspect all sides and close-ups. Keep initial contacts separate from new face pairs. |
| Toes below ground or foot slide | Lowest sole height separately from support-point travel | Tune liftoff and landing order, then check intermediates, worst frame and reset. Test shoe swaps and shared foot controls separately. |
| Sharp compression fold with sound pivots and weights | Loop spacing, seams and garment allowance | Compare local flow under the same motion. Send mesh changes to topology and retest UVs, weights, keys and materials. |

## Handoff

Test single bones from rest, then arms down, halfway, horizontal, overhead, bent elbows, wrist rotation and reset. Add hips, knees, soles, fingers and props as required. Keep the camera, time and action fixed with all original dynamic bones active. Save improvements and regressions. Judge intersection reports against designed contact, visibility and occlusion.

Use [rig verification](references/verification.md). With verified point correspondence, [compare displacements](scripts/skin_compare.py) relative to each mesh's own rest pose. Review regional errors, response, reset and source mask coverage. Return mapping, source and candidate hashes, joint tests, region lists, full motion and faulty frames. In a clean import check textures, coordinates, joints, weights, duration, motion and reset. List tested and missing A01–A08 cases and leave untested targets pending. The artist decides visual acceptance.
