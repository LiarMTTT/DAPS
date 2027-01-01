# Changelog

[简体中文](CHANGELOG.md) · **English**

## DAPS v1.4.0

**2027-01-01 · [DAPS 1.4.0](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/DAPS-1.4.0.zip) · [PCME 1.6.1 for Windows x64 with SDK](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/PCME-1.6.1-Windows-x64.zip)** · [Release files and checksums](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0)

Save your work and close the old workbench. Extract each archive to a fresh folder, update `DAPS_PCME_ROOT` and give the agent the new SDK. Use [`pcme status`](skills/daps/references/pcme.md#english-quick-reference) to verify that the running `version` and local `sdk_version` both read `1.6.1`.

- The main Skill and 13 specialists now cover 33 native tasks, including reference alignment and physics checks. Of these, 21 are read-only, one changes only the selection and 11 allow trial edits at specific stages.
- Launch the workbench directly, check the active project, discover tools, inspect model and viewport state, scan surfaces and preview precision transforms, object, mesh and shape edits.
- Single and four-view GPU layouts show real-time lighting and shadows from up to 16 directional, point, spot or disk lights. The status bar shows the GPU, frame rate and shadow state. AMD and NVIDIA share the Direct3D 11 path. Testing covered an AMD Radeon RX 7900 XTX. NVIDIA hardware testing is pending.
- Carry the editing stage through trial, commit, replay and project records. Reject missing stages and mismatched commits. Mark legacy stages unverified.
- Compare UVs, weights, materials and rest positions at unknown scale. Add landmark registration, original full-chain collision measurements and read-only evidence for control, motion and UV reviews.

## DAPS v1.3.1

**Fixed PCME rejecting `--actor dsh` in DeepSeek Harness.** DAPS, the SDK, the Windows host and receipt verification now recognize `dsh`. DSH can commit its own candidates and replay receipts. Identical retries produce a single receipt. A different client identifier cannot commit a DSH candidate.

Update both packages. Close the old workbench and point `DAPS_PCME_ROOT` to the new `PCME` folder.

[DAPS 1.3.1](https://github.com/LiarMTTT/DAPS/releases/download/v1.3.1/DAPS-1.3.1.zip) · [PCME 1.5.1 · Windows x64 + SDK](https://github.com/LiarMTTT/DAPS/releases/download/v1.3.1/PCME-1.5.1-Windows-x64.zip)

**DeepSeek Harness (DSH)** users should run `python -I -B -X utf8 scripts/bus.py pcme --actor dsh status` from the main DAPS Skill folder. Pass `--actor dsh` on every PCME call. Omitting it selects `codex`. Use the same client identifier for preview and commit.

## DAPS v1.3.0

**PCME 1.5.0 and its spatial sandbox are now available.** [Download the Windows x64 workbench and SDK](https://github.com/LiarMTTT/DAPS/releases/download/v1.3.0/PCME-1.5.0-Windows-x64.zip) · [Integration guide](skills/daps/references/pcme.md#english-quick-reference)

- DAPS includes 15 Skills, 53 tasks and 85 practical methods. The main Skill and 11 specialists use native access for 27 tasks. Of these, 15 are read-only, one changes the selection and 11 allow trial edits at specific stages.
- Agents can inspect occlusion layers, original face IDs, measurements and protected selections. The workbench and SDK can check the same snap point. The SDK offers 71 general operations in nine groups and reports which tools the current project supports.
- Preview UV, paint, sculpt, rigging, animation, material and rendering changes at their respective stages. DAPS replays edits and checks the working copy at handback. A manual takeover or a stale revision stops writes.
- The desktop app runs independently. Configure the Python SDK for native access from DAPS. Existing Blender workflows remain available. The release excludes character generation parameter libraries.

## DAPS v1.2.0

**Stage-aware PCME support.** This internal build shipped as part of v1.3.0. The suite contains 15 Skills, 53 tasks and 85 practical methods. With the optional local PCME 0.4.0 host, check the task and stage before proceeding.

- The [native bus](skills/daps/references/pcme.md) adds `pcme workflows`. Query by Skill, task or stage, or request a compact summary. Check the access of each collaborator separately.
- Eleven single-snapshot checks, three paired comparisons, one selection task and five candidate-edit tasks now have native paths. Compare saved revisions by stable vertex IDs. After independent replay, recheck the affected work and review the result visually. The other 33 tasks retain their existing tools and evidence.
- Character Modeling moves to 1.1.0, General Modeling and Retopology to 0.5.0, Base Mesh Fitting and Rigging & Skinning to 0.4.0, and Mesh Assessment, Mesh Repair and UV & Textures to 0.3.0. Six other specialists retain their versions.
- The PCME engine and character parameter library remain separate from this package. Verify original rigs, motion, simulation and target runtimes in the appropriate environments.

## DAPS v1.1.0

**Character Controls joins DAPS. Five existing Skills gain new review tools.** Compared with v1.0.2, the package grows from 14 to 15 Skills, 50 to 53 tasks and 82 to 85 practical methods.

| Skill | Version | What changed |
| --- | --- | --- |
| [Character Controls](skills/daps-character-controls/SKILL.en.md) | New in DAPS at 0.2.0 | Choose controls for acting, games or streaming. Build limb, face and prop controls on a copy. Check for jumps during IK/FK switches and handoffs, then verify the reset. |
| [Retopology](skills/daps-topology-optimization/references/rebuild.en.md) | 0.2.0 → 0.4.0 | Choose a full rebuild or a local repair. For a full rebuild, lay the cage over the high-resolution surface. Review welds, loop flow, subdivision and trial bends before restoring shape keys and drivers. |
| [Mesh Assessment](skills/daps-mesh-assessment/references/review.en.md) | 0.1.1 → 0.2.0 | Compare matched regions. Track original defects, neighboring strips, interfaces and joint creases separately. Check annotations for missed defects and false positives. |
| [Rigging & Skinning](skills/daps-rigging/references/rebind.en.md) | 0.2.0 → 0.3.0 | Separate reference study and independent rebinding. Compare displacements and weight contours at matched poses, then review each joint visually. Displacement differences measure similarity. |
| [3D Animation](skills/daps-animation/references/verification.md#travel) | 0.2.0 → 0.3.0 | Check support intervals, sliding and clearance per foot. Inspect relative wrist and finger rotations and the direction of elbow and knee bends. Distinguish travelling endings from loop resets. |
| [Physics Tuning](skills/daps-physics-tuning/references/verification.md#runtime) | 0.2.0 → 0.3.0 | Use the [natural gravity reference](skills/daps-physics-tuning/references/natural-gravity.json). Check solver participation, writeback and duplicate drivers per bone. Watch how motion settles after turns and stops. |

Open the [Character Controls guide](skills/daps-character-controls/references/routes.html) offline after extracting the archive. Use `plan controls-route` to compare approaches, `plan controls` to plan the build and `plan controls-check` to inspect an existing rig. The guide covers 12 use cases, 14 control types and 15 tools and interfaces. Verify external applications, devices and exports in their target environments.

**Upgrading**　Keep all dynamic bones active throughout animation and physics work. Preserve the complete original setup. Report missing runtime requirements and retain the source. Vertex animation requires explicit authorization for the current task. Follow the [installation guide](README.en.md#installation) to refresh all Skills and client rules. Blender Mesh Highlight remains at 0.1.0 and needs no reinstall.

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
