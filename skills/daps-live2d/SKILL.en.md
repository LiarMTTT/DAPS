---
name: daps-live2d
description: Make or repair Live2D layers, masks, keyforms, expressions and parameter motion. Verify runtime exports and playback.
metadata:
  version: "0.1.1"
  parent: daps
---

# Live2D · 二维角色制作

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Build layers, drawings and deformations with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls for bulk mesh construction or point edits in place of live layer work and visual correction. Use read-only checks and documented DAPS tools for their stated purposes; parameter counts and tool success do not approve appearance or motion.

Reproduce the failing pose on the current 2D canvas. Trace the source layer, mask, keyform and actual driver. Separate runtime references from real playback. Keep Live2D work in its own parameter space. Open a separate 3D task only for a requested 3D deliverable. The [library guide](../daps/references/knowledge.en.md) and `python -I -B -X utf8 scripts/bus.py kb --task live2d-check --lang en` from DAPS route to Live2D procedures without Blender criteria.

[Choose a starting point](references/techniques.en.md#receive) · [Occlusion](references/techniques.en.md#layers) · [Intermediate keyforms](references/techniques.en.md#rig) · [Parameter motion](references/techniques.en.md#motion) · [Runtime playback](references/techniques.en.md#runtime)

Read the latest project record. Identify the editable revision, region, target software and evidence needed. Keep accepted designs and originals. Frozen projects remain read-only. Record old experiments, permission to continue and local approval separately. For a diagnosis, stop at reproduction and cause.

## Start with the available material

| Input or problem | First steps |
| --- | --- |
| Illustration or nine-angle head reference | Use [Character Reference](../character-reference/SKILL.en.md) for the standard set and relevant static L01–L05 targets. Preserve the approval evidence, IDs, inferred regions and revision. Check the 15 [asset criteria](references/Live2D素材集制作与验收规范.md) for new production art. If tools are missing, list the gaps. |
| Cutouts or layered art | Compare canvas positions, left and right, hidden-area fills and transparent edges with the original. [Assemble layers](references/layers.md) from transparent PNGs into a PSD and composite preview. Keep the editable art. |
| Project or runtime package | Start with the failing frame, current file or approved revision. Use the [asset inventory](references/Live2D素材清单与核对.md) to check sources, missing parts, meshes, masks and matched poses. With a runtime package alone, [inspect references](references/Live2D头肩制作规范.md#核对运行引用) and identify missing source layers and edit evidence. |
| Mesh, keyforms or rig | Follow [rigging](references/rig.md) to derive displacement from current vertices and target points. Check local and intermediate poses before trying the approved editable copy. Reopen and compare. |
| Blinks, mouth, turns, neck or shoulders | Use the [head and shoulder guide](references/Live2D头肩制作规范.md) and [detail checklist](references/Live2D制作细节与完成前检查单.md) to reproduce the same input. Find the first and worst frames. Separate line color, source contours, masking, deformation and driving. |
| Timing, follow-through and reset | Check actual parameter IDs and ranges in the [motion guide](references/motion.md). Prepare trial motion and samples. Compare input, effective values and output. Retest head and shoulders, body, physics, tracking and target independently. |

## Check runtime files

From this Skill folder, substitute project paths in the first command. Use the second when DAPS is installed alongside it.

~~~sh
node scripts/check-live2d.mjs --model "runtime/model.model3.json" --report "runtime-check.json"
python -B ../daps/scripts/bus.py handback "runtime-check.json" --source "runtime/model.model3.json"
~~~

The tool writes a new UTF-8 file and refuses to overwrite an old report. DAPS rechecks current references and leaves playback pending. Read the underlying report for baseline, reopened export and extracted package comparisons. Use the report directly when working independently.

## Handoff

1. Save a matched pose before the fix. Find the first faulty layer. For a line-color edit protect alpha, mesh and UVs. After structural edits retest affected masks, keyforms, combinations and neighboring frames. Repeat the failed action and return to neutral.
2. Use the [final checklist](references/Live2D制作细节与完成前检查单.md#三完成前检查单). Return revision, inputs, artifacts, bad frames, before and after views and untested areas. Record file checks, native reopen, official editor round-trip, playback from a clean extraction, target application and artist review separately.
3. Use Node.js 22.15+ without Blender. Only `--cap` reference-set checks need an adjacent `character-reference`. Editor rigging, painting and device acceptance still require their own work. Use [Soul](references/soul.md) only on request or when already active.
