---
name: daps-technical-art
description: Convert character materials to NPR + PBR in Blender, test lighting, diagnose shading, bake textures and compare same-camera renders with TA01–TA04.
metadata:
  version: "0.3.0"
  parent: daps
---

# Technical Art · 技术美术

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Build material, lighting and shading assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to build meshes or bulk-fit vertices to hide a shape problem. Read-only checks and documented DAPS tools retain their stated uses. Correct against the source art and real renders; parameters and tool success do not approve appearance.

For PCME projects, run `pcme workflows --skill daps-technical-art` on the bus. Use `plan ta --stage P10` for candidates in the [native workflow](../daps/references/pcme.md#材质镜头与特效). P06, P09 and `ta-check` are read-only. Preserve source textures and every original physics chain. Match frame, camera and exposure when comparing normals, shading and effects. Inspect adjacent frames and leave signoff to the artist.

In PCME 1.6.1, read the light settings with `pcme studio --revision R --query lights`. For animated lights, inspect the sampled frame with `pcme studio --revision R --query illumination --frame F`. Check applied lights and shadows in the [real-time viewport](../daps/references/pcme.md#english-quick-reference). Use F9 for reflections, transmission and full materials.

Start with the area the artist wants to change and what must stay intact. Reuse decisions already made. Separate a lighting study, a local fix, a finished render, engine verification and diagnosis only. From the DAPS directory, use `plan ta` for production and `plan ta-check` for read-only review. For related tasks, see the [library guide](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --task ta --lang en`.

Keep the chosen TA setup and color management. Lock the camera and original material, compare neutral and target lighting, then test the original normals, a limited normal transfer and full shading separately. Vary side light and eyelid pose. Read the actual shader before changing outline or alpha channels. Treat sample settings as starting points and limit still-image conclusions to the conditions tested.

[Face shadows and outlines](references/techniques.en.md#face) · [Transparent layers](references/techniques.en.md#alpha) · [Masks and material channels](references/techniques.en.md#mask) · [Controlled comparisons](references/techniques.en.md#same) · [Engine differences](references/techniques.en.md#engine)

## Start with what the artist has

- **Idea or artwork.** Describe the intended result in everyday terms, such as keeping the eyes bright under the bangs and the weave visible on the tie. Identify base colors, material boundaries, light direction and unseen surfaces. When authorized, use a sphere, cylinder and folded plane to test skin shadows, hair highlights, cloth and hard surfaces. These samples establish a lighting direction. If a head or body is missing, route a single image through `plan character-start --start image`. Get the main forms at the same scale and separate face groups. A full TA03 bake also needs matching UVs. Test the material on a swatch first. No purchase of a finished character is required.
- **Clay model or partial mesh.** Check silhouette, normals and material regions. Try solid colors under key and side lights on a copy before a full unwrap. Return incorrect contours, intersecting hair cards and faces that break on bending to modeling or topology. Check UVs when texturing begins.
- **Textured model or complete project.** Inspect bindings, source images and camera without editing. Preserve provenance and the original. Make new materials and lights switchable on a copy. Resume from the accepted layer when refining an existing look.

## Choose a setup

| Setup | Purpose | First comparison |
| --- | --- | --- |
| TA01 · Lighting test | Flat shading, missing maps, wrong colors, transparency or shadows | Compare unlit color, existing light and neutral light from one camera. Toggle occluders individually. |
| TA02 · Light NPR + PBR | Keep the stylized face while separating cloth and hardware | Hold the face constant for clothing, then hold clothing constant for the face, eyes and hair. |
| TA03 · Standard NPR + PBR | Local bakes, weave, skin or hard-surface details in close-up | Match source and candidate regions. Check normals independently of shading. |
| TA04 · Custom render | Skin correction, eye highlights or presentation lighting | Check corrections under identical light, then switch shading, lights, tracing, backdrop and compositing individually. |

Keep all four options available and run only the parts the shot needs. Follow the [layer and rollback notes](references/workflow.md) for inputs, masks, samples and switches. If a detail gets worse, start from the last approved image and locate the first layer that introduced it.

## Return the comparison

Supply matched originals and candidates, a reopenable copy, external dependencies, settings, rollback steps and untested conditions. Explain one useful artist control, what it changes and how to restore it. With two single-variable PNGs, use the [comparison manifest](references/comparison.md) and [read-only checker](scripts/ta_check.py).

Record file integrity, visual review, motion, target application results and the artist’s decision separately. If the source application was never captured, describe the visible differences and leave fidelity to that application unverified.
