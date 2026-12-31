---
name: daps-mesh-repair
description: Inspect and highlight mesh defects, intersections and broken faces in Blender. Test local repairs on a copy and rescan. Use PCME to inspect connectivity and test a scoped repair.
metadata:
  version: "0.3.0"
  parent: daps
---

# Mesh Repair · 网格纠错

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME**　In a configured workspace, prefer the [native bus](../daps/references/pcme.md). From this Skill run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-mesh-repair` and use `plan <task> --stage <Pxx>` on the same bus. `mesh-check` reads original polygons. Distinguish crop borders and designed openings from breaks. Inspect loose edges, intersections and occlusion separately. Only for a requested repair, preview `mesh-fix` on the verified selection. Replay the candidate with `handback` and repeat `mesh-check` on the same scope. Recheck UVs, keys and affected motion.

**Production boundary.** Do the art work. Compare each local repair with the source art, source mesh and visible result. Use only documented DAPS checks and trials, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls for bulk vertex fitting or whole-mesh construction. Highlights, counts and script success identify candidates only; inspect appearance, motion and protected regions after repair.

Get the model revision, object, region, permitted edits and protected areas from [DAPS](../daps/SKILL.en.md). For inspection or highlighting only, return a review scene, evidence and likely cause. For repairs, keep the original and create a separate candidate. Resolve duplicate names and versions. A highlight marks a candidate for inspection.

Use [model assessment](../daps-mesh-assessment/SKILL.en.md) to decide whether a model is worth further work. Send density, flow, new triangles and shape-key comparisons to [topology](../daps-topology-optimization/SKILL.en.md). Use `plan topology-check` for before/after comparisons. Distinguish inherited defects and planned openings from regressions. Outside game-engine targets, avoid triangles unless needed. Preserve existing triangles when merging would damage the source. Document exceptions and pose checks. Check source polygons, render tessellation and export triangles separately.

[Classify boundaries](references/techniques.en.md#scan) · [Repair locally](references/techniques.en.md#repair) · [Library guide](../daps/references/knowledge.en.md). From DAPS, run `python -I -B -X utf8 scripts/bus.py kb --task mesh-check --lang en`.

## Inspect and repair

1. Compare solid view, wireframe and render. Investigate sampling, material assignment and color management for patches or viewport differences. Inspect geometry for broken contours, folds, damaged faces or penetration. Fasteners, lashes, hair and clothing layers may overlap by design.
2. In Object Mode scan one base mesh at a time. Record the file hash, object, transform and element IDs. Read `coverage` for disabled, capped or partial tests. The scan excludes evaluated modifiers, motion and inter-object collisions.
3. Show structural errors first. List possible intersections and open borders separately. Provide context, close-up, three neighboring face rings and world coordinates. Prioritize silhouette, regions, joints and UVs. Keep source IDs visible. Isolate a neighborhood or use X-ray for occlusion. See [controls, colors and reports](references/repair.md).
4. Record vertex order and seams. Mark candidates to preserve or specify a displacement limit. Lock protected points. Apply a plan to its own revision only. Where a topology guard blocks a repair, retain the marker and explain it. Send large patches, missing walls, separation and deformation structure to local modeling through DAPS. Avoid global welding, discarding inner shells, filling openings or recalculating all normals just to reduce counts.
5. Reopen and recheck the problem and neighbors, winding, intersections and shape keys. Return before and after views, actual edit extent and remaining IDs. Rebuild references from a mapping after topology changes. Even vertex moves require [UV and texture](../daps-uv-texture/SKILL.en.md) checks for stretch and position-dependent bakes. The artist chooses whether to adopt the candidate.

## Entry points

- **Live Blender scene.** Use the optional `DAPS → 网格纠错与高亮` sidebar only when enabled. Respect human takeover and a single writer. If computer control is prohibited, avoid screen and input automation. Without a suitable live interface, clearly label a separate review project.
- **Saved file.** The [background script](scripts/mesh_review.py) builds a rotatable `review.blend` without an add-on. Keep the source, clay review and repair candidate distinct. Exclude diagnostic scenes from production exports. Use a fresh output directory and return `report.json` and the original input reference to DAPS. Technical completion stops at `needs_visual_review`.
