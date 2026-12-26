---
name: daps-character-controls
description: Compare rigging, full-body, spline, picker and face capture workflows across hosts. Build or inspect animator-facing Blender character controls, handle visibility, IK goals and poles, IK/FK matching, space switches, expression sliders and linked offsets. Diagnose selection failures, switching pops and incomplete resets.
metadata:
  version: "0.2.0"
  parent: daps
---

# Character Controls · 角色控件

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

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
