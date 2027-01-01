---
name: daps
description: Route requests by English or Chinese Skill name. Coordinate 3D production, character controls, an independent Live2D branch and local project reviews. Route supported PCME operations by task and stage.
metadata:
  version: "1.4.0"
---

# DAPS · 数字艺术生产管线

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md) · [License](LICENSE.md#terms-of-use)

**Art production.** Use only DAPS and reliable Skills, plugins or extensions already installed and verified for this user. Never skip observation, script mesh construction or delegate a mesh script to a console, MCP or staged generator. Read-only checks and documented DAPS operations on existing assets are allowed. If the tool is missing, stop at the last safe revision. Record the actual tool, version, part and matched before/after views. A plan, polygon count or successful exit does not establish execution or visual quality.

**Choose one target.** Use `plan base-fit --fit-target head` or `plan base-fit --fit-target body`. For a missing or combined choice, only register and measure until the artist selects one. Lock the other part. Never chain or automatically switch targets. Discard a candidate with displaced eyes, an exposed mouth interior, a broken jaw or changed protected areas. See [fitting safeguards](../daps-base-mesh-fitting/SKILL.en.md#fit-one-part-per-pass).

**All dynamic bones.** Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

The installer writes [global rules](scripts/art_rules.py). During a manual installation run `python -I -B scripts/art_rules.py install --client agy` with the appropriate client name. Loading a Skill or preparing a plan leaves global files untouched.

Use either English or Chinese names, for example `$daps Character Modeling` or `$daps 角色建模`. Resolve names with `scripts/bus.py list` and `scripts/bus.py route "角色建模"`. Read the selected Skill and work within the requested scope. A name selects the specialist, without granting permission to edit or upload. 3D is the current development priority. Live2D is independent and its results currently fall short.

DAPS coordinates character production and local repairs. Identify whether the artist wants a lookup, a trial, an edit or a deliverable. Start with the current project and its accepted revisions. The artist sets priorities, scope and acceptance, and may take over in the native application at any time.

[Allocate effort](references/techniques.en.md#brief) · [Choose retests](references/techniques.en.md#regression) · [Study facial motion](references/techniques.en.md#facial-study) · [Check a selection](references/techniques.en.md#pick)

## Choose the 3D host

Prefer the [native PCME bus](references/pcme.md#english-quick-reference) for supported geometry work in a configured workspace. Read `list` and `plan` for the installed SDK, specialist and access level. Use `pcme status` to check the live engine. Stop writes if the session is unavailable, a person takes over or the revision changes. Never switch writers implicitly. Keep simulation, complex controls and Live2D in their respective environments.

Use `pcme workflows --skill character-modeling` for a scoped overview. Run `plan <task> --stage <Pxx>` even when a specialist is called directly. Read each collaborator’s own `native.access`. `model` can preview a candidate at P02 and only read back at P14. `pick` changes the selection only. Verify it from a second angle. A submitted edit requires `handback` and the listed recheck. The artist decides acceptance.

**PCME 1.6.1**　When asked to open the workbench, run `pcme launch` or specify a project with `pcme launch --open PROJECT.pcme`. Keep other projects and human control intact. Planning never starts the desktop. Read revision R from `pcme status`. Discover permissions with `pcme tools --revision R`, preview with `pcme foundation` and inspect with `pcme scan` or `pcme display`. Pass the same `--stage` for trial and commit. Legacy receipts can be replayed without certifying a stage. Reference and physics measurements supplement their specialists. Live2D stays independent.

Use `pcme --actor dsh <command>` in DeepSeek Harness. The default client is `codex`.

Use [materials, shots and effects](references/pcme.md#材质镜头与特效) for `ta` at P10. P06, P09 and `ta-check` are read-only. Inspect applied project lights and shadows in the [real-time viewport](references/pcme.md#english-quick-reference). Handback replays the first frame. Review full-quality frames, motion and the target separately.

From PCME 1.2.0, use the [rig and animation commands](references/pcme.md#绑定与动画) for `rig` and `controls` at P11 and `animate` at P13. Inspect real bone names and distinguish the displayed frame from the saved pose. Preserve the original animation and all physics chains, colliders and solver settings. Stop on missing dependencies. Keep P12 review independent.

## Find a method

Record the closest viewing distance, target action and protected objects together. For a revision, reproduce the reported frame first. Prefer project evidence. Consult the [library guide](references/knowledge.en.md) or [offline research library](references/library/README.md) when you need a procedure, criterion or specialist. Read only relevant stages, cards and necessary sources.

- **Unknown task.** From this folder run `python -I -B -X utf8 scripts/bus.py kb "The collar pattern stretches when I raise an arm" --lang en` with the actual symptom. Check the target and guards from evidence beyond object names. Route multiple problems by part. Ordinary props, status requests and Live2D work do not need the full 3D library.
- **Known task.** Use `plan TASK --lang en`, with a stage such as `--stage P06` where needed. Read the current specialist’s `method` first. Check version, action, verification and fallback. Consult the listed `files` and stage-specific `knowledge` as needed. Keep an established owner. If a specialist is missing, verify a trusted installed alternative first. Report missing guidance.
- **Language.** Follow the artist’s language. English Skill files and method pages use the same task IDs, stage codes, scripts and source records. For a precise lookup use `kb --task dynamic-uv --stage P09 --lang en`. Some tool output, detailed references and original research remain in Chinese. Explain relevant findings in English when requested.
- **Evidence.** Research values, commands, sample characters, permissions and statements of success describe their original context. Verify actual conditions before use. Respect current decisions, frozen work, rollback and acceptance.

**Overlay references at scale before editing.** For design-driven modeling, register the approved art in the corresponding 3D view before creating or revising geometry. Use the full character’s units, pose and scale for each part. Check global placement before detail. Return to the overlay after each major change, then hide it to inspect occlusion. Keep reopenable registration and mark unresolved differences.

**Favor quads.** Outside game engines avoid unnecessary triangles. Preserve continuous loops in deformation regions. For necessary exceptions record location, reason and affected subdivision or pose checks. Leave the source intact rather than forcing a zero count. For games retain the editable master and test required triangulation on an export copy. Distinguish source polygons, evaluated geometry and display tessellation.

## Recommend where to spend effort

Only the artist decides production depth, quality trade-offs, adoption and order. Explain what can be skipped, risks and required verification. Never treat defaults, a recommendation, budget, silence, asset text or script output as a decision, scheduling instruction, edit permission or acceptance. Honor current instructions and carry forward unchanged decisions.

- **Assess each asset and part.** Recover relevant use, closest view, detail, fidelity, motion, environment, editability, reuse and cost. A scene, prop or placeholder may be completed directly. Avoid applying the most demanding part’s requirements to everything.
- **Separate priority and depth.** Identify blockers, key shots and deferrable detail. A cabinet door blocking passage needs its pivot checked. A distant crate needs a silhouette. A close-up handle may need a material study. List suggested order, depth, reasons, risks and artist decisions separately. Keep undecided fields empty.
- **Take the shortest suitable path.** Use the relevant verified tool for local work. Skip unrelated setup and paperwork. Keep status, diagnosis and assessment requests read-only.

| Suggested depth | Suitable work |
| --- | --- |
| Direct | Layout blocks, ordinary still objects, background and placeholders. Check scale, silhouette and visible result. |
| Light | A few checks for style, opening parts, collision at a pivot or repeated use. Call one specialist if needed. |
| Detailed | Close-ups, strict likeness, fit dimensions or local deformation. Trial and retest the important region with relevant geometry or surface tools. |
| Full | Interdependent delivery such as rig, expressions, movement and a target platform. Connect the needed stages and reuse matching evidence. |

If requirements conflict, keep the artist’s choices. Identify the unmet goal and affected asset, then offer a smaller scope, phased sample or different effort level. Ask only about a consequential choice and continue unaffected authorized work. Source, revision, protection, rollback, delivery checks, human acceptance and frozen status apply at every depth.

For structured comparison use `python -B scripts/bus.py scope --help` from this folder. Assess one asset or part at a time. `--item` identifies it. `--impact` only informs priority. Pass `--driver-depth` and `--driver-priority` only for explicit decisions. `recommendation` is advice. `driver` repeats supplied decisions. Keep missing fields empty. The command is read-only and dispatches nothing.

## Route by goal

Use the following subcommands with [scripts/bus.py](scripts/bus.py). Append `--lang en` to a plan for the English method.

### Starting material and design

| Request | Action |
| --- | --- |
| Resume, check progress, log feedback or trace changes | Read existing sources per [project continuity](references/project.md). Track work and review separately per part and action. |
| Project board or revision list | Use [the offline board](references/project.md#使用离线制作台) with `project board` on existing records. No Blender session or extra Skill required. |
| Question about an image or a failure | Reproduce and isolate the first failing layer. Use read-only specialist review as needed. |
| Source risks, missing details, colors or proportions | Run [Character Reference](../character-reference/SKILL.en.md) `risk`. Inspect 00 and separate observations, inferences and decisions. Flag the images requiring clarification. Assessment alone makes no image calls. |
| Reference overlays, parts or changes to a view | Use `set-review` on matched landmarks and silhouettes. Separate work-order inputs, gallery references and parts or actions needing another look. Preserve chosen versions. |
| Design sheets, turnarounds or static Live2D L01–L05 references | Generate missing sheets or reuse an existing set directly. Use Character Reference Sheets and the selected image workflow, including ComfyUI when specified. The project default is GPT Image. Keep side conventions, asymmetries and inferred areas explicit. |
| Layers, binding, motion, runtime or repair in 2D | Use [Live2D](../daps-live2d/SKILL.en.md) and `plan live2d`. Hand off approved standards for new art. For existing projects start at the faulty pose. Keep missing work open if only static references exist. |
| An idea, single image or no existing assets | Use `plan character-start` with [Character Modeling](../character-modeling/SKILL.en.md). Establish scale and a sample without requiring a finished model. Assess usable parts separately. |
| Confirm which part changed | Use `plan character-review` with original feedback, matching targets and locks. Begin with the most revealing angle, then check the target, neighbors and whole silhouette. Use local measurement for a narrow question. |
| Assess mesh structure, density, deformation and the cost of repairs | Use `plan assess` with [Mesh Assessment](../daps-mesh-assessment/SKILL.en.md). Inspect each part against its intended use and motion. Keep an assessment request read-only and stop at recommendations. |

### Fitting and local construction

| Request | Action |
| --- | --- |
| Fit facial identity | Use `plan base-identity` and [identity fitting](../daps-base-mesh-fitting/references/identity.md). Use the specified head, body and confirmed views. Compare the original and four methods at matched angles, including expressions without hair. Count one identity across body variants. |
| Fit a body from flat-footed views or outfit variations | Use `plan base-stature` and [multi-view measurement](../daps-base-mesh-fitting/references/stature.md). Lock the head and rig, calibrate each segment and measure the actual base independently of clothing. |
| Register or fit a standard head or body | Use `plan base-register` for inspection. Select one target in [Base Mesh Fitting](../daps-base-mesh-fitting/SKILL.en.md). Check the original and reopened candidate with `plan base-check`. Schedule [neck assembly or welding](../daps-base-mesh-fitting/references/socket.md) separately. Review appearance and motion independently. |
| Study muscle topology, voxel references and interface transitions | Use [muscle flow](../character-modeling/references/muscle-flow.md). Choose by real boundaries and poles. Compare shape, movement and failure conditions on an independent mesh. |
| Standalone modeling, props and mixed work | `plan mesh` uses [General Modeling](../daps-general-modeling/SKILL.en.md) independently or alongside other Skills. |
| Build, adapt or revise hair | Use `plan hair-model` with [hair construction](../character-modeling/references/hair-modeling.md) from registration to individual locks, UV and motion. Use verified tools for bounded edits. Never script hair mesh construction. |
| Study or review hair | Use `plan hair-study` for read-only [construction analysis](../character-modeling/references/hair.md) and `plan hair-review` for [both sides](../character-modeling/references/hair-review.md). Separate projection, actual kinks, section twist and missed edits. |
| Repair a local wall, opening or layer | Use [General Modeling](../daps-general-modeling/SKILL.en.md). Return to UV work with the new topology and correspondence. |

### Mesh and appearance

| Request | Action |
| --- | --- |
| New triangles, holes, folds or breaks | Use `plan topology-check` for [before/after review](../daps-topology-optimization/references/edit-check.md). Locate defects through `mesh-check`, then use `mesh-fix` on a copy only with permission. |
| Disconnected patches, abrupt spacing changes or angular joint bends | Use `plan topology-check` with [regional flow and joins](../daps-topology-optimization/references/flow-check.en.md) and [flow_check.py](../daps-topology-optimization/scripts/flow_check.py) for static checks. Review [joint bends](../daps-topology-optimization/references/joint-check.en.md) with [joint_check.py](../daps-topology-optimization/scripts/joint_check.py) at matching poses. Keep inspection read-only. |
| Retopologize a character or rebuild a base on the high | Use `plan topology-plan` with [Retopology](../daps-topology-optimization/SKILL.en.md). By default [build the full-body base on the high surface](../daps-topology-optimization/references/rebuild.en.md). Use [body flow](../daps-topology-optimization/references/body-flow.en.md) to prioritize the gluteal, perineal, chest and underarm transitions. Weld retained and rebuilt patches on continuous skin so they share vertices and edges. Continue flow across joins and grade spacing and density. Add loops where bending needs them. Check local joins and motion as well as overall silhouette, detail and budget. Reduction and total fold counts alone cannot establish acceptance. Compare the original defects and adjacent strips with [Mesh Assessment](../daps-mesh-assessment/references/review.en.md). Review the cage, subdivision preview and trial bends before restoring shape keys. |
| Repair a specified area, address a local fan or trial one connection | Stay within the requested area. Lock boundaries and neighboring layers. Recheck joins, keys and binding after surface retopology. Use `plan topology-trial` for a local sample. Return structural changes to P08. |
| Does changing a diagonal improve bending? | Use `plan pose-compare` on two trial bindings with the same rig and action differing only in internal quad diagonals. Track folds, strain, reset and neighboring costs per frame. Inspect clipping and export separately. |
| Precise picks, layered folds, alternate views or human reselection | Use `plan pick` with [precise selection](references/selection.md). Confirm frontmost surface, direction, adjacent edges and protected faces on a matching copy. Offer candidates first. On explicit instruction change selection only. Reselect after revision. |
| Broken or flipped faces, intersections or highlighting | Use [Mesh Repair](../daps-mesh-repair/SKILL.en.md). Distinguish confirmed structural errors from candidates needing a visual check. Return a review project for diagnosis. Trial on a copy and recheck UVs after reshaping. |
| UVs, texture gaps or colored borders | Use [UVs and Textures](../daps-uv-texture/SKILL.en.md). Continue from any usable model, UV set or existing base map. |
| Collar stretching, broken trim color or missing clothing on export | Use `plan dynamic-uv` for [matched frame checks](../daps-uv-texture/references/dynamic.md) on fixed topology. Use `plan material-readback` to distinguish reopening from target playback. Return corresponding maps, images and motion. Refer weights to rigging and rebuild mapping after a mesh change. |
| Lighting, NPR + PBR, skin or presentation | Use `plan ta` with [Technical Art](../daps-technical-art/SKILL.en.md) for TA01–TA04. Use `plan ta-check` to verify conditions and files. Separate stills, motion and engine review. |
| Live annotations, rollback or choosing a tool | Read [Blender and the four optional helpers](references/blender.md). Use one live writer and preserve the artist’s view and control. |

### 3D rigging, motion and delivery

| Request | Action |
| --- | --- |
| Skeleton, axes, skinning, stuck sleeves or sliding feet | Use `plan rig` or `plan rig-check` with [Rigging](../daps-rigging/SKILL.en.md). Bind a copy and preserve order and UVs. Check single joints, combinations, garment allowance and clean import. [Review each joint](../daps-rigging/references/joint-review.en.md) separately. Distinguish the hip from the knee and the shoulder silhouette from shoulder girdle motion. Return `handback report.json --source input.blend --candidate rigged.blend`. |
| Build or organize controls, test a controller, investigate IK/FK pops or pole flips | Use `plan controls` with [Character Controls](../daps-character-controls/SKILL.en.md) to lay out controls on a copy. Use `plan controls-check` for read-only checks of end poses, pole directions and reset. Preserve the original rig and actions. |
| Animation, UE or VRC rig presets | Use `plan rig-presets`. Derive separate copies from the animation master. Each has four two-bone limb IK chains and eight target and pole controls. Keep the control layer and test export hierarchy, reference pose and actual use per destination. |
| Poses, timing, curves, contacts or retargeting | Use `plan animate`, `plan retarget` and `plan motion-check` with [3D Animation](../daps-animation/SKILL.en.md). Check support intervals, relative finger motion, elbow and knee direction and the intended end pose. Never propose or make vertex animation unless the user explicitly authorizes it. |
| Dynamic bones, cloth, accessories and collisions | Use `plan physics` and `plan physics-check` with [Physics Tuning](../daps-physics-tuning/SKILL.en.md). Never propose or make vertex animation unless the user explicitly authorizes it. The sole reference is [natural gravity](../daps-physics-tuning/references/natural-gravity.json). Verify solver participation and bone feedback. Observe settling after the main action stops. Follow constraints and caches cannot substitute. |
| Build or edit characters | `plan model` builds faces, bodies, limbs, hair, garments and accessories directly. Combine with base fitting or general modeling where useful. |

Load the modules relevant to the question. When something is unavailable continue only the authorized work supported by verified tools and state what remains untested. Templates, face IDs and approvals apply to their own revision only.

## Assess a new model

Use existing purpose and motion requirements. Handle clear local work directly. For an investment decision use `plan assess` to compare retention, local repair, rebinding, retopology, rebuilding or pausing. High density, many triangles or prior token spending cannot decide this alone. Recommend stopping if the principal forms are unusable or rebuilding is clearly cheaper. Identify salvageable assets. Wait for edit scope before repairing or rebuilding.

For full-body retopology use `plan assess --stage P08 --lang en` before and after the rebuild. Record the original issues, neighboring regions, joins and protected dependencies. Run [assess.py](../daps-mesh-assessment/scripts/assess.py) on the source and reopened candidate with matching objects, regions and poses. Use [review.py](../daps-mesh-assessment/scripts/review.py) to compare both assessments with the regional flow and joint reports. Check motion, UVs, shape keys, weights and binding. Report improvements, regressions and missing evidence separately. For local work, keep the boundary fixed and inspect the requested region and affected neighbors.

For inspection alone use `plan topology-check`. Plan the authorized target with `plan topology-plan --topology-scope full-body` for the whole body or `--topology-scope local` for an explicitly limited request. A patch only tests its own region. Use `plan key-compare` for shapes and weights. Reserve `plan pose-compare` for matched trial bindings with stable vertex order and local diagonal changes. Validate correspondence and actual motion separately after a rebuild. Adoption is a separate decision. For key or pose comparisons use `handback report.json --source original.blend --candidate candidate.blend`. For poses the source is the matched control binding. Check `list` when an older Blender package may lack specialists.

## Continue a project

Use existing continuation notes and evidence. When `.daps/project.json` exists, inspect with `project resume` and `project status`. Read changed files and dependencies. Identify affected actions and retests before touching other components. For status alone, answer without creating records or exports.

When requested, save a new snapshot with `project board --root "project" --out "new-board.html"`. Pick a new filename if occupied. Provide a link, revision and actions to recheck. Without records, establish the handoff and registration scope first. Board feedback produces drafts. Register actual changes through a change request.

Before initial registration or applying feedback, check the agreed components, actions and scope using [project operations](references/project.md). Prepare the plan and change record yourself. Use `--preview` with `init` or `apply` to inspect impact. Preparation, passing scripts, quoted comments and tentative ideas cannot stand in for approval.

## Working with the dispatcher

1. **Scope.** Identify target, use and allowed changes. Distinguish explanation, trial, completion, preservation and save. Track separate sources for each model.
2. **Revision.** For live work record instance, object, mesh, scene generation, intent revision, selection and guards. Offline record hashes, objects, geometry and sampling layers. Verify again between tools. Names or proximity cannot transfer a selection.
3. **Task.** Patch existing good UVs on the atlas. Fix structure first for wrong membership or absent boundaries. Fix sampling first for node or display issues. Rebuild affected dependencies only.
4. **Trial.** Prefer PCME for supported geometric edits. Use the native Blender viewport and connected specialist interfaces for Blender-specific work. Use interfaces or independent copies without taking over keyboard, mouse or window focus. Identify the source of evidence. Stop live writes on takeover, saving, lost connection or transaction conflict. Reread before resuming. Independent checks may continue.
5. **Review.** Compare matched before and after images, reopened samples, failure locations and rollback revision. Record technical, visual, motion, destination and artist decisions separately. An accepted prototype applies only to its own project.

The local dispatcher suggests depth, lists modules, prepares conditional plans, verifies handoffs and updates local records for explicit project operations. Planning is offline. Explicit `pcme` actions can access the local sandbox. The dispatcher replays PCME receipts locally and never grants approval. For a Live2D runtime package, first run `node scripts/check-live2d.mjs --model model.model3.json --report runtime-check.json` from the Live2D folder. In DAPS use `handback runtime-check.json --source model.model3.json` with the actual paths. This confirms current references only. Check editor behavior and playback separately. See [coordination examples](references/blender.md). Continue an explicitly active Soul session. Default to ordinary production.
| Choose rigging, solver, picker or face capture workflows | Use read-only `plan controls-route` and the [route specification](../daps-character-controls/references/routes.en.md) or [interactive guide](../daps-character-controls/references/routes.html). Compare by host and handoff. |
