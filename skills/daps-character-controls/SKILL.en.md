---
name: daps-character-controls
description: Compare rigging, full-body, spline, picker and face capture workflows across hosts. Build or inspect animator-facing Blender character controls, handle visibility, IK goals and poles, IK/FK matching, space switches, expression sliders and linked offsets. Diagnose selection failures, switching pops and incomplete resets.
metadata:
  version: "0.3.0"
  parent: daps
---

# Character Controls · 角色控件

P11 `controls-check` reads pose evidence with `pcme rig --revision R --query pose`. Check poles, constraints and reset in the original host.

**PCME 1.2.0+**　Use the [native adapter](../daps/references/pcme.md) first. From this Skill directory run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-character-controls`. Use the same prefix through `bus.py` for each command below. Check the scope with `plan controls --stage P11`.

Run `pcme status`, confirm the project and permissions, and set `$v` to the returned `revision`. Refresh it after a selection or project change. At P11 use `pcme rig --revision "$v" --query bones` to identify the actual bones, then check targets and pole vectors.

For an authorized trial, set `$steps` to a JSON array string containing only `pose_fk`, `pose_ik` and `pose_switch` steps. Include `tool`, `version` and `params` in each step. Preview with `pcme edit --revision "$v" --task controls --stage P11 --rig-steps "$steps"`. Check residuals, elbow and knee direction, switch continuity and reset. Replay the saved pair before visual review.

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME 1.1.0+**　For a sculpted rig use the [native P12 checks](../daps/references/pcme.md#原生雕刻与形态键迁移). Read `pcme sculpt --revision "$v" --query keys` before baking, then run `key-compare` on the complete saved pair. Require `sculpt_lineage` for changed topology. Review key deltas, skinning and posed motion separately. P12 is read-only and leaves artistic approval to the artist.

For rig behavior consult [body, neck and head](references/body.en.md), [contacts and reach](references/flex.en.md#multi), [fingers, props and spaces](references/hands.en.md), [face and gaze](references/face.en.md), [flexible and secondary controls](references/flex.en.md) or the [picker](references/picker.en.md). Use [channel probes](references/channels.en.md) for cross-rig outputs, combinations and shapes. Separate actual input, solved pose and surface. A still frame cannot establish animation continuity.

Identify the handle, the intended follower and the contact or body part that must stay put. Reproduce the supplied pose before changing the interface.

- For advice only use [controls-route](references/techniques.en.md#route). Start with the [interactive guide](references/routes.html) or [route specification](references/routes.en.md). Choose by project, host, existing assets and delivery. State one acceptance test and any unverified interface. No scene access is needed.
- Use [controls](references/techniques.en.md#layout) to build or organize the animator interface on a separate copy. Preserve source animation, shape keys, weights and export hierarchy.
- Use [controls-check](references/techniques.en.md#response) for reference study or diagnosis. Inspect without saving poses, inserting keys or executing scripts embedded in assets. For Maya ASCII, [trace HumanIK wiring offline](references/workflow.en.md#maya) without launching the host or checking out a license. End an inspection request with evidence and proposed remedies.
- Rigging & Skinning owns joint placement, skin weights, basic chains and export. Animation owns timing and contact events. Physics Tuning owns simulation. This Skill maps artist input to evaluated output. Connect face handles to existing channels. Refer missing expressions to Character Modeling and 2D parameters to Live2D.

## Learn from references

For limbs, poles or IK/FK, start with [recognizing and testing limb controls](references/ik-fk.en.md). Compare established layouts with the source rig. Check the visible widget, pivot and active input separately. Verify switch polarity through isolated motion, then measure the elbow or knee, effector orientation and twist outputs.

Compare the requested asset library and local project references. Use the [workflow](references/workflow.en.md) to distinguish source armatures, animation controls, solver mechanisms, deformation and accessories. Group related rigs by generator or lineage. Trace one real input to the final wrist or another output and compare it on a different rig. Capture defaults, useful ranges, axes, spaces, access and protected regions. Keep source assets, custom widgets and embedded scripts in their original projects.

## Build and verify

Work with native Blender operations and verified DAPS tools. Reuse available local widgets. Never substitute bulk scripted mesh creation or vertex edits for art work. Test one chain first. Check the silhouette of each handle, side, selection highlight, visibility and occlusion at working zoom. Deliver a reopenable copy, a selection path, allowed axes, reset instructions and same-pose evidence. Separate handle motion, evaluated output, visual contact and artist approval.
