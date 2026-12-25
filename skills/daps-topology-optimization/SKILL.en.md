---
name: daps-topology-optimization
description: Rebuild clean quad topology. Check edge flow, shape keys and deformation before and after edits.
metadata:
  version: "0.2.0"
  parent: daps
---

# Retopology · 拓扑优化

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Review the source, reference and real deformation for each local retopology change. Use only documented DAPS checks and trials, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls for bulk vertex fitting or whole-mesh construction. Candidate actions and triangle counts do not replace same-view inspection, motion and protected-region checks.

**For work outside a game engine, avoid triangles unless necessary.** Favor quads following the silhouette and deformation on the editable master. For necessary triangles, document the location, purpose, cost of a quad alternative and local validation. Identify existing triangles before merging. Avoid hiding problems in n-gons. For game delivery keep the master and inspect actual triangulation, tangents and motion on a separate export copy.

[Identify a regression](references/techniques.en.md#edit) · [Plan edge flow](references/techniques.en.md#flow) · [Check key transfer](references/techniques.en.md#keys) · [Compare posed sections](references/techniques.en.md#pose)

For trouble during editing, start with `plan topology-check` and the [before/after check](references/edit-check.md). Read the same part’s base mesh before and after extrusion, bridging, merging, splitting or dissolving. Count source, evaluated and exported faces separately. Check new defects and lost dependencies, then the original view, intended part and adjacent layers. Use `mesh-check` for damaged faces, `topology-plan` for flow or density and modeling for pure shape. Preserve evidence and return to the last usable copy if the edit crosses a boundary or breaks a dependency.

Set a testable goal such as removing a pinch at the outer corner during a blink while preserving the open-eye contour and opposite weights. Identify the matching object, face IDs, selection boundary, protected areas, UVs, keys, weights, drivers and bakes. Pass the matching assessment with `--protect-brief` to planning and trials for future motion regions. Protect the whole selection. Preserve order and mapping for existing keys and verify at P12. Diagnosis ends with the plan. A plan grants no edit permission. See the [library guide](../daps/references/knowledge.en.md) or use `python -I -B -X utf8 scripts/bus.py kb --task topology-check --lang en` from DAPS.

## Choose the smallest reversible test

| Situation | Approach |
| --- | --- |
| Widespread disorder, uncertain use or expanding repair | Have [assessment](../daps-mesh-assessment/SKILL.en.md) compare repair, shape-preserving retopology and rebuilding. Defer downstream textures and binding. |
| Degeneracy, holes, crossed layers or intersections | Confirm a defect with [mesh repair](../daps-mesh-repair/SKILL.en.md). Send missing walls, openings and manual reconstruction to [General Modeling](../daps-general-modeling/SKILL.en.md). |
| Flat, unbound selection without protected attributes | Use [static candidates](references/operations.md). Compare diagonal flips, triangle merges and center removal. Review before a copy-only trial. |
| Simple relative shape keys | For a complete four-triangle fan, [test a keyed patch](references/patch.md) to establish whether the center is redundant in every allowed shape. Return one object and leave the original scene intact. |
| Curvature, essential folds, drivers, rig or protected data | Retain the high-resolution mesh and keys. Plan [manual retopology and retesting](references/patch.md#人工重铺与复测) on a separate low mesh. Transfer or rebuild each dependency. Preserve protected data even if it prevents script use. |
| Two editable revisions | Use [key and rig comparison](references/keys.md) at corresponding functional positions. Verify mapping even if counts match. Flag missing evidence. |
| Only internal quad diagonals changed after trial binding | Compare two keyless copies with identical rig and weights using [frame-by-frame poses](references/pose.md). Check folds, stretch, reset, neighboring areas, seams and crossings from the original camera. |

## Evaluate the result

Replay the original failure. Match neutral, half, extremes, combinations and reset. Inspect silhouette, folds, pinches, occlusion, weights, textures, specular highlights and jitter. Measure time per frame, file size, editability and revision cost when relevant. Report triangle reduction, flow improvement and deformation separately. Approval needs more than quad counts or a completed script.

Reopen the copy and check unaffected areas. Stop expanding if shape, keys, weights, seams or other dependencies regress. Diagnose against the original. Send structural changes back to P08 and repeat relevant UV, bake, material, rig, key, physics cache and export checks. Return the trial, revisions, images, gains, costs and gaps. The artist decides adoption.
