# Inspect, build and test controls

[简体中文](workflow.md) · [Character Controls](../SKILL.en.md)

Run from the Skill folder. Use an isolated Blender profile, temp directory and cache. Use fresh output paths in an existing project folder. Leave asset scripts disabled.

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 source.blend --python scripts/inspect_controls.py -- --out inventory.json
```

Check each armature and view layer. Follow constraint targets by object and bone, then trace property paths to deformation or shape keys. Disabled drivers may leave dependencies unresolved. Mark the inventory as static evidence.

- In one reference, only four of 216 bones with widgets were visible through bone collection and hide settings. Check solo, parent visibility, object visibility, selection and channel locks separately.
- Two leg chains shared a goal. Only one used a pole. Determine active influences before adding controls.
- In one rig 554 of 710 shaped bones also deformed the mesh. Preserve those roles. Keep new handles non-deforming.
- A metarig may lack the generated interface. With separate control, deformation and follow rigs, start on the input side and track the output across objects.

<a id="maya"></a>

## Inspect HumanIK offline

Run [inspect_maya_ascii.py](../scripts/inspect_maya_ascii.py) in ordinary Python 3.9+ on local Maya ASCII text. It never imports Maya, checks out a license, executes scene scripts or loads plugins or references. Omit `--out` for stdout or specify a new JSON path. Existing files are protected.

```sh
python -I -B scripts/inspect_maya_ascii.py character.ma --out wiring.json
```

1. Inspect `nodes` for separate declarations of the character, control set, solver, IK effectors and FK controls.
2. Work per entry in `solvers`. Match slots within one character and control set. IK world matrices feed effector and pinning states. FK matrices pass through FK state. Count translation and rotation Reach and Pin connections separately. Their values are unknown.
3. Match the character slot on each joint to the translation, rotation or scale outputs from `HIKState2SK`. A `linked_example` requires both inputs in the same character, control set and solver, including an FK slot with a matching joint output. See the [scene comparison](body.en.md#hik-static).
4. Review ambiguous names, unresolved links, ignored edits and unsupported records in `scan`. The reader covers common named declarations and direct connections only. It skips individual statements above 16 KiB. It preserves namespaces, leaves ambiguous names unresolved and does not replay edits or references. Binary `.mb` is unsupported. Zero means no match in the inspected text. If `unmodeled_edits` is true, a delete or rename may invalidate a declared connection.

Results always have `evaluated: false`. Selection, locks, active mode, solving and retarget quality require separate checks. Stop here for an offline-only request.

## Build and switch

Use [the limb guide](ik-fk.en.md) first for switch polarity, pole mode and parent space. Distinguish collection visibility, display scale, candidate handles and actual motion. Follow the additional checks there for rotation limits, stretch and reverse feet.

**Group translation.** Use this only on an authorized copy with independent, visible, parentless IK targets on a local single-user armature. Targets must be non-deforming, have unlocked translation and carry only distance or location limits. The offset evaluates before reach limits. The tool checks the original bone matrices at the current frame and writes a new file. It does not create geometry.

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 source.blend --python scripts/add_offset.py -- --rig "DAPS CTRL" --name Hands.Offset --targets IK_hand.L IK_hand.R --at 0 -0.29 0.79 --size 0.048 --out hands.blend
```

Adapt all names, position and scale to the rig in armature units. The new control has its own collection and uses the first target's widget or native bone display. Turn off auto-key for testing. Use G to translate, Alt+G to clear the unkeyed offset. Individual handles remain available. For rigid grips, check hand separation as reach limits engage.

**IK/FK matching.** Capture evaluated world poses, pivot offsets and the actual switch endpoints. For FK, match rotations from the proximal joint out, updating after each joint. For IK, match the effector and use the elbow or knee offset from its projection onto the root-to-tip line to place the pole. Retain the previous stable direction near full extension. Set the switch last.

**Space switches.** Preserve the evaluated world pose through the new parent transform, rest offset and constraint inverse. Inspect the adjacent frames. Only key the affected channels when authorized.

**Face and digits.** Preserve neutral values and original ranges. Test bilateral and independent controls together, including blink with gaze, smile with jaw opening and a single finger with grip. Identify missing targets before wiring new inputs.

## Test

Reopen the file in a fresh process. Compare neutral playback and external links with the original. Report input, evaluated output, protected drift, reset error, frames and units. Use the shortest quaternion angle for orientation. In one case, an offset of 0.010 moved one wrist only 0.00512. Its outer reach limit was active. Disabling that limit in memory restored full travel. Keep the limit and adjust the grip or torso.
Where available, use `hidden_in_pose` for pose visibility and retain `hidden_in_data` for comparison. Check `selectable_in_context`, effective collection visibility and solo state separately. The two flags differed in 41 of 63 sampled files. The difference by itself does not indicate a rig defect. Resample after switches. Use [channel probes](channels.en.md) to identify outputs and the [picker](picker.en.md) to check selection and recovery.
