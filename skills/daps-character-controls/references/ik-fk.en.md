# Recognizing and testing limb controls

[简体中文](ik-fk.md) · [Inspection and setup](workflow.en.md) · [Character Controls](../SKILL.en.md)

## Start with the animator's intent

For a swing or a kick, try successive FK rotations. For a planted foot or a hand on a wall, try an IK goal. For a grip, identify which space the hand should follow. The displayed widget, pivot, editable channels and driven joint can all differ.

| Role | Common visual cues | Isolated test |
| --- | --- | --- |
| FK upper and lower segments | A ring and axial line, or a box along the limb. The ring may sit halfway down the segment | Turn the second segment. The elbow or knee stays put and the wrist or ankle describes an arc. Rotate the first segment to test inheritance |
| IK hand and foot | Palm or sole outline, double loop or cube | Move the goal inward. Check the tip, middle joint and opposite side. Test orientation separately, including custom wrist and foot pivots |
| Elbow and knee direction | Offset sphere, diamond, cone or an arrow near the limb base | Bend first, then orbit the external pole or turn the base. Measure tip drift and change of bend plane. Test elbow and knee pinning separately |
| Heel, ball and toe | Cursor, arc, socket or reverse-foot controls besides the main outline | Track landmarks at heel, ball, toe tip and both sides while rolling or banking |
| Modes and selection | Gear, sidebar, object property, collection or picker | Check sides, IK/FK, tweaks and mechanisms. Color can mean side or function. Check two working views, occlusion and access |

[Rigify limbs](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) can use axial rotation or a classic pole. The [mGear arm](https://github.com/mgear-dev/mgear/blob/master/release/scripts/mgear/shifter_classic_components/arm_2jnt_01/__init__.py) can use boxes for both FK and IK, with a diamond up-vector. [Epic control shapes](https://dev.epicgames.com/documentation/en-us/unreal-engine/control-shapes-and-control-shape-library-in-unreal-engine) support display offsets, shape and color changes. Keep equivalent handles consistent, de-emphasize inactive sets and give switches and resets an accessible location.

## Map a rig

1. Use the [inventory](workflow.en.md) to identify the armature and bound meshes. Trace one control through constraints and drivers to the evaluated chain and deformation. Pair object and bone names. Look for invalid targets, unexpected parent gaps, muted drivers and unresolved scripted dependencies. Leave source assets intact.
2. `visible_shapes` accounts for bones and collections. `potential_handles` also filters by active view layer, object visibility, selection locks, custom shape display and scale collapsed on all axes. Check local view, occlusion and actual selection separately. A hidden widget source object may still supply the displayed shape.
3. Inspect `motion_settings` and driver paths. Treat these conventions as leads and verify both endpoints, side suffixes and allowed axes.

| Clues | Candidate owner | Responses observed in examples |
| --- | --- | --- |
| c_ controls | ik_fk_switch on c_hand_ik.l or c_foot_ik.l | 0 IK, 1 FK. c_forearm_fk.l rotated on local Z. The two hand controls could share a widget. The roll cursor used X for heel/toe, Z for banking and c_foot_01.l controlled the ball |
| ORG, MCH and DEF | IK_FK on upper_arm_parent.L or thigh_parent.L | 0 IK, 1 FK. With pole_vector off, test base Y rotation. With it on, test the external sphere. Check IK_parent and pole_parent separately. Check the FK collections after switching |
| .fk and .ik with Mha fields | MhaArmIk_L or MhaLegIk_L on the armature object | 0 FK, 1 IK. Trace foot.ik.L to ankle.ik.L. Separate the ball pivot of foot.rev.L from the toe tip of toe.rev.L. Inspect local limits |
| Separate target rig or metarig | Look for other objects and available constraints | For IK alone, test goals and poles. Keep a bare armature as a structural reference |

[Native Maya IK Blend](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-8B0B343A-B00A-427C-8C79-E2B9008C4A88) and [Auto-Rig Pro](https://www.lucky3d.fr/auto-rig-pro/doc/rig_behaviour_doc.html) have opposite switch polarity. Custom interfaces can remap either.

## Isolate inputs

Run [probe_limb.py](../scripts/probe_limb.py) in a disposable background process with isolated preferences, temporary paths and cache. Replace these names after inventory. The three output bone heads represent shoulder/elbow/wrist or hip/knee/ankle. Only supply verified inputs. The probe temporarily changes those channels, restores them and exits without keying or saving.

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 source.blend --python scripts/probe_limb.py -- --rig Rig --chain ORG-upper_arm.L ORG-forearm.L ORG-hand.L --watch DEF-hand.L --watch ORG-hand.R --ik hand_ik.L --fk forearm_fk.L --fk-axis X --pole upper_arm_ik_target.L --swivel upper_arm_ik.L --switch-owner upper_arm_parent.L --switch-property IK_FK --out limb.json
```

- Use a bone name, `@object` or `@data` for `--switch-owner`. Set `--values 0 1` to the actual endpoints. For fixed IK omit both switch and FK arguments. Use `--output-rig` for a separate armature and repeat `--watch` for deform or opposite-side bones on that armature.
- Test inward IK displacement and local FK rotation independently at each endpoint. The default `--inset .03` takes 3% of the start-to-tip distance. `--degrees 6` accepts a signed angle. Pole and swivel tests first draw the goal inward. Check the achieved input when constrained. Test partially locked translations, axis-angle inputs and unfamiliar multi-segment chains separately.
- Compare the three same-frame `passes`, the final difference in `last_change` and whole-rig `reset_max`. Investigate ordering, drivers or cycles if the result keeps changing. With unit system NONE, millimeters assume scene scale. Include relative limb length. These channel probes do not establish selection quality or pose matching.
- Compare `requested_world_mm`, `input_world_mm` and `input_vector_error_mm`. Equal lengths can hide a direction error. With Local Location off and no effective direct constraint, convert from pose to local space. A Child Of with a missing target can still appear in the constraint stack. For `translation_mapping` set to `fixed_parent_estimate`, verify the displacement vector first. Resolve material input errors before interpreting the joint response.

## Matching and contact

### Identify which controls are written

On the Basic Human rig generated by the Rigify bundled with Blender 5.3.1, the left side of the single-frame Snap label identifies **the controls being written**. The right side names the source pose. This was checked on both arms and legs with both pole modes. Inspect actual writes on other versions and custom panels.

| Current source | Next controls | Single-frame Snap on this rig | After matching |
| --- | --- | --- | --- |
| FK | IK | `IK→FK` aligns the IK target and bend direction to the FK result | Change `IK_FK` from 1 to 0 |
| IK | FK | `FK→IK` aligns the FK chain to the solved IK pose | Change `IK_FK` from 0 to 1 |

Both operators leave the slider unchanged. Record both control sets, the joints and the deform chain before matching. Check which inputs changed after Snap, switch modes and compare the outputs. Exercise the newly active controls and restore them. Report channel-only evidence separately. Keep embedded scripts in unfamiliar files disabled.

### Verify the new output

- **FK to IK**. Capture the evaluated chain, orientation, deformation and parent transforms. Account for the rest offset between control and output, then convert into the control's actual local frame. Check non-local translation, Child Of inverses, wrist pivots, foot roll and toes. Use the middle joint's offset from the start-to-end line to place the pole. Near extension use a stable previous direction or a known rest bend. [Maya pole flipping](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-73C8C5B2-B0F8-4B96-9BB3-8AD257747E3D)
- **IK to FK**. Repose and reorient the limb before testing the return. Convert from the proximal joint out, evaluating between steps. Check available FK scaling if the solver scales segments. Respect wrist limits and quantify the twist-bone change if the forearm takes up excess rotation.
- **Space switching**. Preserve the world pose, compensate in the new parent space, then move a parent to verify the new behavior. Test goal and pole separately. Distinguish blending, frame matching and range baking. Check surrounding frames and curve continuity on animated data. [CloudRig](https://studio.blender.org/tools/addons/cloudrig/rig-ui) · [Epic space switching](https://dev.epicgames.com/documentation/unreal-engine/reparent-control-rig-controls-in-realtime-in-unreal-engine)
- **Failure records**. One ankle was within 0.033 mm while the knee moved 23.49 mm. Correcting the available IK base scale reduced knee error to about 0.69 mm. Another limb still showed 2.09 mm of knee drift with the same combined length. Measure each segment, the bend plane and twist separately. Choose tolerances by scene scale and shot. Never turn a measured correction into a preset.

## Cases worth separating

- **IK input moves a wrist during FK**. Compare the shoulder or hip transform first. In one rig, moving the hand target inward by 14.87 mm rotated the shoulder 0.48°. The new shoulder matrix times the old shoulder inverse predicted the 4.62 mm wrist displacement to within 0.01 mm. Preserve the feature and test the FK follow option.
- **The shoulder moves while matching**. If the hand target drives the shoulder control's parent, record the evaluated shoulder and arm before matching. Place the target, restore the shoulder orientation in the new parent space using its unlocked animator control, then solve the pole or swivel. Verify the shoulder, limb, twist, torso, other side and reset. On one rig across 12 poses this reduced maximum elbow drift from 25.39 mm to 0.042 mm. Check the additional shoulder rotation across time separately. Report residuals if there is no writable control.
- **Stretch seems unchanged**. Move the goal through the reach boundary, tracking the handle, constrained target and measured segment lengths independently. One example limited the target to 103.5% at the lower setting, so testing 102% missed the effect. Another kept the segments at rest length with the target limit released. Never use those ratios as production defaults.
- **One side behaves differently**. Equal signed local rotations may yield different poses. Reflect the relative transform through the character's symmetry plane, accounting for rest axes. Compare the achieved IK pose first, then the FK result and signed limits on each side. Preserve the original limits.
- **All positions match but twist jumps**. Axial twist can leave both endpoints in place. Compare segment, wrist and twist-bone quaternions. Where additional rotation constraints exist, measure the angular response to a small input and compensate only through free channels. Report an unresolved mismatch if it moves to another deform bone.

Deliver a control map, axes, responses at each endpoint, parent spaces, contact and reset evidence. Distinguish custom matching, built-in operators, sequence checks and artist acceptance.
