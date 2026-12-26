# Picker, mirrored selection and same-frame recovery

[简体中文](picker.md) · [Routes](routes.en.md) · [picker.py](../scripts/picker.py)

## When to add a panel

Review original selection sets, bone collections and existing UI. Add named groups for repeated picks, multi-character shots or repeated swaps. See [mGear Anim Picker](https://mgear4.readthedocs.io/en/master/animPickerUserDocumentation.html) for a graphical layout reference. On Blender copies the included session tool supplies a small independent layer. It installs no add-on and leaves embedded character scripts alone.

## Animator workflow

1. On an authorized local copy, open this skill's trusted `scripts/picker.py` in Blender Scripting. Check its source and run once. Leave unrelated scripts disabled. Select one rig in Pose Mode, press N and open DAPS. For inspection alone use the [offline probe](channels.en.md) instead of loading tools into the source.
2. Select a group such as left hand IK and elbow pole. Choose **L Hand** from the menu and click **Assign**. It records those names. Replace or overlap groups as needed. Sides belong to the character. Sixteen slots cover face, eyes, head, chest, center, root, both arms, hands, legs, feet, a prop and extras.
3. Click to replace or Shift-click to extend. **Mirror selection** uses [Blender side naming](https://docs.blender.org/manual/en/4.5/animation/armatures/posing/selecting.html) and requires a reversible partner for every name. Assign center or asymmetric sets manually. Mirroring selects bones only and leaves animation and poses intact.
4. **Capture** stores selected local translations, active rotations and scales on the current frame. Turn Auto Key off. After a test, reselect the exact same group and use **Restore**. It does not restore properties, constraints, other objects, animation or the entire scene. Restore altered IK, space and face properties separately, then verify solved bones and surface. The frame may start in a posed state.
5. **Save as** writes a new JSON file with `schema` and `groups` only. **Load** validates names before replacing this rig's groups. Transform memory is session-only. Reload groups after reopening. Check role equivalence before sharing across rigs. Re-capture after editing the rig, since identically named replacements with identical rest signatures may be indistinguishable.

## Failure and review

- In Blender 5.3 pose and data hiding can differ. Combine pose visibility with effective collections, object and collection selection and bone locks. Older versions lacking a pose hide flag fall back to the bone. If a hidden or locked selection remains, inspect and clear it explicitly before the next transform.
- Stop on changed frames, subframes, time mapping, rest data, rotation modes, Auto Key, a changed locked axis or an edited axis-angle rotation. Restore on local objects without overrides. Recheck the entire recorded set after evaluation. If a coupled channel changed, the tool rolls back the attempted restore. Reopen a working copy if drivers still override the result.
- Seven existing rigs passed headless group, mirror, extend, group-file and same-frame tests. A separate eye fixture covered hidden selection, residual locks, dependent-channel rollback and time remapping. Occlusion, click ergonomics, mGear UI and cross-host compatibility require their own review.
