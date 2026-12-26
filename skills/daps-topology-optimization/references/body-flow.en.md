# Body loops, density transitions and joint corrections

[简体中文](body-flow.md) · **English** · [Full-body rebuild](rebuild.en.md)

**Full body**　Integrate retained patches into the flow of the whole body. On continuous skin, match landmarks, edge counts, winding and spacing across each join. Redirect loops on gentle slopes to reconcile counts. Bridge gaps or weld matching vertices in sections. Remove overlapping faces and duplicate edges. Trace loops through each seam and check shared geometry, curvature and weight continuity. UVs may split at face corners. Preserve intentional openings, separate parts and distinct inner and outer walls.

**Local repair**　Lock the surrounding mesh, interfaces and neighboring layers. Reconnect to the original boundary. If resolving a count mismatch requires work beyond that boundary, identify the conflict and the additional area needed. Preserve the original.

## From reference to high-resolution surface

Compare front, side, back and posed wireframes. Trace where an edge branches, which volume it wraps and where it ends. Mark the corresponding bony landmarks, silhouette peaks, compression folds and contact lines on the high. Lay the main strips directly on that surface before filling transitions. Use the target's own sections and motion for regions missing from the reference. Do not replace manual edge routing with automatic remeshing, bulk fitting or a transplanted reference mesh.

Before thinning a region, identify the contour, opening or motion each loop controls. Stagger three- and five-valence poles on gentle slopes. Snap back after sliding edges and check spacing in oblique views and grazing light. If nested boxes, isolated diamonds or tapered slivers serve no function, remove them back to the first clean perimeter and reroute the incoming edges.

## Pelvis, buttocks and thigh roots

- Route strips from the sacrum along the iliac crests toward the outer hips. Follow the gluteal cleft at the midline. Return each wall to its own side. Wrap curved strips over the fullest part of each buttock, checking projection in profile and width from behind. If vertical edges crowd the cleft or horizontal rows flatten the volume, split the convergence and redirect edges toward the outer slopes.
- Follow the actual infragluteal fold with room on both sides. Fade it toward the outside. In front, turn the groin crease toward the adductors and connect laterally to thigh sections. Avoid a tight ring around the entire thigh or a row of reductions at one height. Raise and abduct the leg, then squat. If the buttock collapses or the thigh develops a ridge, move reductions away from peak stretch and restore a continuous arc.

## Lower abdomen, external genitalia and perineum

- Isolate the outer surface and functional inner layers. Mark openings, contacts, thickness and shape-key regions on each layer of the high. Keep support at actual folds and moving rims. Split lower abdominal strips toward the hips and inner thighs. Rebuild any dense fan converging on the anterior perineal midline. Reconnect nested loops and small diamonds that lack corresponding relief to the abdominal wall.
- Inspect individual sections after thinning the exterior, then inspect joins with all layers visible. Reduce inner layers according to function, preserving openings, sliding room and driver range. Combine leg closure, abduction and hip flexion with the relevant keys. If surfaces stick, intersect or flatten an opening, undo the cross-layer projection. Isolate the correct wall and side, place the points again and verify correspondence.

## Rib cage, breasts and shoulder girdle

- Establish the sternum, costal arches and lateral rib cage. Route loops around the breast root, outer arc and lower fold. Preserve the inner profile while removing redundant, evenly spaced concentric rings. Where spokes crowd a single vertex, use a small quad patch at the center. Terminate excess radial edges progressively on shallow arcs. Stagger outward splits according to circumference and contour. Adjust spacing ring by ring to avoid a sudden jump from tiny faces to broad ones.
- Turn each medial border into longitudinal strips over the sternum. Rebuild narrow wedges between the breasts. Fan out along the clavicle from the neck notch to the shoulder tip and wrap the deltoid into the upper arm. Leave unfolding room at both axillary folds. Run oblique strips from the lower scapula toward the rear armpit and flank. Raise the arms, reach and twist. If the chest pulls to a point or the armpit pinches, reroute slivers at the inner clavicles and axilla, then review shoulder and arm weights.

## Abdominal wall and flanks

Keep local navel loops only for actual indentation. Direct their outer edges along the rectus abdominis and obliques. Trace continuous strips from the ribs to the iliac crest and from the scapula to the lower back. Distribute mid-back star poles and crowded flank edges into low-strain areas. Combine a side bend with a twist. Check that the compressed side can fold and the stretched side stays smooth. Adjust strip width and direction wherever steps or pinches appear.

## Remove angular artifacts in motion

1. Mark joint axes, bony landmarks and folds at elbows, knees, wrists, ankles and digits. Carry stretch through continuous outer sections. Leave room for compression and contact inside bends. Add support along an undersampled outer arc. Move or remove rows that stack inside. Distribute forearm and lower-leg twist along the shaft, keeping neighboring sections aligned.
2. Lock camera and lighting. Play flexion, extension, twist and combinations slowly. Pause at the first rough frame. Compare the high, raw cage and subdivision preview. Inspect silhouette, sections, inversions, intersections and highlights.
3. If a corner exists at rest, adjust edge placement, poles and face width, then snap back. For jagged motion, trace adjacent vertex paths and check joint axes, abrupt weight changes and unintended influences. Add edges where the local arc lacks support. Once skinning is stable, correct pose-specific volume loss with a corrective shape and test intermediate blends.
4. If silhouette and sections are smooth but shading breaks up, inspect face orientation, split normals, sharp edges, triangulation and baked tangents. Change one factor at a time. Replay the original failure through the extreme and back to neutral, checking neighboring areas, seams and detail.
