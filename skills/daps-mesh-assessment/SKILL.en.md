---
name: daps-mesh-assessment
description: Assess mesh structure, density, flow and deformation at any stage. Compare repair, retopology and rebuilding. Audit patches, regional spacing, dependencies and joint faceting before and after local or full-body retopology. Use PCME for rest-mesh and shape key coverage checks.
metadata:
  version: "0.3.0"
  parent: daps
---

# Mesh Assessment · 网格体评估

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME**　In a configured workspace, prefer the [native bus](../daps/references/pcme.md). From this Skill run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-mesh-assessment` and use `plan <task> --stage <Pxx>` on the same bus. Read only. Run `pcme geometry --source <file.pcme> --inspect assess` separately on the source and reopened candidate. Keep the full mesh and matching regions. Compare original faces, shape key coverage and warnings. Never infer global density from a patch. Check evaluated modifiers, joint bends and motion separately. Return advice only.

**Assessment boundary.** DAPS read-only measurement and diagnostic tools may support this review. Counts and script success cannot replace inspection of the artwork, actual mesh and intended motion, or turn a review into bulk vertex edits or mesh generation. Subsequent asset work uses documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task.

Assess any mesh or selected region during construction, revision or handoff. Check dimensions, connectivity, density, face budget and edge flow against its purpose. For a static object, examine surfaces, seams and assembly clearance. For deformation, check the intended poses, weights and shape keys. Import review is one use case.

Answer which parts of this revision are worth keeping for the intended use. Review a saved file directly or take a handoff after import, before rigging, after repeated failed repairs or when the budget changes. Assess without modifying the source or signing off for the artist. With screenshots alone, describe visible evidence, missing views and limits on judging connectivity.

Confirm whether the request is an assessment or an approved repair. Include UV changes, shape-key preservation and reweighting in the estimate for the head, body, clothing and hair. Only test repairs on a matching copy when authorized.

[Compare costs](references/techniques.en.md#budget) · [Assess mesh structure and deformation](references/techniques.en.md#accept) · [Test a bend before retopology](references/techniques.en.md#salvage). See the [library guide](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --task assess --stage P02 --lang en` from DAPS.

## Review both ends of retopology

Use the [paired assessment procedure](references/review.en.md). Asset selection determines which objects to read. The requested local or whole-body scope determines coverage. A priority area cannot narrow that scope.

1. Record each issue, layer, camera, neighboring strip, failing pose and detail to preserve on the source cage. Include sound control regions. Use the high surface as the projection and detail target. Measure regional spacing in context of function and curvature. Separate independent layers. Send the `assess.py --flow-spec` baseline to [Retopology](../daps-topology-optimization/SKILL.en.md).
2. Measure the candidate on the same masks and pose. Trace the [body loops](../daps-topology-optimization/references/body-flow.en.md). Local work must respect the locked exterior. For whole-body work verify shared vertices and edges across all retained skin patches, flow, density, curvature and weight transitions. Reconcile both assessments, flow and pose reports with `review.py`. Return persistent defects, regressions on neighboring strips and new hard folds with their locations and poses.
3. Keep isolated key tests, bound movement and subdivision appearance separate. Cover both sides, onset, worst pose, combinations and reset. Lower counts or fewer static flags alone cannot demonstrate improvement. Reports never grant editing permission or signoff.

**Review the full-body cage separately.** Before restoring shape keys, compare the high, raw base and subdivision preview. Trace loops along smooth trunk and limb strips, inspect merges and welds, and compare trial bends on both sides. List pending keys, drivers and final weights. Keep missing-dependency warnings visible. Stop here while the cage awaits approval. After approval, assess the transfer and full motion separately. Cage approval never signs off the rig, keys or finished asset.

## Gather evidence that can change the decision

1. Recover the use case, closest camera, device, budget, required actions, protected regions and available sources. Ask only for a missing choice that affects the decision. Preserve originals and approvals. Start with inexpensive checks.
2. Follow [intake and scanning](references/intake.md) to load the related meshes in the background. Compare the control mesh, evaluated modifiers and real export. Match clay, wireframe and textured views. Rule out textures, bone axes, weights, drivers, modifiers and viewport settings before recommending retopology. Use [mesh repair](../daps-mesh-repair/SKILL.en.md) to localize defects.
3. Trace **every region affected by each key**, including hair curls, eyelids, cuffs, knee correctives and folding props. For unkeyed regions use planned actions, selections or vertex groups. Check how subdivisions support silhouettes, creases and intermediate shapes. Compare flow along movement with neighbors and similar regions. See [geometry and coverage](references/geometry.md).
4. Reproduce the hardest action. Test neutral, intermediate and end values of single keys, adjacent combinations, extremes and reset. Record the first failure and worst pose. Keep all dynamic bones active and preserve the original setup. Compare driver inputs, each chain’s solver output and skinning on the same frame. Report any missing runtime requirements. Density, triangle fraction, high-valence poles and static counts prioritize inspection. Preserve dense regions of unknown purpose.

## Recommend what to keep

Use the [cost comparison](references/intake.md#如何取舍) per component. A close-up face, distant still and real-time avatar have different requirements. Exclude past time and token costs from future benefit. If major forms are unusable or downstream rework clearly exceeds rebuilding, recommend stopping the repair. Identify salvageable assets, evidence and the smallest restart.

Give the decision, scope, strongest evidence, dependencies to protect, options and cost ranges, gaps and next step. Label automated, visual and motion evidence separately. When evidence conflicts, limit expansion and choose one discriminating sample. Stop at advice for an assessment-only request. Start [topology work](../daps-topology-optimization/SKILL.en.md) or other edits only when authorized.
