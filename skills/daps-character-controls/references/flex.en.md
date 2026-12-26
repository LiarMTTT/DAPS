# Multiple contacts, chains and local shaping

[简体中文](flex.md) · [Routes](routes.en.md) · [Probe](channels.en.md)

## Choose by the intended input

| Action | Control | Watch for |
| --- | --- | --- |
| Reach up with both feet planted | Body coordination when limbs compete for reach | Pinning one wrist moves another contact |
| Steer a tail around a prop | A few handles on a spline | The tip matches but an internal segment flips or stretches |
| Bow an arm or finger | B-Bone interior curvature and roll | The tip stays put while interior points move |
| Twist a broad strip | Ribbon frame with tangent, width and normal | Zero width, crossing rails and sliding samples |
| Turn a palm or shape a cuff | Twist distribution and tweaks | Deforming tweaks and coupled corrections |
| Hair, hems and accessories | Rigid follow, local FK, splines or dynamics | Outfit visibility, variants and evaluation order |

<a id="multi"></a>

## Multiple contacts

See [UE Control Rig FBIK](https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine), [HumanIK](https://help.autodesk.com/cloudhelp/2025/ENU/Maya-CharacterAnimation/files/GUID-EDBDA3DB-4715-40EF-9ADF-412F78BFF98E.htm) and the [body workflow](body.en.md#fbik). Set supports, root freedom, stiffness, effector translation and orientation, preferred bends and overreach priorities. Test one hand, all four points, biased weights, overreach and return. Include heel and ball samples and the actual palm or grip socket.

**Minimal control experiment.** Keep the original four limb IK systems and disable stretch. For each limb, take the combined current segment length L from shoulder to wrist or hip to ankle. With a shared translation d, start A and fixed goal T, use `max(0, |A + d − T| − L)` for excess reach. Favor supports and minimize weighted squared excess with a small posture cost and bounded translation. Reevaluate with the original rig and choose by measured outputs. This estimate omits limited joints, moving shoulders and foot offsets. Where available, try allowed chest, hip and shoulder channels. Recheck gaze and head position.

- Ten goal combinations per Blender rig compared independent controls, shared translation and two follow-up adjustments. A forward reach on one rig reduced wrist error from 52.88 to 0.044 mm with about 0.12 mm ankle error. Under conflicting goals, left priority produced about 0.08 mm left error and 14.98 mm right.
- Repeated translation alone slightly worsened an overhead test on another rig. Adding chest, hip and shoulder motion reduced the larger wrist error from 35.06 to 26.53 mm. Remaining excess agreed with the new pose's arm-length bound. Change support, grip or action before claiming contact.
- These are single-frame experiments on existing rigs with added inputs. Neither UE nor HumanIK was run. Foot sliding over time requires animation review. Report errors per point and state tradeoffs.

<a id="spline"></a>

## Spline IK

Trace joints and guide geometry in [Blender](https://docs.blender.org/manual/en/4.3/animation/constraints/tracking/spline_ik.html) and [Maya](https://help.autodesk.com/cloudhelp/2025/ENU/Maya-CharacterAnimation/files/GUID-B4EF8784-92D1-4D83-9CA5-A692D06607B8.htm). Distinguish separate objects following a path from a solved chain.

1. Check connectivity, terminal constraint, length, target type and data, hooks, influence and mute. Among 29 constraints in the active view layers of 63 files, one was muted and one marked valid lacked a target. The remainder were candidates only.
2. Move the middle and tip separately, then test twist and inflection. Record the ends, individual lengths, adjacent axes and surface. Compare fixed and curve-fit lengths under changes of arc length.
3. A ten-link Blender demo used one NURBS guide. A 0.28 m middle-handle offset moved interior points up to 127.46 mm with stationary endpoints. A 0.5 m upward tip change carried the fitted tip by the same distance. Values reflect that fixture's scale.

<a id="ribbon"></a>

## B-Bones and ribbons

- Inspect [B-Bone](https://docs.blender.org/manual/en/4.5/animation/armatures/bones/properties/bendy_bones.html) segments, end handle modes, tangent, roll and scale. A segment count alone proves little. For [evaluated segment matrices](https://docs.blender.org/api/4.5/bpy.types.PoseBone.html), include world and pose transforms. Opposing offsets on the 16-segment demo moved the interior about 128.27 mm while both ends remained fixed.
- Specify the strip, attachment parameters, tangent, width axis and normal. See Maya [UV Pin](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-AADA4417-39D1-4EE0-84DB-2DCEE2F72B1F). Fixed parameters and arc-length samples can diverge. Check attachment drift, normal sign and the visible cross section.
- An independent fixture used two rails and nine orientation frames. Midpoints at equal path fractions drifted 10.11 mm during opposing twists. A dedicated center path through paired control midpoints stayed fixed through 24.4° of frame change. Its distance from the sampled edge midpoint remained nonzero. Choose the anchor explicitly. Crossing produced a negative adjacent-axis dot and a 180° flip. At near-zero width, restore a stable frame and fix the guides. This two-rail approximation does not establish Maya surface behavior.

<a id="twist"></a>

## Twist and tweak

Watch the upstream, downstream and intermediate bones under signed local inputs. Confirm realized motion and locks. For signed twist, compute the relative rotation in the agreed parent or rest space, isolate twist around the long axis and unwrap over time. World orientation difference measures total angular change. Do not sum world changes across segments.

At 45° local Y on the wrist, a distal forearm moved 22.49° with 42.75° peak interior orientation change. A second rig's twist output reached 44.70°. A third wrist moved 45° with no response on the observed forearm outputs, while its FK control achieved just 10° for the same request. Verify limits and local axes before setting distribution. Translate a tweak separately and measure the elbow, wrist, interior, lengths and cuff.

<a id="secondary"></a>

## Secondary controls

Probe root, middle and tip by outfit and pose. Track ownership and order for follow, animator offsets and simulation. Route simulation to physics. Verify lag, collisions and settling on motion clips. Test hems bilaterally, pivots on accessories and local soft-tissue volume and intersections.

A 6° braid-root turn displaced the tip 20.89 mm and sampled visible geometry up to 21.90 mm. A hidden chain tip moved 24.14 mm without movement on those sampled meshes. On a separate three-rig project, 6° on the control hair root moved the deformation tip 40.47 mm. Confirm control and output rigs, enabled modifiers, weights and active instances.
