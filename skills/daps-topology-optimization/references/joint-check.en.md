# Joint creases after retopology

[简体中文](joint-check.md) · [Full-body retopology](rebuild.en.md)

Use [joint_check.py](../scripts/joint_check.py) for two cages with different vertex counts. Identify a suspect crease and motion first. Preserve actual weights, keys and corrective drivers. Save both in object mode with matching skeleton, units, frame and neutral pose. The mesh must have one active viewport Armature modifier and no other active viewport modifiers. Check the final production stack separately. Preserve required dependencies.

## Inputs and command

Supply plain JSON. Adapt names, radius, angles and axes to the rig. This example rotates around local X. Include intermediate, extreme and combined poses reproducing the failure. Use **absolute local unit quaternions** in w, x, y, z order on quaternion-mode pose bones. Other controls retain their saved settings. Each pose returns to neutral.

```json
{
  "regions": {
    "elbow": {"bone":"Forearm.L", "radius":0.09, "groups":["UpperArm.L","Forearm.L"]}
  },
  "poses": {
    "mid": {"Forearm.L":[0.92387953,0.38268343,0,0]},
    "end": {"Forearm.L":[0.70710678,0.70710678,0,0]}
  }
}
```

- Shared edges need two incident polygons and a neutral midpoint inside the given radius from the named bone head, in world Blender units. Both endpoints must have positive weight in the union of listed vertex groups. Optional `"exclude_materials":["Inner"]` removes edges touching those materials.
- For explicit regions replace `groups` with `"source_faces":[2,3,5], "candidate_faces":[30,42,43]`. Both incident faces must be in that revision’s zero-based list. The radius still applies. Check matching coverage and layers even when group names match.

Run from the Skill folder in an isolated environment. Add `--candidate-object` if the name changed. Choose a new report path.

```powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python scripts/joint_check.py -- Before.blend After.blend poses.json --object Body --report joints.json
```

## Inspect the results

1. Check `warnings`, `reset_max` and `reset_bone_residual`. The tool rejects differences above 1e-5 in evaluated world matrix elements for the commanded, regional and deform bones. Vertex or matrix reset residuals above 1e-6 trigger a warning. Confirm the expected bend. A rigid translation can also move vertices.
2. `peak` locates the largest angle between geometric polygon normals across an edge. `largest_change` finds the greatest signed increase from that revision’s own neutral. Inspect endpoints, face IDs and world midpoints alongside `p95_deg` to distinguish one ridge from widespread faceting. Match anatomical locations across meshes. Inspect sections to distinguish inward from outward folds.
3. The tool divides the neutral diameter along the bone head-to-tail axis into five equal bands. It sums positive angle increases weighted by neutral edge length. `band_share` shows each fraction or null when no increase occurs. `rise_weighted_deg` is the length-weighted mean positive increase. Compare edge counts in each band and revisit abrupt peaks or concentration in one band. Inspect weights, support loops, poles and correctives.
4. `candidate_minus_source` contains differences of summary measures. The report only requests review. Check intermediate frames, intersections, texture, subdivision and final lighting separately. Compare neutral, intermediate, extreme, combined and reset poses under the same light. See the [diagonal-only trial](pose.md) for same-mesh frame checks.

## Early review and joint regression

Share the annotated views, control mesh, first subdivision and a revealing bend early. Bind extended tests to the same file hash. Recheck affected regions after edits and remap indices on version changes.

- Compare peak, P95, increase over rest and counts above a stated angle. Report sample counts. When density changes, also weight by edge length or adjacent area. Check one ring beyond each transition for displaced ridges and inspect profiles and volume.
- Exercise individual fingers, opposing neighbors, a full grip, combined hip flexion and abduction, and reset on the real rig. Check webs and distant weight spill. Start with extreme poses, then expand combinations using the rig's authored settings. Record interpolation, endpoint policy and worst frames.
- Check evaluated corner cross products against the face normal, minimum angles and retained edge lengths alongside nonincident face contacts. Document baseline contacts, layer choices, shared-vertex exclusions and unsampled intervals. A synchronized grip cannot establish independent finger behavior.
