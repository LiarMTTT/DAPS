# Assessment before and after retopology

[简体中文](review.md) · [Body flow](../../daps-topology-optimization/references/body-flow.en.md) · [Brief fields in Chinese](intake.md)

## Locate source issues

1. For each observation record its layer, camera or pose, visible defect, protected function, adjacent strip and repeatable check. Confirm hidden connectivity and weights on the mesh. Separate external abdominal and perineal flow from functional inner layers. Measure the center, breast root, sternum and axilla separately. Include the gluteal cleft, volume, fold and thigh transition.
2. Use comparable editable cages for flow and the high surface for projection, silhouette and detail. With only a sculpt, record target form and motion, then inspect the candidate on its own. Avoid reporting a cage improvement percentage against a dense sculpt or imposing quad metrics on scanned triangles.
3. Define [world-space boxes](../../daps-topology-optimization/references/flow-check.en.md) for defects, neighbors and sound controls. Choose meaningful reduction metrics in `improve` and non-regression metrics in `guard`. Allow more support at joints. Put ordered candidate vertex IDs in `joins`. Single-file scans use only boxes. Check shared edges, weld and integrate retained patches on continuous skin during production. Document intentional openings and separate layers.
4. Bind each brief to its own hash, groups and indices. Match purpose, target, budget and motion names. Scene selection `scope` is independent of `topology_scope` (full or local). Specify `motion_areas` such as `{"bend":{"Body":["left knee","right knee"]}}`. Each area needs its own matching test and area in `checks`. With no area list, require object-level evidence for that motion. Keep human observations distinct from automated angles.

## Run from the assessment skill directory

Treat weighted regions as motion coverage. Their union can contain the entire mesh. For whole-body work preserve function through remapping and retesting. For static local experiments pass only explicit locked regions in a separate version-matched protection brief.

Replace the sample object and material. Omit the inner material option for a single layer, or remove the saved-shape flag for basis measurements. Use fresh paths and one matched cage at a time. The first command alone measures the original. Use purpose and target options instead of a brief on first intake if necessary. The regional option requires the companion retopology skill. See the [pose specification](../../daps-topology-optimization/references/joint-check.en.md).

```powershell
$bg = @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1')
$top = '../daps-topology-optimization/scripts'
$match = @('--object','Body','--saved-shape','--inner-material','Inner')
& $env:BLENDER_BIN @bg -P scripts/assess.py -- Original.blend before @match --flow-spec areas.json --brief original.json
& $env:BLENDER_BIN @bg -P scripts/assess.py -- Candidate.blend after @match --flow-spec areas.json --brief candidate.json
& $env:BLENDER_BIN @bg -P "$top/flow_check.py" -- Original.blend Candidate.blend @match --spec areas.json --report flow.json
& $env:BLENDER_BIN @bg -P "$top/joint_check.py" -- Original.blend Candidate.blend poses.json --object Body --report joints.json
python -I -B -X utf8 scripts/review.py before after --scope full --flow flow.json --joint joints.json --report review.json
```

Use `--scope local` for a patch. If motion data are unavailable omit the joint command and `--joint` and document the gap. Match `--angle-deviation` and `--area-ratio` in both scans and the flow comparison. For renamed meshes use each actual object name and specify the new one with `--base-object` for flow and `--candidate-object` for joints.

## Review

- Verify source and candidate reports first. The comparison checks receipts, hashes, objects, frames, sampling modes, boxes and statistics. Resolve missing dependencies, emptied groups, renamed layers and changed drivers. Matching names alone cannot confirm correct transfer.
- Inspect original skewed corners still present, neighboring regressions, area jumps and cross-seam flow. Moving points breaks exact matching. Only declared joins are tested. Document why no join applies when appropriate.
- For each region the motion report lists the largest and smallest peak differences and the largest difference in increase from rest. It filters stationary regions. Rigid travel alone does not prove joint rotation. Peak and change may involve different edges. Inspect first onset, extreme, combined poses and reset. Distinguish loop support, weights, corrective keys and normals. Fewer isolated key warnings cannot validate bound motion.
- A blocked report identifies failed goals, interface issues, new defects or missing dependencies. Other results require review. Neither signs off. Check undeclared joins, continuous motion, volume, intersections, shading, UV content and detail independently.

## Calibrating with annotations

**Trace the strip before judging a pole.** Inspect both sides of the thighs and calves, the lateral hip, scapula to upper arm, ribs below the chest, lumbar midline and base of the neck. Compare surfaces on the same layer under similar curvature and load. Follow both edge directions through each mark. Look for interrupted loops, isolated diamonds, reversals and strips that bunch up and spread abruptly. Identify the silhouette, opening or bend served by each turn. Valence three or five alone cannot establish a defect. Follow the flow until spacing and direction recover, beyond two rings if needed. Compare trial-bend highlights.

Keep screenshot-only findings tied to their views and pending localization on the model. Pixels cannot establish indices, valence or welds. Choose a comparable unmarked area on the same side and confirm it with a human before using it as a keep example. Check both sides independently. A mirrored defect makes the opposite side an unreliable control.

Keep hashes, control and parent face indices, hit position, pose, camera and comment. Validate the version and recover the control face. Inspect its first and second rings via shared edges. Report the center and surrounding bands separately. Cross versions by corresponding surfaces in the same layer. Collect both problem and keep examples, track missed defects and false alarms, and retest on another pose or region before changing general thresholds. Mark pending calibration when human examples are unavailable.

For full bodies, distinguish rebuilt face-cycle boundaries from the extent of repositioning on retained topology. Check opposite use of each shared edge, connected fans, spacing and direction. Compare functional layer interfaces separately against original paired vertices. Report local regressions even with better aggregate scores. A lower peak with a higher joint P95 warrants review along with isolated finger movements, combined controls, and intermediate fold and contact checks.
