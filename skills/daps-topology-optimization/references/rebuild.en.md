# Build a full-body cage on the high-resolution surface

[简体中文](rebuild.md) · **English** · [Back to the Skill](../SKILL.en.md)

Build a lighter, editable base mesh directly on the high-resolution surface. Use major loops to control outline, volume and motion. Carry the source detail through to the target output. Store the new mesh separately and keep the original available for snapping, detail transfer and comparison.

## 1　Identify the target surface and scope

- Confirm the source revision, neutral pose, scale, symmetry, shape key values and subdivision level. The high-resolution reference is the surface that carries the intended form and detail. If modifiers supply that detail, retain them and inspect the evaluated surface. With only reference images, report the missing surface and leave shape preservation unverified.
- Inventory the head, neck, trunk, limbs, hands, feet and functional inner layers present in the source. Mark joins between parts. A headless body begins at the neck opening. Identify separately owned or locked parts. Work in patches while accounting for every region and interface in the full-body result.
- Mark silhouette peaks, bony landmarks, plane changes, openings, contact lines and key sections in front, side and back views and characteristic poses. Decide which details need geometry and which can transfer as surface relief. Record source cage faces and triangle equivalents. Allocate loops according to viewing distance, motion and budget.

### Map the annotations

Record the region and layer, form to keep, defect, adjoining strips, endpoints, joins, required improvement, regression checks, camera and failed motion. Inspect the surrounding transition too. Compare small features in close-up and at delivery scale. If the high is a sculpt, compare flow against the existing cage and use the sculpt for form. Declare each reference.

Plan the whole body's continuous loops before deciding what can be reused. Only local work fixes the boundary of a requested patch. Follow the [body guide](body-flow.en.md) from glutes to groin and perineum, breast to axilla and back, and across the joints. Space faces evenly for comparable curvature and function. Grade changes. Spend extra geometry at joints where needed and balance the total budget across the body. Avoid a savings quota per region.

## 2　Lay strips, connect loops and reduce density

**Integrating retained patches.** Match adjacent sections on the same continuous skin. Resolve count and alignment differences on low-strain slopes. Bridge gaps and weld only the corresponding vertices of coincident boundaries. Both sides must share a chain of vertices and edges. Verify existing connections. Joining objects or touching islands does not achieve this. Avoid global distance merges. Respect designed openings, separate walls and removable parts.

Trace both ways through each join. Look for internal faces, disconnected fans, inverted winding, skew and spacing jumps. Rebuild neighboring rows on both sides if needed. Preserve UV corner splits and check weights and keys across the weld. [Inspect regions and joins](flow-check.en.md) and look for splitting, pinches and highlight breaks at rest and in motion.

1. Keep the high-resolution surface as the snapping target in a working copy. Create a mesh for the new cage. Enable the Retopology overlay and face snapping (Face Project). Place the first quad on landmarks and extrude continuous strips. The overlay improves visibility only. Check from the side that the vertices actually sit on the intended surface.
2. Plan counts, start points and orientation at neck, shoulder, hip, wrist and ankle joins. Connect main loops before filling gaps. Use Mirror for symmetric areas and check the center seam and asymmetric details. Snap back to the surface after sliding or relaxing, while holding landmarks. For additional guidance, put Shrinkwrap on the cage and target the high-resolution mesh.
3. Work in isolated layers at lids, lips, armpits, finger webs, groin and inner walls. Isolate target patches and limit affected vertices by region. In Project mode check ray direction, distance limit and face culling. Inspect sections for bridges over grooves, hits on the opposite side and crossings into inner layers. Undo a wrong hit and split the projection region.
4. Trace which loops must continue and which can end in flatter areas. Use three- and five-valence poles to redirect flow and change density away from folds, silhouette peaks and strong stretch. Remove redundant sections on long spans. Add support only where shape or bending suffers. Study reference flow, then choose counts for this body.

When the user supplies a topology reference, compare corresponding wireframe views. Trace a primary loop to the next interface and mark splits, reductions and poles. Locate this body's landmarks and bending range before placing strips. Return matching reference and candidate views. Explain shared flow and changes due to proportions, openings or motion. Identify regions absent from the reference.

| Region | Flow and reduction | Motion check |
| --- | --- | --- |
| Head and neck | Loop around eyelids and lips. Separate upper and lower rims and inner walls. Join jaw to neck. Keep redirects clear of mouth corners. | Blink, open jaw with smile, turn head |
| Shoulder and torso | Follow the clavicle to the shoulder tip, wrap the deltoid into the arm. Connect scapula to rear armpit and lower rib cage to waist. | Raise and reach, twist, check underarm compression and back stretch |
| Pelvis and thigh | Split at the iliac crest toward the groin and gluteal fold. Join the thigh section and reduce density farther down the shaft. | Lift, abduct and squat, inspect volume and close layers |
| Arms, legs, elbows and knees | Preserve muscle transitions along the limb. Allow arc length outside bends and folding space inside. Use fewer rings on straight spans. | Bend and extend, add forearm rotation, inspect sections, pinching and inversion |
| Hands and feet | Connect wrist and palm to knuckles and webs. Preserve digit bends. Link ankle to heel, arch and ball of foot. Prioritize small forms by viewing distance. | Grip, release, oppose thumb and rise on toes, inspect separation and ground contact |

## 3　Recover form and detail

- **Base geometry** carries the silhouette, joint volume, openings, contacts, relief that changes shadow outlines and slider-driven creases. Disable projection aids. Inspect the bare cage, then one subdivision level. If shrinkage, drift or pinched highlights change the form, adjust loop placement, spacing and redirects before adding edges.
- **Detail layers** can carry relief when the target supports multiresolution geometry or displacement. Once the cage is stable, reproject region by region onto subdivided geometry or bake displacement and verify scale and midpoint. With stable UVs, bake shading-only texture into tangent-space normals. Adjust the bake cage and ray range by region. Check misses, bleeding, seams and target tangents. Normal maps cannot restore silhouettes, gaps or joint volume.
- **Comparison** uses fixed cameras and light. Toggle the source, cage wireframe, subdivision preview and target output. Compare overlaid outlines, cross sections, grazing highlights and close-up detail. Two-way surface distances help locate errors. Small distances can still hide a wrong-layer hit. If the target lacks a detail channel, choose a supported representation and test again.

## 4　Review the cage before restoring shape keys

Show a traceable raw cage, a matched subdivision toggle and the most revealing bone-driven trial bends first. Preserve the original keys, drivers, weights and interface inventory. While the layout is changing, list pending transfers and stop at cage review. Defer bulk key restoration, corrective authoring and exhaustive control combinations until approval. Time reconstruction, assessment, review waits and transfer separately. Reuse evidence only when input hashes, poses and check settings match.

Inspect the joint arc at rest, onset, midpoint, extremes, combinations and reset. [Check joint motion](joint-check.en.md) for peak adjacent face normal angles and changes from each cage's own rest state. Replay frames around the first ridge. Look for compressed stacks and a bend concentrated on one edge. Separate support, weights, corrective keys and normals. Add support where needed before smoothing or subdividing.

Review each annotation in its original view alongside the result, neighbors and failed motion. Map landmarks and corresponding surfaces again after changing vertex order. Inspect the worst edge and new locations even when totals improve. Rebuild disconnected patches, migrated defects, damaged neighbors and new motion ridges.

After cage approval, freeze vertex order and connectivity. Transfer or rebuild UVs, materials, weights, shape keys, correctives and drivers. Confirm source faces and interpolation weights on the correct side and layer at neutral. Reuse that correspondence for each key's displacement from its basis. Avoid rematching nearest points per expression. The [key comparison](keys.md) inspects confirmed anchors only. It cannot transfer the surface. Replay the failing action, halfway poses, extremes, combinations and reset. Inspect slip, stretch, collapse, intersections and neighboring layers. Deliver an incomplete candidate if any required function remains untransferred or untested.

Use the [rebuild comparison](rebuild-check.en.md) to check like-for-like budgets, specified regions and two-way surface distances. Inspect outliers in the viewport.

Compare unsubdivided cages with matching coverage and mirror expansion. Report face and triangle-equivalent counts for the whole body and outer surface separately. List evaluated subdivision and export counts separately and explain regional changes. Removing functional inner layers, merging triangles into quads or raising source subdivision cannot establish an outer-surface reduction. Local trials, automatic decimation and remeshing provide intermediate results only. Show full-body flow, budget changes, how details were preserved and deformation evidence separately. Mark gaps as unverified.
