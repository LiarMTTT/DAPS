---
name: daps-topology-optimization
description: Rebuild a cage directly on the high-poly surface. Use for whole-body retopology, scoped repairs, welding retained patches, irregular density, chest and pelvic flow, or faceting in moving joints. Check regional spacing and deformation while preserving detail. Use PCME for topology checks, scoped trials and relative key comparisons.
metadata:
  version: "0.5.0"
  parent: daps
---

# Retopology · 拓扑优化

[简体中文](SKILL.md) · **English**

**PCME**　In a configured workspace, prefer the [native bus](../daps/references/pcme.md). From this Skill run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-topology-optimization` and use `plan <task> --stage <Pxx>` on the same bus. Check original polygons with `topology-check` and whole-mesh dependencies with `topology-plan`. Limit `topology-trial` to P04, P07 and P08. Preview first, submit a candidate, run `handback` and recheck connectivity. P14 is read-only. `key-compare` compares relative deltas, weights and binding using complete stable IDs in one project. Supply an explicit specialist mapping for unmatched IDs. Verify drivers, combinations, reset and matched bends separately.

**PCME 1.1.0**　Follow the [sculpt workflow](../daps/references/pcme.md#原生雕刻与形态键迁移). Preview a reversible layer with `pcme sculpt-layer`. Check masks, seams, level changes and per-key errors before a separate `topology-trial` using `modifier_apply`. Record both pre-bake and post-bake projects for replay. Only coarsen the latest local split while its added points retain reconstructible detail.

**Build the base mesh directly on the high-poly surface. Preserve form and detail.** Keep the original high as the live surface target and the reference for review. The new base can be a separate object. Constrain placement, extension, relaxation and reprojection to the intended surface. Character retopology covers the whole body by default. Honor the requested asset, part and protected regions.

| Request | Start here |
| --- | --- |
| Character retopology, full-body rebuild or polygon reduction by retopology | `topology-plan` → [Rebuild on the high](references/rebuild.en.md). Plan the entire body, build in sections, join and review it as a whole. Local edits, added loops or automatic decimation alone are intermediate experiments. |
| Specific part or local repair | Retopologize that part on its corresponding surface. Protect interfaces and adjacent layers. Use the patch checks below where applicable. Label the actual scope. |
| Inspection, plan or retrospective only | See [Practical methods](references/techniques.en.md). Use `topology-check` to inspect edits and `topology-plan` to study flow and density. Return findings or a plan without changing geometry. |

## Decide what must improve

Start with [Mesh Assessment](../daps-mesh-assessment/references/review.en.md) to locate source issues, adjacent strips, control regions and dependencies. Reuse the masks on the candidate and reconcile both assessments with flow and actual motion. Stop at diagnosis for an assessment-only request.

**Local repair** locks the exterior of the requested patch and its neighbors. Fit the existing boundary. **Whole-body work** starts with a common plan for edge flow and density. Reused patches remain in scope. Weld corresponding vertices and share edges on continuous skin. Rebuild neighboring strips on both sides until flow, spacing, curvature and movement agree across the join. Verify existing shared points before welding. Preserve intentional openings, distinct parts and independent layers.

Map every annotation to a region, layer, view, source strip and failing pose. Record the defect, the structure to preserve, neighbors and a repeatable motion. Follow the [body routing guide](references/body-flow.en.md) for gluteal creases, dense perineal fans, radial chest loops, the sternum, armpits and joints. Survey the original for unexplained rings, uneven transitions and sharp slivers even without annotations.

**Track each original defect and check for regressions.** Maintain even spacing within a comparable function and curvature band. Grade changes between bands. Add support at joints where bending needs it. [Check regional flow and joins](references/flow-check.en.md), then [replay joint motion](references/joint-check.en.md). Rework persistent defects, defects moved into neighboring areas, unwelded joins or new ridges during motion. Mark missing evidence unverified. Neither a smaller budget nor an all-quad cage can offset these problems.

## Whole-body rebuild

1. **Identify the high.** Match revision, pose, units and target surface. A finished source designated by the user can serve as the surface reference regardless of polygon count. Include the intended subdivision, multiresolution or displacement detail. Preserve the original cage, keys, weights, drivers, UVs, materials, openings and inner layers. Report missing detail. Smoothing the low cannot recover a missing high.
2. **Plan lines on the form.** Mark silhouette changes, muscle flow, joint folds, interfaces and landmarks on the high. Study where reference loops originate, terminate and unfold during motion. Set cross-region loops and interface counts before laying quads on the surface. Save density for form and motion. Reduce it on long gentle spans. See [flow](references/techniques.en.md#flow) and [density](references/techniques.en.md#density).
3. **Preserve detail as you build.** Keep silhouette, volume, openings, compression and moving creases in geometry. Transfer fine relief through multiresolution projection, displacement or normal baking as appropriate for delivery. Inspect the result in the final material and light. Check armpits, finger gaps, lips and layers for projection onto the wrong side.
4. **Review the cage first.** Toggle the high, raw base and subdivision preview from matching cameras. Check front, side, back, sections and highlights. Trace whole-body loops, welded transitions and neighboring strips. Trial-skin critical bends with bones and inspect the silhouette before correctives. Verify net savings on the whole body and exterior separately. Account for functional layers and distinguish control faces, evaluated geometry and exported triangles. Deleting layers, hiding faces or combining triangles cannot establish reduction. While the cage awaits approval, address flow and form and mark shape key transfer as pending.
5. **Transfer after cage approval.** Keep source vertex order intact. Once the new counts and connectivity are confirmed, map landmarks, same-layer surfaces and face corners. Check weights, seams and bakes, restore shape keys, correctives and drivers, then test each. Record trial bends and final motion separately. Recheck affected mappings after any connectivity change.

Use the [rebuild comparison](references/rebuild-check.en.md) to measure face counts, triangle equivalents, layers and two-way surface deviations between the high and the delivered base. Inspect the largest deviations in the viewport. These numbers cannot establish full coverage, useful flow, retained detail or successful deformation. Report partial work as partial.

## Edit checks and local trials

- [Compare the same part before and after editing](references/edit-check.md) on the authored mesh. Check new defects and lost dependencies, then evaluated and exported geometry. Use `mesh-check` for degeneracy, holes or crossings. Route pure shape issues to modeling. If the goal is unclear or a repair keeps spreading, ask [assessment](../daps-mesh-assessment/SKILL.en.md) to compare repair, shape-preserving retopology and rebuilding.
- Identify a testable local goal, selection, protected area and rollback point. Pass the matching assessment via `--protect-brief` to plans and trials for future motion regions. Use [static candidates](references/operations.md) only on flat, unbound selections without protected attributes. For a complete four-triangle fan with simple relative keys, [test the center](references/patch.md). Preserve dependencies and use manual surface retopology outside those conditions.
- Verify correspondence even for edits preserving order. [Compare keys and rig](references/keys.md) at matching functional locations. Use [frame-by-frame poses](references/pose.md) only for keyless copies with identical skeleton and weights where only the internal quad diagonals changed. Across different topologies test actual mapped features and motions. Report evidence gaps.

## Production and handback

**Production boundary.** Use only documented DAPS checks and trials, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable. Do not use ad hoc scripts or wrapped calls for bulk vertex fitting or whole-mesh construction.

**For work outside a game engine, avoid triangles unless necessary.** Favor quads on the editable master. Document necessary triangles, location, purpose, cost of a quad alternative and local verification. Identify existing triangles before merging. Avoid hiding problems in n-gons. Inspect actual triangulation, tangents and deformation on a separate engine export copy.

Reopen the candidate. Replay the original failure and compare neutral, half, extremes, combinations and reset. Check silhouette, pinches, crossings, jitter and protected areas. Diagnose regressions against the last usable version. After structural changes revisit P08 and repeat affected UV, material, rig, P12 key, physics cache and export checks. Return revisions, editable base, detail transfer, matching views, budget changes and gaps. Report flow, form and motion separately. The artist decides adoption. See the [library guide](../daps/references/knowledge.en.md) for other stages.
