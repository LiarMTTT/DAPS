# Study a working rig and rebind independently

[简体中文](rebind.md) · [Skill](../SKILL.en.md) · [Tool contract](verification.md)

## Separate study, first attempt and review

Study the intact author setup to learn how the saved character, outfit, controls, drivers, masks and modifiers work together. Interpret deliberate contact in that context. For an independent attempt, keep the original pivots, axes, groups, weights, actions, corrective shapes and posed positions on the reference side until the first rig is saved. Treat later changes as review. Count characters separately from meshes, alternate outfits, format conversions and levels of detail. New poses alone test new motions.

1. Record source file, archive member, digest, units, orientation and mesh identity. Keep the original and a rollback point. On an authorized copy, take the neutral basis without applying a posed armature. Remove bone parents, modifiers carrying the rig, constraints, vertex groups, keys, animation, drivers and attributes that encode the answer. Check for residual armatures, actions and links. Preserve correspondence for vertex order, original faces and UVs. Record conversions and how mirrored points were identified.
2. Use front, side and oblique views to place pivots and establish bend planes. Check small rotations in each direction first. Partition nearby surfaces using connectivity, normals and limb axes. Supply explicit joints and vertex weights to [bind_copy.py](../scripts/bind_copy.py) under its documented single-mesh contract. Keep the controller and deform roles distinct. Removing a binding on an authorized neutral copy does not authorize disabling any dynamic chains in an animation or physics project.
3. Save the first rig, input and weight fingerprints, control intent, joint commands, region selection and camera choices before consulting the target. Reopen in a fresh process and test both sides, reverse motion and reset. If target data influenced a trial, label it as review. Preserve the original attempt.
4. On the reference, check actual rotations and end positions after nudging the controls. If FK does not drive the chain, inspect switches, constraints, action overrides, poles and native IK. Express motion in a common character frame and convert each axis to its own rest local frame. State whether controls, end targets or actual bone poses were matched. Record limits and discrepancies. Independent skeletons need matching mesh correspondence and motion intent. Bone names and counts may differ.

## Read the surfaces in motion

- **Shoulder.** Measure the initial angle from vertical. Near arm-down, select pairs of side-chest and inner-arm samples at several heights and offsets scaled by upper-arm length. Identify each side by surface direction and connectivity. Retain triangle vertex IDs and barycentric coordinates. Track the same points with arm down, shrug alone, horizontal reach and overhead reach. Compare the spine, shoulder girdle and upper-arm shares and the travel of each surface. A gap can arise because the chest followed the arm. Signed projections describe ordering along one direction.
- **Elbow and knee.** Sample longitudinal sections through the pivot and on either side. On each surface read where the distal group reaches 20%, 50% and 80%. Define a proximal positive axis and subtract within each section before summarizing. Offsets can have opposite signs across rigs. Inspect true polygon boundaries separately from tessellation diagonals. Check the side and rear silhouettes before interpreting length or area changes.
- **Forearm.** Compare hand rotation with a separate forearm command. Remove upstream swing and measure radial rotation in several bins between elbow and wrist. Check limits, twist helpers, constraints and internal B-Bone segments. A single group can produce a graded response. Do not derive weights directly from surface angles.
- **Hip, knee and correctives.** Test each hinge and a combined pose. Record actual angles, key changes from rest and the front and back response. Some curves plateau or fall. On authorized diagnostic copies, preserve all required dynamic chains. Hold the input steady and separately test pivot, weights, segmentation, blending, smoothing and key response. Restore and remeasure between tests. Percentiles of separate effects cannot be added.
- **Opposite-side motion.** Estimate the centerline from the actual pairs of shoulders, hips, knees and ankles. Check group names, normalized contributions, source mask membership and unilateral motion. A small contribution from a distant finger can cause substantial movement. Test the individual finger, wrist and whole arm separately.
- **Outfits.** Track original polygon identity through the saved mask stack. Keep rest contact, newly intersecting polygon pairs, crossing samples, pairs with both faces retained and visible problems separate. Tessellation alone can change counts. Inspect thickness, openings, occlusion and garment shape from the intended views. Avoid introducing clearance solely to reduce a count.

## Compare the same vertices

[skin_compare.py](../scripts/skin_compare.py) is a read-only NumPy module that consumes one pair of measured poses at a time. Compute layout fingerprints separately using the ordered polygon corners and polygon sizes of each actual mesh. Verify provenance, UVs and neutral points independently. A layout fingerprint alone cannot prove identity.

~~~python
from skin_compare import layout_key, compare_pose, surface_point
a_id = layout_key(len(a0), a_corners, a_sizes)
b_id = layout_key(len(b0), b_corners, b_sizes)
row = compare_pose(a0, a1, b0, b1,
    reference_layout=a_id, trial_layout=b_id, regions=point_sets,
    mm_per_unit=1000, rest_tolerance_mm=0.01, command=pose_id,
    response={"reference": a_observed, "trial": b_observed},
    reference_kept=mask_on_original_ids)
tip = surface_point(a1, three_original_ids, barycentric)
~~~

Use four N by 3 position arrays in the same space. Here coordinates are in meters. Choose tolerance from actual capture precision. Freeze named sets of unique vertex IDs before viewing the target. Overlapping regions must not be counted as distinct points. Supply measured response notes on both sides. The optional boolean mask refers to original vertex IDs. Pass None if unknown. It cannot establish camera visibility. Track an existing face with three original corner IDs and nonnegative barycentric weights summing to one.

The module reports the length of (trial pose minus trial rest) minus (reference pose minus reference rest) per vertex. It records the regional median, P95, peak index, peak vector and each side's own motion. Check reset on each side even if both drift together. Investigate correspondence before comparing mismatched data. Preserve source digests, editable projects, controls, same-camera views, failure cases and untested items. The comparison measures reproduction and cannot sign off appearance, causality, exports or the authenticity of input measurements.

## Measure elbow and knee transitions on the rest surface

[skin_bands.py](../scripts/skin_bands.py) is a read-only NumPy helper. Use the same reference joint, elbow-to-wrist or knee-to-ankle direction, triangles and planes on both sides. When using different centers, label these measurements as local to each rig. In this example all positions are in meters.

~~~python
from skin_bands import section_crossings
from skin_compare import surface_point

sections = section_crossings(rest, triangles, distal_weights,
    center=joint, distal=next_joint, posterior=(0, 1, 0), mm_per_unit=1000)
for row in sections:
    hit = row["front"]
    if hit is not None:
        point = surface_point(posed, hit["corners"], hit["barycentric"])
~~~

- Use triangles from the original rest mesh. For each vertex supply a normalized scalar from a single distal bone or the sum over its deforming descendants including itself. Label the convention. Read helpers and constrained segments separately. Weight sums alone cannot predict actual motion.
- The example character faces negative Y. Positive transverse direction follows the cross product of the proximal and posterior directions. Defaults sample transverse offsets of 0, ±2.5% and ±5% of segment length at 20%, 50% and 80% influence. The radius, axial half-length and minimum side separation default to 0.5, 0.32 and 0.015 segment lengths. These are search windows. Filter nearby limbs, clothing and disconnected surfaces first, retaining original corner IDs.
- The selected crossing increases toward the distal joint and lies closest to the joint along the axis. Missing front or back hits return `None`. Candidate counts include triangles sharing a boundary. Inspect ambiguous hits and their face normals. Leave gaps unfilled. Positive `proximal_mm` points toward the proximal joint. Subtract elbow back from elbow crease, or kneecap from knee hollow, at matching offsets before taking the median.

## Findings from independent binding

These examples cover five characters, one in two mesh densities. Their measurements illustrate diagnostic choices and carry no universal target values.

1. Separate upper-arm and shoulder-girdle motion. In one example both versions barely moved lateral chest samples when lowering the arm. A separate 12° shrug exposed excessive shoulder-chain influence, with median 29.84% on the trial versus 0.14% on the original. Draw separate candidate boundaries over the chest and back. Preserve intentional contact.
2. The sign of the front-to-back half-weight offset varied across elbows. Check fold loops, rotation center, segment structure and helpers before choosing a direction. In one 90° forearm turn the first band of skin rotated about 33° on the original and 79° in the single-segment trial. A hand-only roll missed that difference.
3. Test hip flexion alone, then the knee, then both. In one combined pose the trial hip was about 30 mm higher and knee about 22 mm lower, with a knee-region P95 near 87 mm. Inspect depth in side and overhead views. The densest loop may lie away from the pivot.
4. A knee helper reading local shin rotation while the shin copies the helper tail position can yield stale first reads. Save the first observation, refresh history, reverse replay, jumps and reset. Exclude unstable poses. Keep any playback proxy separate and verify it point by point against the original.
5. Separate hands, finger branches and nail islands before assignment. Connected-component size alone can confuse a whole hand with an isolated piece. Hands may overlap hip height. Probe each of the ten fingers and inspect neighbors and the other hand. A hand-level allowlist can miss a swapped finger. A supplementary check isolated vertices where each version assigned over 90% to a different digit. Drive each implicated finger separately and record the peak vertex and adjacent faces. A few wrong vertices can leave P95 at zero. The cutoff belongs to this diagnostic only.

### Single-axis diagnostic

For a common rest point `x` and measured common rotation `R`, define `u(P) = (R − I)(x − P)` with pivot `P`. Let `w` be the cumulative chain influence and `d` the measured displacement. For one joint at a time, check the following vector identity.

~~~
dB − dA = wB (u(PB) − u(PA)) + (wB − wA) u(PA)
          + (wA u(PA) − dA) + (dB − wB u(PB))
~~~

The terms describe pivot displacement, chain-weight difference, reference residual and trial residual. Check equality per vertex before aggregating. Order matters and quantiles are not additive. A residual may include translation, segmented bones, constraints, preserve-volume skinning or driven keys. Re-test combined motions as separate joint probes before attribution.

For a second view of local bending, subtract the mean displacement-difference vector over a fixed region before summarizing residual lengths. The remaining difference still includes orientation. Keep the unaligned measurements and matched cameras. Label any camera-only translation used to inspect contours. Leave both surfaces untouched.
