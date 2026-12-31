---
name: daps-base-mesh-fitting
description: Fit a reusable head or body to reference views, one per pass. Protect the other part. Check proportions, facial identity, neck seams, UVs, rig, shape keys and joint motion. Use PCME to register a base and check protected regions across two revisions.
metadata:
  version: "0.4.0"
  parent: daps
---

# Base Mesh Fitting · 素体拟合

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**PCME**　In a configured workspace, prefer the [native bus](../daps/references/pcme.md). From this Skill run `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-base-mesh-fitting` and use `plan <task> --stage <Pxx>` on the same bus. Read only. `base-register` records full-mesh point order, connectivity, skeleton and key dependencies. `base-check` takes `--source`, `--candidate` and the source `--name` to compare protected vertices, corner UVs, binding, weights and relative keys. Resolve unclear scope, mapping or scale first. Keep the single-target fitting, neck and motion checks below. Never substitute a `model` write.

## Fit one part per pass

1. Use the selected references, source and last good revision. Honor an explicit choice. If the request is ambiguous or covers both parts, register and measure only. Ask which to fit first. Never chain two writes automatically.
2. **Head** uses `plan base-fit --fit-target head` or `plan base-identity`. Edit only the selected head region. Lock the body, socket and shared rig. Register eyelids, mouth, jaw, eyes, lashes, brows and teeth. Compare matching front, side and oblique views. Check blinks, mouth opening and reset.
3. **Body** uses `plan base-fit --fit-target body` or `plan base-stature`. Lock the whole head, facial objects, expression keys and their controls. Never reshape the face to match stature. Match measurement poses first. Do not fit a T-pose directly to an A-pose outline. Record a missing head as absent.
4. Work on a disposable copy. Stop edits on welded meshes or coupled rigs if isolation cannot be established. Schedule neck assembly, swapping or welding separately. Discard a candidate with a changed protected part, displaced eyes, an exposed oral cavity, a broken jaw or a failed expression reset. Return to the last good revision.
5. Never script mesh construction or use an MCP to bypass fitting. Use only DAPS and reliable Skills, plugins or extensions already installed and verified for this user. Read-only measurements are allowed. Use [scope checks](scripts/fit_scope.py) to record the target, operation, source, candidate, protected regions and reopened results. Return matched views for visual review.

Start from the artist’s design, available base and approvals. For selection advice, give the judgment and evidence first. For an actual sample, use the [editable plan and commands](references/plan.md) on a copy. The automatic builder covers rigged Blender bases in a rest T-pose with an open neck. Check source and permissions per project. For existing FBX heads compare [two neck joins](references/socket.md). Other poses and realistic DAZ rigs need separate adaptation.

Record scale, rest rig, sockets and order before reusing weights or expressions. Use matching sections for body shape at P04 and targeted depth changes for facial identity at P03. Keep pending measurements blank. See [library routing](../daps/references/knowledge.en.md) or use `python -I -B -X utf8 scripts/bus.py kb --task base-register --stage P02 --lang en` from DAPS.

[Compatibility](references/techniques.en.md#register) · [Body fit](references/techniques.en.md#fit) · [Identity](references/techniques.en.md#face) · [Neck](references/techniques.en.md#neck) · [Outfit fit](references/techniques.en.md#fit-wear) · [Height](references/techniques.en.md#stature) · [Reopen](references/techniques.en.md#proof)

## Show the original first

Show the unscaled Basis, then compare at consistent scale. Keep node graphs, assignments, UVs, vertex colors, original textures and filenames. Relink missing images against package hashes. Unless requested, avoid repainting, changing skin color or substituting bodies, proxy heads, check garments or automatic shading in presentation. Keep clay and wireframe optional. Check compatibility between each head and body variant. If a matching head is unavailable, show the body alone.

Separate objects and welded loops are both valid. Prefer separate parts for facial UV edits, expressions or head swaps. Use identical neck length, head position and silhouette for both. Preserve independent UVs, materials and textures. Use overlapping neck ends to test placement or when the original construction is required.

## Choose the task

| Goal | Action | Verify |
| --- | --- | --- |
| Register and assess reuse | `base-register` reads source hashes, meshes, order, UVs, rig, relative keys, units and mirror state. | Compare faces, edges, key bases and oriented boundaries per object. A variant label alone cannot establish correspondence. |
| Compare proportions on one base | `base-fit --fit-target body` records original shape keys or a new control cage separately. Fix height, head ratio, pose, face and camera for variants A, B and C. | Compare front, side, back, trunk and limb sections and shoulder-to-hip relationship with the original. Letters are trial IDs. |
| Fit flat-footed views | `base-stature` follows [stature and original binding](references/stature.md). Lock the accepted head. Measure both sides, profile depth and top-view reach before adjusting bone segments and sections. | Use garment differences for measuring only. Show original textures with switchable clay. Measure the body itself. Check original materials, UVs, joints, floor and moving neck. |
| Fit a face | `base-identity` uses selected views with held-out landmarks. Compare cage, smooth landmark interpolation, local shape preservation and a joint multi-view solve on one head. | Follow [identity and expressions](references/identity.md). Keep eye bones, keys, independent UVs and socket. Check recognition without hair, then smile, blink, gaze, open mouth and reset. |
| Separate assembly task | [Register both neck loops](references/socket.md#分件接头) on the matched pair. Keep two objects, separate UVs, keys and eye bones. | Check moving positions and shading. Follow [neck review](references/review.md) for expressions, turns, shrugs, nods and reset. With no head, measure the body and socket only. |
| Separate welding task | On an independent copy [create a welded mesh](references/socket.md#头颈焊接副本) while preserving face-corner UVs and resolution per material. | Compare textured, clay, wire and landmark views from the same camera. Check protected vertices, eye motion, seam connectivity, UVs and deformation. |
| Check joints and volume | Use original bones, local axes, constraints and weights. Separate flexion from forearm rotation. Compare original skinning with an independent corrective layer at matching frames. | See [binding and voxel muscle checks](references/motion.md). Keep constraints, rest bones and weights intact during the baseline test. |
| Review and return | `base-check` recomputes from source, opens the candidate in a fresh process and matches the report and attachments. | Deliver the editable file, repeatable commands, inspected angles, issues and rollback. The artist chooses adoption. |

For jumps on a nod, front-neck dents or a jaw crease use [nod and return](references/socket.md#低头与回程) to compare bone centers and compressed contours frame by frame. Test viewer interpolation on frames excluded from fitting.

## If the fit fails

- Stop at registration and diagnosis for incompatible sources, ambiguous axes or sides, branched sockets or mutually driven deformations. Start a fresh plan from a checked neutral copy. Avoid nearest-point index transfers across lids, lips, fingers or templates.
- Separate rest shape, loops, axes, original skinning and constraints. Change one variable at a time and inspect the entire loaded region. Send flow studies to [muscle topology](../character-modeling/references/muscle-flow.md) and weights or controllers to [rigging](../daps-rigging/SKILL.en.md).
- For mesh replacement, welding, seam splitting or reordering, create a topology revision, rebuild mappings, recheck [UVs and textures](../daps-uv-texture/SKILL.en.md) and replay affected actions. Leave accepted assets and the artist’s open scene intact.
- Automation stops at `needs_visual_review` with sign-off empty. Report static fit, shape, identity, full motion, textures, destination and redistribution rights independently. Keep internal gauges out of presentation files and purchased meshes and illustrations out of the generic Skill.
