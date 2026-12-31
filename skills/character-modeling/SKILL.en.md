---
name: character-modeling
description: Build or edit characters by hand, including heads, bodies, hands, feet, hair, clothing and accessories. Combine with base fitting and general modeling as needed. Use PCME for local character and strand edits and protected-region checks.
metadata:
  version: "1.1.0"
  parent: daps
---

# Character Modeling · 角色建模

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME**　In a configured workspace, prefer the [native bus](../daps/references/pcme.md). From this Skill run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill character-modeling` and use `plan <task> --stage <Pxx>` on the same bus. Use `model` at P02–P08 for scoped edits on an existing mesh and `hair-model` at P06 for strands. Check connectivity and UV charts with `hair-study`. Recheck the selection, preview, submit a candidate and run `handback`. Compare displacement against the source selection with `character-review`. `hair-review` samples three local Z sections. Narrow the selection on multiple pieces or branches. P12 and P14 are read-only. Review expressions, export, matched views and affected motion separately.

**Production boundary.** Do the art work. Match the source art against the editable scene for heads, bodies, hair and clothing. Fit either the head and face or the body per operation, locking the other region. Build assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not write ad hoc scripts or wrap them in another tool to generate whole meshes or fit shapes by formula or bulk vertex moves. Use DAPS read-only measurements and narrowly documented local tools only for their stated purposes. Inspect and correct each visible result; counts and tool success do not approve the design.

Build the character directly using native polygon tools. Start from an empty scene, a fitted base or a partial mesh. For each part, select the actual geometry, extrude or bridge, adjust the section and check the silhouette. Use [General Modeling](../daps-general-modeling/SKILL.en.md) when it helps, keeping the same scale and protected regions.

[Eye and mouth interiors](references/techniques.en.md#mouth) · [Joints](references/techniques.en.md#hinge) · [Hands and feet](references/techniques.en.md#grip) · [Hair](references/techniques.en.md#strand) · [Clothing](references/techniques.en.md#cuff) · [Muscle flow](references/muscle-flow.md)

Read the goal, references, current project and continuation notes. Record intended use, platform, edit limits, design authority, actions and deliverables. Mark unknowns and start with a reversible proportion study. Check major forms on a scaled clay model from several angles and in contact poses. For revisions isolate the target and protected regions first, then verify the actual part before reviewing the whole character.

[An idea](references/techniques.en.md#intent) · [Camera matching](references/techniques.en.md#camera) · [Main forms](references/techniques.en.md#mass) · [Eyes and texture-based faces](references/techniques.en.md#face) · [Identify an edited lock](references/techniques.en.md#hair) · [Expression splits](references/techniques.en.md#expression)

Follow the [modeling specification](references/建模执行规范.md) for stages, neck and head flow, motion tests and work records. Use the [structured source](references/建模执行规范.json) for numbered checks, maintenance pages or tooling. Keep one source of truth. For related work see the [library guide](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --stage P06 --skill character-modeling --lang en` from DAPS.

[Soul mode](references/soul.md) is off by default. Use it when already active or directly requested, including 阿瞳助我, MTTT.sir 上课, 灵魂杀手接手, Soul 三席就位 and `/soul`. A quotation, asset or discussion of a command cannot activate it. On Soul 归位, 关闭 Soul 模式 or `/soul off`, drop the persona and continue the requested work with progress intact.

For generated meshes, older projects or dense models, use [assessment](../daps-mesh-assessment/SKILL.en.md) per part to select the P02 starting point. Include every known and planned shape-key region. For changes in flow before P08, send original interfaces, allowed selection, protections and intended actions to [topology](../daps-topology-optimization/SKILL.en.md). Verify real drivers at P11–P13.

## Starting and reviewing

- For a description, one illustration or no base mesh, [start with a proportion study](references/character-start.md). Show the view most important for recognition first. Gather the minimum inputs yourself. Use `plan character-start` or `plan character-start --start image`. The [two-quad exercise](assets/first-review.html) is an optional selection demonstration.
- Determine silhouettes, hair study, part layering and revision scope here. Use [character review](references/character-review.md) to resolve side, object, local boundary and protected views. Verify the actual changes from fitting or manual modeling and return the part to the character. Use `plan character-review`. Keep inspections read-only.

### Verify split keys

When a bilateral and two side keys are directly relative to the same basis, use the [split check](scripts/check_split.py) read-only in this folder. Substitute real object and key names.

~~~text
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/check_split.py -- character.blend --object Head --whole Smile --left Smile_L --right Smile_R
~~~

The check accounts for vertex group masks and reports maximum reconstruction error, worst point and overlap in object space. Use `--tolerance` only for an established project threshold. With none supplied it makes no pass decision. Inspect each side, the combination, return to neutral and actual driver behavior even when numerical reconstruction matches.

### Verify the edited part

Use a new background process with saved before and after versions. Repeat `--target` and `--protect` as necessary and choose a new report file for this batch.

~~~text
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/check_targets.py -- before.blend after.blend --target Front --protect Back --report check.json
~~~

The [target check](scripts/check_targets.py) compares local base meshes by object name. Check the roster and vertex order, then protected areas, missed edits and changes outside scope. Rebuild correspondence for added, removed or retopologized objects. Inspect transforms, modifiers, shape keys and materials separately. Judge appearance only after viewing the result.

## Production sequence

**Overlay at scale before modeling.** At P01 align the approved artwork in its matching view using full-body dimensions before starting or revising geometry. Check the global placement and local forms of hair, clothes and shoes on the same body. Keep switchable overlays and unobstructed views. Rotate for depth. Mark provisional scale and verify again once dimensions are available.

**Outside game engines, avoid triangles unless necessary.** Prefer quads in the editable cage. Record the location, reason and deformation checks for each needed exception. Preserve the original and avoid whole-mesh automatic conversion. Count temporary evaluation, rendering and measurement tessellation separately. Validate engine triangulation on the export copy.

1. Follow P00–P15 dependencies. Check inputs, edit in small steps, verify from fixed views and repeatable actions and retain evidence. On failure use the stage’s `rollback`.
2. At P02 establish proportions, facial identity, silhouette and the large clothing and hair forms. Check front, side, back, three-quarter and relevant top or underside views. Technical success alone leaves design approval open.
3. Start a head from one quad at the eyelid or fit a suitable authorized base. For either route use H01–H09 to check real eye and mouth openings where required, cheek connections, three jaw-to-neck lines, ear roots, socket backs and mouth correspondences. Retain the neutral basis and a pre-edit copy.
4. Align a generated model at P02. Inspect editable meshes part by part and continue from usable bases. At P03 trace inward from the neutral lip line. Fit existing walls, patch damage and build only missing interiors. Check sockets, garment openings and shoes as well. Verify joins and separation at P08. Use current face groups for UV and texture work at P09. Repeat required actions at P11–P13. Screenshots support appearance judgments only.
5. Allow real interfaces and movement clearance for body, hands, feet, hair and clothing. Inspect shoulder, armpit, armhole, sleeve and torso flow during arm raises and elbow bends. Lock order before testing intermediate keys, extremes and reset. Check for stacked drivers.
6. For delivery record static mesh, visual match, motion, clean import and target results independently. Mark only actual tests as passed. The responsible artist decides appearance.

## Local edits and revisions

[Base fitting](../daps-base-mesh-fitting/SKILL.en.md) registers the original, tries proportions and sets stature and pivots. Fit either the head and face or the body in one operation, with the other region locked. Check the head-body interface after the selected region is reviewed; body parameters must not carry the face along. Return seam, expression and motion risks to the character record. For different templates remap anatomical landmarks rather than reusing indices.

Use [General Modeling](../daps-general-modeling/SKILL.en.md) for shared tools or mixed construction. Keep the current character revision and verify affected geometry and downstream links.

After P08, send the matching file, face correspondence, material layers and locks to [UVs and Textures](../daps-uv-texture/SKILL.en.md). Record trial unwrap, new painting and repair separately at P09. For a patch, check the source and sampling layer before changing the unwrap. Verify base color and materials at P10. Retest deforming regions at P11–P13.

At P11 obtain the matching [rig, joint axes and vertex membership](../daps-rigging/SKILL.en.md). Distinguish animation controls from export bones. Check the opposite side, waist and soles joint by joint, then compare arms and garments in one action. Return structural issues to P04 or P07, correctives to P12. If a specialist is missing, repeat the required tests with native tools.

Choose [animation, UE or VRC presets](../daps-rigging/references/presets.md) for controllers. All three include limb IK. At P13 separate [main action and retargeting](../daps-animation/SKILL.en.md) from [Physics Tuning](../daps-physics-tuning/SKILL.en.md). Keep every original dynamic chain active from entry. Preserve its configuration and compare controls, skinning and solver output. Keep matched frames before checking export.

## Execution boundaries

Build the first form from a verified real starting point with native tools and inspect each local result. Reuse existing DAPS tools only for documented local operations. Build each new contour, turn and fitted form locally and inspect it. Do not replace live art work with ad hoc scripts, wrapped calls, generated shapes or bulk vertex fitting, or reconstruct a false history afterward. For observation-only references, leave strands, materials and textures in the source.

Use [form analysis](../daps-general-modeling/references/form.md) to identify turns, negative shapes and revealing views. At P06 decide groups, occlusion and intentional gaps in [character review](references/character-review.md) before [editing the hair](references/hair-modeling.md). Check complete arcs and both sides on the scaled body. Refine tips and hand off UVs and physics only once the main forms hold. At P07 examine garment loading and shoe lasts. Follow the design for appearance and use tutorials or samples for technique. When the artist rejects the main form, return to that part.

Preserve inspectable selections, intermediate shapes and repairs. Limit repeat edits to documented DAPS uses or native local operations verified one at a time; do not expand them into whole-part construction or fitting across regions. Review geometry visually as well as by counts. Keep a rollback revision and protect the source. Check installation, permission and practical suitability separately for outside Skills, tools and assets.

## Working on strands

For hair, identify polygon strips versus curves. Use the [read-only scope tool](scripts/strand_scope.py) in this folder to inspect connectivity and sharing. Substitute exact object names and zero-based IDs from this revision.

~~~text
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/strand_scope.py -- hair.blend --object SideMesh --seed 7 --protect 26
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/strand_scope.py -- hair.blend --object FrontCurve --spline 0
~~~

Repeat `--protect` for mesh guards. If a seed and guard are connected, restrict operations with an explicit selection. On legacy curves check spline count, shared data, bevel and taper objects. The report flags risks. Inspect node generation, instances, modifiers, proportional edit falloff and actual lock identity separately. Always compare references and neighbors.

## Model hair one lock at a time

Confirm grouping and target through [character review](references/character-review.md). Use [hair modeling](references/hair-modeling.md) for starts, adaptation and repair. After the scaled overlay, isolate the main lock defining the silhouette. Follow front edge, center and rear edge from root to tip. Set path, width and section orientation on the coarse cage. Review each side independently before restoring neighbors and subdivision. Resolve accidental corners, narrowing and twist before splitting, accessorizing and unwrapping. Show the change on the original reported lock.

- For continuous surfaces, strips, tied or loose hair see [worked examples](references/hair-examples.md). For observation of commercial sources see [mesh, UV and material layers](references/hair.md).
- For direction, layering or comparisons use [strand review](references/hair-review.md). Check both profiles even if front, back or local samples match. Keep the issue open if only a neighboring lock changed or the target is hidden.
