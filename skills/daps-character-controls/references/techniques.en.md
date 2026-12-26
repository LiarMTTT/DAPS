# Character Controls · 角色控件

[简体中文](techniques.md) · **English** · [Skill](../SKILL.en.md)

<a id="route"></a>

## Choose a control system by deliverable

**Task** `controls-route` **Stage** `P11`

**Procedure** Identify the shot or runtime, current rig and destination. Read the offline route map. Select core and optional controls. Distinguish the authoring rig, solver, capture signals, channel semantics and runtime behavior.

**Check** Give a primary route, a conditional alternative, an input-to-output path, one reproducible acceptance test and any unverified handoff. Keep reference documentation, analogous rigs and direct tests distinct.

**If it fails** If the host or mapping is uncertain, compare the viable routes with stated assumptions. Keep this planning step read-only. Switch to a separate control inspection only if requested.

**Local files** [routes.md](routes.md) · [route.py](../scripts/route.py)

**Research records** [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01)

<a id="layout"></a>

## Design the interface from the intended grip and follower

**Task** `controls` **Stage** `P11`

**Procedure** Trace the input, constraints or drivers and final deformation. Check shared goals and existing switches. Separate master, torso, limb, digit, face and accessory groups. Give reach, orientation and pole direction distinct controls. Evaluate offsets before reach limits. Preserve neutral, asymmetry and combined inputs for expression sliders.

**Check** Replay the original action at the new control's neutral value. Move one input and inspect the end effector, opposite side and protected regions. Confirm selection and axis readability, save the copy and reopen it.

**If it fails** Restore the baseline and inspect stack order, space conversion and double transforms. Check reach before adding a solver or touching rest bones, weights or actions.

**Local files** [workflow.md](workflow.md) · [add_offset.py](../scripts/add_offset.py) · [body.md](body.md) · [hands.md](hands.md) · [face.md](face.md) · [flex.md](flex.md) · [picker.md](picker.md)

**Research records** [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-D-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-pro-01)

<a id="response"></a>

## Inspect selection, matching and reset without saving

**Task** `controls-check` **Stage** `P11`

**Procedure** For offline analysis, keep the host closed and avoid license access. For Maya ASCII, trace HumanIK input, solver and joint links on one character and stop. When motion tests are permitted, inspect visibility, collections, solo, selection, locks, constraints and drivers. Record world poses and vary one input. Compare the effector, bend plane and neighbors. Do not key or save.

**Check** Offline, flag ambiguous names and references, match slots and mark the graph unevaluated. In a motion test, switch back on the same frame. Check adjacent frames and restore the evaluated starting state, including keyed values. Record displacement, angular error and unintended motion. Label untested handles as inventory only.

**If it fails** Check influence, property switches, targets and stack order if the output stays still. Use the last reliable pole for a nearly straight chain. Report unresolved add-ons, drivers or linked assets without changing the source.

**Local files** [workflow.md](workflow.md) · [ik-fk.md](ik-fk.md) · [inspect_controls.py](../scripts/inspect_controls.py) · [inspect_maya_ascii.py](../scripts/inspect_maya_ascii.py) · [probe_limb.py](../scripts/probe_limb.py) · [channels.md](channels.md) · [probe_channels.py](../scripts/probe_channels.py)

**Research records** [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)
