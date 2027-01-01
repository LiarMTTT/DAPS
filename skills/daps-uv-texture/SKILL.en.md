---
name: daps-uv-texture
description: Unwrap meshes, paint atlases, diagnose missing textures and moving seams, and verify UV stretch, GLB, FBX and Unity material imports. Use PCME to edit corner UVs, transfer textures, paint, bake and verify a separate project.
metadata:
  version: "0.5.0"
  parent: daps
---

# UV & Textures · UV 与纹理

For `diagnose` and `verify`, use `pcme uv --revision R --query quality --scope all --resolution 2048 --gap 4` with the actual resolution and gap. Keep overlap, margins and target renders separate.

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME**　In a configured workspace, prefer the [native bus](../daps/references/pcme.md). From this Skill run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-uv-texture` and use `plan <task> --stage <Pxx>` on the same bus. In PCME 1.0.0 read original corners with `diagnose`, bindings with `material-readback` and the working set with `pcme uv`. Use P09 `unwrap` for layers, pins, seams, layout and packing. P10 `paint` permits transfer, painting, baking and reset. P09 `paint` remains read-only. Replay the candidate and check its pixels, misses, colour space and other faces that share the material. Auto-packing covers a single 0–1 tile. Review mirrors, deliberate overlaps, UDIMs, motion and target renders separately.

**Production boundary.** Do the art work. Build UV, painting and texture assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to construct meshes or fit shapes through bulk vertex edits in place of live art work. Read-only checks and documented DAPS UV trials retain their stated uses. Correct against the source art and real model; island counts and tool success do not approve appearance.

Confirm the goal, revision and protected areas from [DAPS](../daps/SKILL.en.md) or the current request. Follow live-session rules without starting a second dispatcher. For diagnosis preserve the original and stop after identifying the cause. For production deliver a viewable, reopenable result with traceable sources.

[Find a seam](references/techniques.en.md#localize) · [Set atlas padding](references/techniques.en.md#unwrap) · [Trace a stretching pattern](references/techniques.en.md#strain) · [Check a reimport](references/techniques.en.md#readback)

Switch between checker, unlit base color and lit material at a fixed pose. Match the source, reimport and target. Check static gaps against unwrap and padding, movement-only failures frame by frame with identical topology, export-only issues at P14 and light-dependent issues with [Technical Art](../daps-technical-art/SKILL.en.md). See the [library guide](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --task dynamic-uv --lang en` from DAPS.

## Motion and export

For stretched trim, jumping patterns, missing faces or changes in reflectance, see [dynamic materials and reimport](references/dynamic.md). Fix the camera and separate display, sampling, face assignment and deformation. Lock inputs and interval with `dynamic_plan.py`. Compare read-only with `dynamic_check.py`. Preserve intentional material boundaries. A cross-seam color difference alone cannot authorize repainting. Send weight defects to [rigging](../daps-rigging/SKILL.en.md) and replay. Leave the destination unverified without real evidence.

## Select the starting point

| Symptom or input | Action |
| --- | --- |
| Color patches, seams, wrong or missing maps | Compare clay, material viewport color, actual base map and final lighting. Verify node links, sampling UVs, active image and file paths. Use [texture diagnosis](references/paint.md) to separate display, pixels, geometry and normals. |
| Clean mesh or new unwrap | Verify editable geometry, facing, vertex and face order, pose and deformation dependencies. Define what one paint stroke must cross. [Isolate and trace real shared edges](references/seams.md) before unwrapping. |
| Full model, multiple materials or sources | Follow [model and atlas tools](references/model.md). Freeze each source, set texture groups and orientation, then check face coverage. Inspect all faces sharing an image together. Separate atlases can each use 0–1. |
| Existing UVs or one patch | Identify the actual image and sampling layer. Keep approved artwork and alpha. Separate [new painting, local repairs and preserved regions](references/paint.md). For complex nodes or rigs change only the target image on a copy. |
| Local sample or seam trial | Use [trial and single-image tools](references/tools.md). Check source mapping, neighbors and excluded regions. Limit conclusions to the sampled islands. |
| Open Blender session | Have DAPS coordinate under [live-session rules](../daps/references/blender.md). Use dedicated interfaces to verify the same revision and actual view mode. Run background tools in new processes. |

## Production decisions

- Resume from the latest reliable files, mappings and review evidence. Keep automated checks, visual inspection and artist approval distinct. Recheck face IDs, texture assignments and resource permissions for each model.
- For characters follow P08 → P09 → P10. Use local trials on unsettled parts. If a texture boundary crosses a large polygon, first consider a continuous mask. If it needs separate materials, add vertices on the actual surface, update correspondence and verify shape and occlusion. Retain real images instead of approximating a texture with one color per face.
- Confirm islands and templates before painting. Preserve input assets, permission basis and actual projection. Scripts handle unwrap, checks and binding. Use the authorized painting tool or artist within budget.
- Reopen a separate revision. Inspect full body, close-ups, rear, side, hidden regions and minimum display size. Return project, textures, revision evidence, failing views, protected-region changes and remaining issues. Record deformation and target tests separately, including for direct calls.

Use [Soul coaching](references/soul.md) only when requested or already active.
