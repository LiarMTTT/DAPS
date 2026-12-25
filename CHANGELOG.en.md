# Changelog

[简体中文](CHANGELOG.md) · **English**

## DAPS v1.0.2

- Fit either head or body. Inspect only until a target is chosen. Protect the opposite part and neck. Keep assembly and welding separate.
- New fit reports require the actual operation, tool version, source and candidate, protected measurements and reopening evidence. Retain historical reports for reference. Roll back failed edits.
- DAPS installers add plain-text global rules for the selected client. Use DAPS or reliable tools already installed by the user. Never script mesh construction. Manual installations can add, check and remove the rule block separately.

## DAPS v1.0.1

- Added native plugin installation for Codex and Claude Code, with the same DAPS entry point and all 14 Skills.
- Added a native Google Antigravity (AGY) plugin manifest and a project-local installer for DeepSeek Harness (DSH). The installer refuses to overwrite existing project copies.
- Bilingual instructions now distinguish the checksummed release ZIP from the source ZIP. Modeling workflows, the knowledge library, specialist Skills, and the Blender Mesh Highlight add-on are unchanged.

## DAPS v1.0.0

The first complete version in the standalone repository follows 0.9.0. Each Skill and the Blender add-on has its own version.

- The README, 14 Skills and 82 methods are available in Chinese and English. The `kb` command recognizes common English symptoms. Use `--lang en` with `kb` or `plan` for English methods. Original research remains in Chinese.
- Use English or Chinese names to call Skills. Character Modeling and General Modeling can work independently or together. Live2D is a separate branch.
- Search the offline library by symptom. Its 16 stages cover the brief, forms, hair, garments, topology, textures, materials, rigging, expressions, movement, optimization, export and delivery.
- The 50 tasks map to 82 methods. Of these, 77 link to character research and five belong to the independent Live2D workflow. Use record IDs for reverse lookup.
- Blender checks shared hair data and recombination of left and right expression keys without editing. Precision selection loads its mesh module from the adjacent General Modeling Skill.
- Three project-specific measurements remain open. Confirm resources, thresholds and permissions locally. Artist review and destination tests are separate.

| Skill | Version | Focus |
| --- | --- | --- |
| [DAPS · 数字艺术生产管线](skills/daps/references/techniques.en.md) | 1.0.0 | Route issues, inspect methods and versions, then select checks affected by a change. |
| [Character Modeling · 角色建模](skills/character-modeling/references/techniques.en.md) | 1.0.0 | Build and revise heads, bodies, limbs, hair and garments. Check expressions and deformation. |
| [Character Reference Sheets · 角色设定集](skills/character-reference/references/techniques.en.md) | 0.2.0 | Generate a complete set of character sheets or reuse a supplied set. |
| [General Modeling · 通用建模](skills/daps-general-modeling/references/techniques.en.md) | 0.4.0 | Build standalone objects and fill gaps in other modeling workflows. |
| [Base Mesh Fitting · 素体拟合](skills/daps-base-mesh-fitting/references/techniques.en.md) | 0.3.0 | Verify topology compatibility. Fit bones, volumes, neck and facial identity separately. |
| [Technical Art · 技术美术](skills/daps-technical-art/references/techniques.en.md) | 0.2.0 | Isolate facial shadows, outlines, transparent layers and color differences. |
| [Retopology · 拓扑优化](skills/daps-topology-optimization/references/techniques.en.md) | 0.2.0 | Separate source, evaluated and exported triangles. Retest edge flow and deformation. |
| [Mesh Repair · 网格纠错](skills/daps-mesh-repair/references/techniques.en.md) | 0.2.0 | Identify designed openings, loose edges and damaged faces. Limit welding. |
| [UV & Textures · UV 与纹理](skills/daps-uv-texture/references/techniques.en.md) | 0.2.0 | Compare cuts, margins, stretching, texture drift and missing exported faces. |
| [Rigging & Skinning · 骨骼与蒙皮](skills/daps-rigging/references/techniques.en.md) | 0.2.0 | Check pivots, weight leakage, volume loss, export bones and influence count. |
| [3D Animation · 三维动作](skills/daps-animation/references/techniques.en.md) | 0.2.0 | Use contact events to compare poses, timing and retargeted motion. |
| [Physics Tuning · 物理调试](skills/daps-physics-tuning/references/techniques.en.md) | 0.2.0 | Tune dynamic bones, cloth, rigid joints and collisions independently of the main action. |
| [Mesh Assessment · 网格体评估](skills/daps-mesh-assessment/references/techniques.en.md) | 0.1.1 | Assess mesh structure, density and deformation throughout production. |
| [Live2D · 二维角色制作](skills/daps-live2d/references/techniques.en.md) | 0.1.1 | Review layer separation, keyforms, parameter motion and runtime playback in 2D. |

The optional Blender Mesh Highlight add-on remains at 0.1.0.
