---
name: daps-general-modeling
description: General polygon modeling for standalone objects, props, environments and hard surfaces. Fill gaps in any modeling workflow or combine with other Skills on the same asset. Use PCME to preview a local edit and measure silhouette sections.
metadata:
  parent: daps
  version: "0.6.0"
---

# General Modeling · 通用建模

On PCME 1.6.1 use `pcme tools --revision R --task foundation` for precision, object, mesh and shape tools. Read `pcme display --revision R` and use `pcme scan --revision R --layers all` for depth checks. Preview edits via `pcme foundation --revision R --task mesh --stage P02 --tool precision --params <JSON>`.

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME**　In a configured workspace, prefer the [native bus](../daps/references/pcme.md#english-quick-reference). From this Skill run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-general-modeling` and use `plan <task> --stage <Pxx>` on the same bus. Use `mesh` on an existing project. Check revision, scale, selection and locks, preview the edit on a copy and replay the submitted candidate with `handback`. `shape-review` samples fully selected triangles at three local Z levels and separates outer span from covered X width. Check silhouette, clearances and interfaces in matched views. Keep one writer when combining Skills.

**Production boundary.** Do the art work against references and the editable scene. Build assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not write ad hoc scripts or wrap them in another tool to generate whole meshes or fit shapes by formula or bulk vertex moves. Use DAPS read-only measurements and narrowly documented local tools only for their stated purposes. Inspect and correct each visible result; counts and tool success do not approve the design.

Use this Skill for complete objects, local modeling or any geometric work left open by another Skill. A prop, piece of furniture or building needs no character setup. For mixed projects, share the scale, revision, boundary and protected geometry with [Character Modeling](../character-modeling/SKILL.en.md). The character specialist builds the character directly.

[Main forms](references/techniques.en.md#block) · [Cuts](references/techniques.en.md#cut) · [Profile checks](references/techniques.en.md#form-proof). From DAPS use `python -I -B -X utf8 scripts/bus.py kb --task mesh --lang en`.

Inspect the artwork and the actual project first. State the change, what must stay fixed and the revealing view in one sentence. Stop at diagnosis for a diagnosis-only request. Use [Blender access](references/blender.md) for a live scene. Leave the mouse and keyboard with the artist.

For extensive damage or uncertain cost first use [model assessment](../daps-mesh-assessment/SKILL.en.md). For density or deforming loops let [topology](../daps-topology-optimization/SKILL.en.md) define a sample, protections and retest. Rebuild local interfaces, volumes and surfaces by hand, retaining intermediate states. For calibration on one template use [base fitting](../daps-base-mesh-fitting/SKILL.en.md). For low-poly anatomy, volume changes, end rings and three- or five-valence poles separate observation from independent practice per [muscle topology](../character-modeling/references/muscle-flow.md).

## Ground rules

**Overlay the reference before editing.** Align the original in the matching 3D view and check sides, units, pose, landmarks and outline before the first polygon or vertex move. Reuse registered cameras on revisions. Thumbnails, aspect ratios and after-the-fact comparisons cannot establish registration.

**Outside a game engine, avoid unnecessary triangles.** Favor quads on new, patched and revised control meshes. Try rerouting first. For unavoidable triangles record location, reason, impact, subdivision and bending. Keep existing sources untouched. Count temporary evaluation, rendering and measurement tessellation separately. Test engine triangulation on an export copy.

## Build and combine parts

- For a standalone object, set the dimensions, profile and attachment points. Block out the volume, make openings, give shells thickness and add support edges after checking the silhouette.
- For hard surfaces, size bevels against real dimensions. Preserve moving clearances and leave repeated parts instanced when appropriate.
- For curved shells, check the [profile and negative space](references/form.md) in several views. Use [section measurements](references/shape-review.md) when needed.
- For a part that belongs to another asset, lock the receiving geometry. Fit the joint and verify clearance in the assembled object. Return the affected geometry, UV and rig dependencies to their owners.

## Make one reversible edit at a time

Use native point and edge selections, extrusion and reshaping. Test on a real patch, inspect and correct it. Use existing DAPS tools only for their documented local purposes; verify the selection, result and rollback for each repeated native edit. Never generate an item from formulas, section tables, preset vertices or bulk vertex fitting through an ad hoc script or wrapped call. Never stage intermediate saves or screenshots to simulate process. Read-only tools may measure, diagnose, read back and log separately. Return to local native tools at each new contour, turn, opening or layer.

1. **Inspect.** Confirm revision, units, axes, pose, modifiers, dependencies and editable region. Match reference, coarse wireframe and untextured solid views. Separate observed, inferred and undecided details.
2. **Select.** Identify starting edge, direction and endpoint. Verify counts, connections and back side. Reselect if wrong. Save the starting point, protected regions and expected change.
3. **Edit.** Establish silhouette and volume before bends and supports. Use documented DAPS local tools or native operations for a known section, then inspect it before continuing; approval of one section does not authorize bulk fitting of the whole part. Pause and reread on artistic choices, conflicting references, anomalies or human takeover.
4. **Look.** Verify actual target movement and unchanged protections. Use [refinement](references/refinement.md) to find new bad faces, wrong joins or overreach. Compare before, after and reference. Use front for width and height, profile for depth and oblique for transitions. Add rear, underside, sections or movement midpoints as needed. Name the improvement, remaining offset and evidence. Mark unseen views.
5. **Recover.** Save failing views and readings. Restore the step’s starting point. Separate camera, geometry, modifiers, weights, drivers and materials. Change one cause per test and repeat the original conditions. Pause dependent work.

## Blender workspace

Review annotations, selections and results in Blender. Leave desktop windows and input devices alone. Bind tools to the same instance and revision, with one live writer. During a transaction avoid simultaneous saves, copies and checkpoints. On takeover stop and reread scene and selection.

For UV work pass matching geometry, face groups, locks and source permissions to [UVs and Textures](../daps-uv-texture/SKILL.en.md). [Static UV trials](references/uv-console.md) can prepare a geometry-only copy in a separate process, select by visible layers and shared edges, and export a versioned selection. Check orientation, islands and joins. Save canvas, mapped preview and full comparison separately. Preserve original UVs, rigs and materials through the full project workflow when required.

For point displacements individually verified in a local region or an inner wall from a real boundary ring, [read the workspace](references/console.md) and use the existing DAPS interface for one trial, diagnosis and a same-scale wireframe. This is not an entry for bulk fitting across parts or generating an entire artistic shape. Return the candidate for review. Allow takeover between trials. Keep trials separate from sources. Use the steps above for other complex work.

## Further guidance

- [Cavity repair](references/cavities.md) covers sealed surfaces, shallow shells, existing walls and through-holes.
- [Local refinement](references/refinement.md) covers silhouettes, flow, density, bevels and fused objects.
- [UV handoff](references/uv-texture.md) covers unwrap, missing textures and retesting after geometry changes. Keep project atlas, size and asset constraints.
- Use [failure examples](references/failures.md) to challenge apparently good results.
- Coordinate with P00–P15, H01–H09 and A01–A08 as needed. Keep an existing project’s own stages and records. This Skill also works independently.
- [Soul coaching](references/soul.md) defaults off. Activate, switch or exit only on the current user’s direct request.

## Handoff

Use the [workflow specification](references/workflow.json) for inputs, evidence and failure routes. Copy the [blank record](assets/job.json) into project records when useful, or reuse an equivalent. Log work by component. Follow the [continuation template](assets/NEXT.md) for a reopenable file, object, tests and next action.

Return part revisions, objects and regions actually changed, missed targets and necessary retests. If only the opposite side or a neighbor changed, revisit selection. Recheck mappings after changes in revision, connectivity or order.

Report structure, appearance, deformation, UV and textures, reopen and target results separately. Attach revision and evidence. Mark untested and explain inapplicable items. Record only explicit artistic decisions. Retain new views that explain a choice or error. Resume from the part, evidence and next selection.
