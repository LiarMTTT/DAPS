# Whole-character placement, torso and head follow

[简体中文](body.md) · [Character Controls](../SKILL.en.md) · [Limbs and parent spaces](ik-fk.en.md)

<a id="route"></a>

## Choose by shot

Identify what moves, which contacts must hold and what carries the motion. A train passenger may keep their soles fixed to the carriage floor, their palm on a rail and their head turned toward the window. All those points can legitimately travel in world space.

| Intended content | Inputs and controls | What to verify |
| --- | --- | --- |
| Still poses, dialogue, one hand braced against a wall | Start with the existing Blender rig. Place the torso, set the relative angle of chest and pelvis, then pose the head, neck and [limbs](ik-fk.en.md) | A follow switch preserves head orientation and neck twist. The palm holds relative to the wall |
| Reaching across a table, climbing with both hands, feet on different levels | Multiple contacts call for the spine and pelvis to yield together. Identify the host solver and run the [multi-target test](#fbik) | From one pose compare fixed and free roots, then single and multiple targets. Measure contact errors, pelvis travel and changes in segment length |
| Retargeting humanoid motion capture or adjusting a pose across body proportions | [Maya HumanIK](https://help.autodesk.com/cloudhelp/2026/ENU/Maya-CharacterAnimation/files/GUID-E87CFCB6-030D-4BC3-A18E-E7390C092A3F.htm) needs a valid skeleton definition. Check character and source, enter the Maya HumanIK control rig and inspect target mapping for hips, spine, neck and both sides | Check contact intervals, root travel, sides and manipulation mode. Keep both mappings |
| Multiple legs, long spines, layered locomotion and upper-body acting | [3ds Max CAT](https://help.autodesk.com/cloudhelp/2022/ENU/3DSMax-Character-Animation/files/GUID-06A8019C-8A55-4180-8231-DAF364D726D9.htm) uses hubs for pelvis, ribcage, head and limb attachments. The first hub is the rig root. Combine [CATMotion and animation layers](https://help.autodesk.com/view/3DSMAX/2026/ENU/?guid=GUID-55060A51-4C7A-4A51-B2D0-DC3F87C80784) | Check active layer, weights, foot platforms and hand targets. [CATParent](https://help.autodesk.com/cloudhelp/2026/ENU/3DSMax-Character-Animation/files/GUID-F6509081-0949-4BBF-8336-6230ADB04706.htm) manages the character and setup. The separate [Motion Extraction Node](https://help.autodesk.com/cloudhelp/2026/ENU/3DSMax-Character-Animation/files/GUID-ABBAC585-9113-4AA3-A416-DF1C44C77850.htm) carries extracted motion |
| Biped footsteps, clip libraries and landing corrections | In 3ds Max [Biped](https://help.autodesk.com/cloudhelp/2022/ENU/3DSMax-Character-Animation/files/GUID-39A75805-BD60-4912-925B-01279F75FF20.htm) the COM is the parent root. Check Body Horizontal, Body Vertical and Body Turning separately. Leave Figure mode to load [.bip motion](https://help.autodesk.com/view/3DSMAX/2025/ENU/?guid=GUID-1985BB2D-CFD2-4E56-A4BC-2DBB68A33594) | In [Key Info](https://help.autodesk.com/cloudhelp/2024/ENU/3DSMax-Character-Animation/files/GUID-24693B38-20BD-435D-9816-BE5BDA528506.htm), inspect Planted, Sliding and Free keys alongside IK Blend, Join To Previous IK Key, reference object and pivots. Planted and Sliding may both use IK Blend 1. Check whether each joins the previous IK key |

The external workflows above follow vendor documentation. Measured figures below come from single-frame, in-memory trials in Blender 5.3.1. These tests did not run Maya, 3ds Max or Unreal solvers or execute panel scripts bundled with the assets.

<a id="global"></a>

## Separate global placement, Root, COG and torso controls

Record the current frame, original channels and switches, active action, scene units, rig world matrix and effective parent spaces. Inspect collections, display transforms, axis locks, driver paths and constraint targets. Exercise verified controls one at a time in isolation and restore each baseline. During inspection leave the source unsaved, insert no keys and keep embedded scripts disabled.

| Goal | Probe | Interpretation |
| --- | --- | --- |
| Global placement | Translate a little, then test rotation separately. Identify what owns the character objects, rig, props, limb targets and poles | Predict each attached part's new world matrix as `G₁ × inverse(G₀) × old world matrix`, where G₀ and G₁ are the old and new global transforms. Track external pins separately and check for double transforms at object and bone level |
| Root trajectory | Identify the track that carries travel and heading, the exported root and its parent. Agree on in-place or moving playback and assign translation, turning and jump height by axis | Compare start, end, turns and loop seam. Check imported root motion against actual travel and watch for missing or doubled movement. The solver may separately use the pelvis as its root |
| COG placement | Leave room for elbows and knees to bend, then move sideways, down and up separately. Repeat from the opened pose and in FK | Check whether hips and shoulders travel together. Measure targets, wrists, ankles, elbows, knees, segment lengths and contacts independently. A COG control places the body. Physical center of mass requires mass distribution |
| Pelvis, chest and spine | Turn each of pelvis, chest and whole back separately. Find their pivots, then counter-rotate them | Inspect hip sockets, shoulders, neck base and each spine angle. Choose the level that gives the desired bend distribution. Equal angles about different pivots can displace the head differently |

- On an [Auto-Rig Pro](https://www.lucky3d.fr/auto-rig-pro/doc/rig_behaviour_doc.html) style rig, trace `c_pos → c_traj → c_root_master.x`. In one example both outer controls carried the whole character. The pelvis master moved the torso, while `c_root.x` could rotate the pelvis independently of the chest. `c_spine_master.x` distributed rotation across the spine. The top chest control affected the upper section. Extract Root Motion writes per-frame keys, so only inspect its source and tracks during a review.
- On a [Rigify](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) style rig, `hips` and `chest` branch under `torso`. Check `torso_parent`, each `IK_parent` and the separate pole parents. With torso follow disconnected on one rig, translating `root` by 20 mm moved all four targets but left chest and head stationary. After parenting only the left foot target to the torso, a 20 mm lateral torso move displaced the sampled left boot point by about 20 mm and the right one by 0.17 mm. Identify spaces by active weights. Indices vary.
- [MHX style rigs](https://github.com/Diffeomorphic/import_daz/blob/master/mhx_tools/mhx.py) can combine posing and deformation on a bone. Verify the handle, channels and role first. In one rig `master` carried the character, `hip` carried the torso and `pelvis` could turn separately. `MhaSpineControl` and `MhaNeckControl` gated `back` and `neckhead` in a hidden secondary collection. An 8° input on each in separate tests produced approximately 13.01° of chest rotation and 14.48° of head rotation as multiple segments contributed.

**Measure contacts in their intended frame.** Track the heel, forefoot or palm position and orientation relative to the support. For a moving platform use `inverse(platform world matrix) × world contact point`. Separate tangential slide from lift or penetration along the normal. State when evidence covers handles alone. With stretch off, moving one foot target outward along the leg by 30 mm displaced the ankle by just 0.0023 mm, rotated it 10.94° and moved the same low point on the foot mesh 24.27 mm. Check stretch too. In another test, raising the pelvis 20 mm with stretch enabled kept the left ankle nearly still while the two leg segments grew by 19.98 mm combined.

<a id="follow"></a>

## Head and neck follow switches

**Identify the reference frame first.** Turn the torso, chest, neck and head separately around the same available axis, holding everything else constant. Track world positions and orientations at the neck base, mid-neck and head, plus gaze target and actual eye orientation. Isolating rotation can still move the head in an arc. Track actual gaze separately.

| Clue | Observed response and next test |
| --- | --- |
| `neck_follow` and `head_follow` on `torso` | The [older](https://docs.blender.org/manual/en/2.81/addons/rigging/rigify.html) and [newer](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) manuals describe the head follow endpoint differently. On a generated example and a similarly structured asset, with neck at 0 and head at 1, an 8° chest turn left head orientation unchanged. An 8° neck turn rotated the head 8°. With both sliders at 0.5, turning the chest 8° rotated the head about 2°. Test `torso` as their common reference. This single-axis observation does not establish a three-axis formula |
| `head_free` on `c_head.x` | One example followed neck orientation at 1 and `c_traj` orientation at 0. Both followed the neck tip position. Test direct property switching and [Snap Head Lock](https://www.lucky3d.fr/auto-rig-pro/doc/rig_behaviour_doc.html) separately |
| `MhaNeckFollowsSpine` and `MhaGazeFollowsHead` on the armature object | In one rig, with the first property at 0, 0.5 and 1, an 8° upper-chest turn produced about 0°, 4° and 8° at the head. Setting the other property to 0 or 1 during an 8° head turn displaced the gaze target by 0 or 39.66 mm. Test the two controls independently |

**Match from a posed state.**

1. Combine a nod with a turn. Capture the evaluated controls, neck and head deform chain, eyes, attached items and contacts. Switch directly to measure the jump, then restore.
2. Switch to the new space. Working from neck to head, transform each stored control's world pose into armature pose space, then into local space using the new parent and rest axes. Compensate only writable channels and reevaluate after each step. With direct constraints check the measured output error. Correcting head orientation alone can leave a position error.
3. Compare the ends and orientations of every neck segment. In one case the head matched while the second neck segment retained 5.92° of twist. If almost all residual rotation is along the bone and a suitable tweak exists, probe a small rotation on an unlocked axis. Measure the slope of signed error, undo the probe and estimate the correction as `−initial error ÷ slope`. Stop for an unstable or near-zero slope or an out-of-range correction. In 36 compound-axis cases across three similar rigs, using local Y on the existing `tweak_spine.005` reduced peak angular error across all deform bones from 6.76° to below 0.00019°. The tweak collection was hidden by default. Check selection in the actual UI separately.
4. Inspect corrective shape keys and the neck surface. In six switches on a different structure, iterative alignment brought every deform bone endpoint below 0.0021 mm of error and every rotation below 0.0025°. Among 2,404 nearby head and neck vertices the largest displacement still reached 3.71 mm. The largest neck corrective value change was about 0.404. Maxima can come from different poses. Keep the discrepancies and trace which local channels feed the drivers. Move the new reference a little to verify follow, then test the reverse from another pose. Restore the original channels and switches and inspect the entire rig and sample points. Check adjacent frames, curves and added compensation separately for continuous animation.

<a id="fbik"></a>

## When to use Full Body IK

Plant the feet and pull one hand outward. Observe pelvis, chest and opposite side. An arm stretching or a shoulder following only establishes local response. A common parent can also move several controls together. When different chains need to share the adjustment, identify which bones participate in the same solve and compare identical inputs.

**Maya HumanIK**  Start from a valid character definition and enter the Maya HumanIK control rig. Build and test Unreal Engine Control Rig independently in its host. Move a wrist in Body Part mode, then repeat in Full Body mode, comparing torso and planted feet. Selection isolates an effector. The modes also determine which controls are keyed. Check [Pin Translation and Pin Rotation](https://help.autodesk.com/cloudhelp/2025/ENU/Maya-CharacterAnimation/files/GUID-735DF85A-331C-4049-8C70-E53EFCDB4B73.htm) separately. Use [IK Blend T/R](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-D747B5B4-9C15-4770-8B01-2AD8ED0921DA) to weight IK and FK for position and orientation. During retargeting inspect [Pull and Stiffness](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-EB2A8BB0-801E-4251-8C4C-09986049CCBB) for long reaches and resistance elsewhere. Record synchronization and contact intervals. Leave baking out of an inspection.

<a id="hik-static"></a>

**Saved scenes.** The [offline reader](workflow.en.md#maya) traced eight ASCII files shipped with Maya 2027. Five animation examples connect IK and FK inputs from one control set to a common solver and skeleton output. One has 26 IK and 55 FK inputs and 495 channels on 55 joints. Four related examples each have 28 and 62 inputs and 558 channels on 62 joints. These counts describe the samples only.

All three MotionMaker resources include character and solver nodes. The equine file also declares a control set. None showed the same IK and FK handle declarations or matching direct joint outputs. Locate the actual control layer and any external references before planning edits. A filename, solver or control set alone cannot confirm that a rig is poseable. No Maya session, license access or motion test was involved.

**Unreal [Control Rig Full Body IK](https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine)**  Use it for multi-point contacts and procedural adjustments on top of an incoming pose.

1. In a Control Rig with the required plugin enabled, connect FBIK to Forwards Solve. Choose a common solve root, often the pelvis. Assign effector bones for both feet, the reaching hand and the head if needed. Feed each from a control's Get Transform in a consistent space. Initialize from the input pose and convert external world targets into solver space.
2. Secure support points first, leaving unrelated joints free. Position Alpha and Rotation Alpha weight target position and orientation. Strength Alpha affects relative pull between competing targets. Pin Rotation sets the reference for the end bone's rotation. Measure residuals even at full weight.
3. Establish a baseline with Pin to Input holding the incoming solve root position and rotation. Compare Free or Pre Pull. Vary pelvis position and rotation stiffness, joint preferred angles and axis limits independently. Check for bones to exclude. Record Allow Stretch and iteration count. Pull Chain Alpha partitions at branches. Compare enabled and disabled states on complex chains.
4. From the same input pose test one hand, then both feet plus the hand, then add the head. Move beyond reach and release the hand target. If needed compare restarting from the input pose with carrying over the previous solution. Record sole slide, palm error, root displacement, knee bend, segment lengths, orientation and solve time. When contacts conflict, prioritize required supports, relax secondary targets or shift the body and list remaining errors.

<a id="handoff"></a>

## Handoff between hosts

Record the editable native project's version, animation source, frame rate, units, axes, reference pose, bone mapping, owner of the root track, contact spaces, switches and reset procedure. List native controls, evaluated skeletal pose and what the destination actually reads separately. For authorized production exports, bake only to a delivery copy and reimport to compare trajectory, turning, contacts and neck motion. For an engine also check [Root Motion](https://dev.epicgames.com/documentation/en-us/unreal-engine/root-motion-in-unreal-engine) extraction and application. Verify native panels, solvers and animation layers in their own host. Report documentation, measured probes, continuous animation, destination playback and human acceptance separately.
