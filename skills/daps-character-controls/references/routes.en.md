# Character control route specification

[简体中文](routes.md) · [Offline navigator](routes.html) · [Character Controls](../SKILL.en.md)

## Start with the recipient

Identify a concrete action and the person or runtime receiving the result. For advice, return one recommended path, one conditional alternative and one acceptance test. If the current rig already covers the shot, say what to retain and which missing capability could justify a change. Selection alone needs no scene access.

| Project | First decision | Procedure |
| --- | --- | --- |
| Shorts and acting | Free arcs, contact anchors and who edits the keys next | [Limbs and roll](ik-fk.en.md) · [Torso and neck](body.en.md#global) |
| Game and cinematics | Baked bone animation, runtime graph or both | [Cross-host check](body.en.md#handoff) · [Twist](flex.en.md#twist) |
| Mocap across proportions | Check stance and joint definitions before pinning | [Humanoid workflows](body.en.md#route) |
| Live avatars | Choose VRM player or VRChat client. Set gesture, lip, gaze and capture precedence | [Delivery](face.en.md#standards) |
| Facial acting and capture | Separate visible actions, incoming signal, target curves and actual shape | [Face](face.en.md#face-rig) · [Visemes](face.en.md#visemes) · [Gaze](face.en.md#look-at) |
| Props and climbing | Define leader, support contacts and which target may yield | [Fingers](hands.en.md#fingers) · [Spaces](hands.en.md#space) · [Props](hands.en.md#props) · [Multiple contacts](flex.en.md#multi) |
| Creatures and stylization | Separate locomotion from long chains, then choose joints, arcs or surface attachments | [Flexible chains](flex.en.md) |
| Production series and existing rigs | Identify the rebuild owner and test old clips, buttons and mirrored names | [Picker](picker.en.md) · [Channel probes](channels.en.md) |

## Combine by role

- **Authoring.** Keep the metarig when regenerating [Rigify](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) rigs. [Auto-Rig Pro](https://www.lucky3d.fr/auto-rig-pro/doc/ge_export_doc.html) connects Blender authoring and engine export. Consider [mGear](https://mgear4.readthedocs.io/en/master/quickStart.html) for Maya components and pickers, [AdvancedSkeleton](https://animationstudios.com.au/help/asBuildRig.html) for fitted body and face rebuilds. Verify versions, permissions and preservation of existing changes.
- **Existing workflows.** [CAT and Biped](https://help.autodesk.com/view/3DSMAX/2025/ENU/?guid=GUID-8F154028-2349-47BB-934F-C51D038CAF48) are separate systems. Consider CAT for multi-legged locomotion and Biped for a BIP library. Use native Blender or Maya components for custom chains.
- **Solvers and destination.** Use [HumanIK](https://help.autodesk.com/cloudhelp/2025/ENU/Maya-CharacterAnimation/files/GUID-EDBDA3DB-4715-40EF-9ADF-412F78BFF98E.htm) for humanoid motion transfer and contacts. Author procedural adjustments in [Unreal Control Rig](https://dev.epicgames.com/documentation/unreal-engine/control-rig-forwards-solve-and-backwards-solve-in-unreal-engine) with optional [FBIK](https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine). Test [VRM](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/expressions.md) and [VRChat](https://creators.vrchat.com/avatars/rig-requirements/) separately.
- **Facial data.** [FACS](https://www.paulekman.com/facial-action-coding-system/) describes observable actions. [ARKit](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapes) provides coefficients. The [MetaHuman Facial Description Standard](https://dev.epicgames.com/documentation/metahuman/mh-standards-docs) defines target channels. Use only the relevant layers. FACS is optional for mapping. For a left blink, verify subject side before mapping, then check both lids and neutral recovery.

## Specify one executable route

1. **Inputs.** Identify the pose or task, rig and host version, editable layer and destination.
2. **Recommendation.** Name the core and optional controls, conditions for switching tools, and what stays in each host.
3. **Path.** Record how to select each control, its active axis or property, space, evaluation order, output and unchanged guard point.
4. **Review.** Check the starting pose, signed inputs, combined settings, switches or overreach, reset and reopened or imported output. Agree on shot scale, angular, surface and contact tolerances. Keep a fallback.
5. **Evidence.** Distinguish vendor guidance, [offline scene wiring](workflow.en.md#maya), related rigs, existing rig tests, experimental extensions, demos, target tests and human review. Report selectability, response, matching and continuity independently.

For a live two-handed transfer, retain the hand IK and measure palm offsets and reach. The leading hand drives the prop, which drives the support hand. Preserve world pose and inspect adjacent frames. An offline clip can instead be baked and reimported. Verify interpolation and actual fingertip contacts at the destination.

## One character, three handoffs

Open **Mix** or the [two-actor example](routes.html#mix/acting+prop+game+avatar+capture). Select the desired outcomes. A shared control appears once. Each deliverable keeps its own checks. Search can suggest multiple projects from a sentence and recognizes common aliases. Adjust the selection as needed.

| Recipient | Retain | Check |
| --- | --- | --- |
| Shot animator | Separate rigs, editable clips, grips, ownership events. Match and detach B’s lead hand before handing control of the prop to B | Pass at matching speed and release. Inspect both hands, the long tip, palm contacts and feet |
| Game team | Synchronized clips, root motion and prop for a fixed shot. Add sockets and ownership events for runtime changes | Reimport. Vary height, proportions or grip. Check interpolation, double transforms and contact |
| Avatar operator | Device map, target curves, gesture priorities and tracking-loss behavior | Talk and blink one eye while turning and triggering gestures. Disconnect and restore tracking, then inspect residual output |

For DAPS animation and physics, keep all original dynamics enabled throughout. Check each chain. Preserve the source and report blocked chains if a dependency is missing. These are handoff guidelines. Full shots and clients require project-specific tests.

## Query offline

Run from the skill root. The CLI reads the embedded data without executing page scripts. Add `--lang en` for English.

```sh
python scripts/route.py --list
python scripts/route.py --goal prop
python scripts/route.py --control full
python scripts/route.py --system hik
python scripts/route.py --compare arkit metahuman
python scripts/route.py --find "A short film, prop handoff, game and live avatar with face capture" --lang en
python scripts/route.py --combine acting prop game avatar capture --lang en
python scripts/route.py --find Picker --json
python scripts/route.py --check
```
