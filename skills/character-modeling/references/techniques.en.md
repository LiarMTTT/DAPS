# Character Modeling · 角色建模

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Start with recognizable features](#intent) · [Match a camera and identify conflicting views](#camera) · [Block the whole character at one scale](#mass) · [Trace a mismatch in major forms](#mass-proof) · [Recover eye shape in a three-quarter view](#face) · [Separate proportions from joint folding](#body) · [Calibrate footwear and grips from contacts](#shoe) · [Identify the lock that actually changed](#hair) · [Fit garment layers and rigid details](#layers) · [Protect the editable source before topology lock](#mesh) · [Separate pattern errors from shape errors](#texture) · [Hand lighting issues to technical art](#light) · [Reproduce a bend from body to clothing](#joint) · [Split and recombine expression keys](#expression) · [Locate a motion fault by layer](#dynamic) · [Find the first point of data loss](#roundtrip) · [Retest affected dependencies after a local edit](#release)

[Fold in the eye rim and build the mouth cavity](#mouth) · [Leave length outside a bend and room inside](#hinge) · [Build palm arches, thumb web and instep](#grip) · [Move only the specified lock](#strand) · [Build panels and attachment points from the pattern](#cuff) · [Distinguish hair base, main locks and shading layers](#study) · [Check sharing and section twist](#strand-proof)

<a id="intent"></a>

## Start with recognizable features

**Task** `model` `character-start` **Stage** `P00`

**Procedure** Use purpose, closest camera and key action to constrain shape. Draft proportions with head, hair mass, hem and support foot. Use head lengths when height is unknown. Offer two trials only for ambiguities affecting silhouette.

**Check** Hide color and accessories and check whether the choices still read. Separate specified, visible and provisional facts. Verify the plan assumes no unavailable base mesh.

**If it fails** If only fine marks differ, revisit large proportions. Assess usable parts separately and fill gaps with primitives.

**Local files** [character-start.md](character-start.md)

**Research records** [P00-K-GEN-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-gen-01) · [P00-T-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-t-01) · [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01)

<a id="camera"></a>

## Match a camera and identify conflicting views

**Task** `model` `character-start` `character-review` **Stage** `P01`

**Procedure** Keep the source aspect. Fix support foot and crown. Vary focal length and distance together while comparing shoulder, hip and knee residuals. Lock the best camera before reshaping. With no profile use crown, hairline, pupil, nose base and chin to constrain two skull depths.

**Check** Overlay the matched view. Hide the art and inspect oblique and profile views. Compare directions of errors. Adjust depth locally if projection is correct but the side is flat.

**If it fails** If landmarks drift together, revisit framing, camera and pose. Record contradictory proportions separately. An average cannot settle design intent.

**Local files** [character-start.md](character-start.md)

**Research records** [P01-K-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-gen-01) · [P01-K-PRO-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-pro-01) · [P01-T-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-t-01) · [P01-D-GEN-03](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-03) · [P01-D-GEN-04](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-04) · [P01-D-GEN-05](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-05) · [P01-D-PRO-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-pro-01)

<a id="mass"></a>

## Block the whole character at one scale

**Task** `model` `character-start` **Stage** `P02`

**Procedure** Place low-density head, trunk, limbs, clothing and main hair masses. Separate fingers, cuffs and thighs to prevent fusion during resampling. Without a production rig, use temporary rotation-only pivots for the reference pose.

**Check** Alternate black silhouette and clay at a fixed crop. Check extremities, support, arm-to-waist gaps and how hair covers the face. Return to rest for joint spacing.

**If it fails** If matching needs bone scaling, separate camera, segment length and torso depth. Adjust the coarse form and repose. Keep the pre-detail revision.

**Local files** [character-start.md](character-start.md)

**Research records** [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P02-K-PRO-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-pro-01) · [P02-T-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-t-01)

<a id="mass-proof"></a>

## Trace a mismatch in major forms

**Task** `character-review` **Stage** `P02`

**Procedure** Save matched overlays at one resolution. Also capture untextured, undecorated clay turn views. Compare head width, shoulder slope, hair outline, negative spaces and support.

**Check** If the overlay matches but the turn fails, check depth and balance. If only the final materials fail, test normals and key light.

**If it fails** Change the one mass affecting the most views first. Keep good angles as controls and identify new errors by part.

**Local files** [character-review.md](character-review.md) · [check_targets.py](../scripts/check_targets.py)

**Research records** [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P02-K-PRO-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-pro-01) · [P02-T-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-t-01)

<a id="face"></a>

## Recover eye shape in a three-quarter view

**Task** `character-start` `character-review` **Stage** `P03`

**Procedure** Identify painted eyes, overlays or solid geometry. Lock front spacing, cheek width and jaw silhouette. Test small depth changes at the outer corner and lid. For textured faces start with a local overlay. For solid eyes check the rim fold and corneal gap.

**Check** Turn continuously from front to profile while checking corner, iris occlusion and catchlight. Try a half blink, side glance, open mouth and reset. Protect approved expressions.

**If it fails** For bulging eyes, widening or stretched texture, return to the original and compare camera, overlay and minimal local shape changes independently. Avoid global densification for a projection issue.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P03-K-PRO-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-01) · [P03-K-PRO-02](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-02) · [P03-D-GEN-02](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-d-gen-02) · [P03-D-PRO-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-d-pro-01) · [P03-T-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-t-01)

<a id="body"></a>

## Separate proportions from joint folding

**Task** `character-start` `character-review` **Stage** `P04`

**Procedure** Measure from shoulder, pelvis, elbows, knees and soles. For fitting lock the head and neck, wrist and ankle sockets. From scratch place rib cage, pelvis and limb axes. Test bends around provisional pivots on a copy. Inspect compression and extension separately.

**Check** Compare the body alone at rest, arm raise, bent elbow, squat and reset. Inspect joint centers and loops for base failures. Check layers if only clothing fails.

**If it fails** Revisit proportions for rest errors. For collapse in motion, test pivot, weights and topology separately with a matched pose.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01) · [P04-D-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-gen-01)

<a id="shoe"></a>

## Calibrate footwear and grips from contacts

**Task** `character-review` **Stage** `P05`

**Procedure** Subtract forefoot sole thickness from rear support height to estimate effective heel rise. Use support spacing for arch and ankle. Test a temporary fitting pose. Use a cylinder or actual handle for palm arch, thumb opposition and webbing.

**Check** Inspect ground contact and toe space barefoot, flat, at target heel height and on toes. Check grips from palm and little-finger sides. Release to verify finger lengths.

**If it fails** For floating feet separate pelvic height, ankle and toe roll. Try reversible masks for shoe clipping. Preserve original feet and keys.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P05-D-GEN-03](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-d-gen-03) · [P05-D-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-d-pro-01) · [P05-T-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-t-01)

<a id="hair"></a>

## Identify the lock that actually changed

**Task** `character-review` **Stage** `P06`

**Procedure** Trace front, rear and fringe locks from roots to tips. Mark sides and occlusion. Lock ears, cheeks, other strands and shared sections. Establish main paths and negative space on the same head before thickness or flyaways.

**Check** Check the eye opening from the front, overlay at the tragus in profile and inspect roots and gaps from behind. Run check_targets.py on targets and controls, then inspect other areas inside the same object.

**If it fails** Return to the pre-edit copy if the target stayed still or guards moved. Check shared curves, connected regions and proportional falloff. If the hair merges only under light, inspect materials.

**Local files** [character-review.md](character-review.md) · [check_targets.py](../scripts/check_targets.py)

**Research records** [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P06-T-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-t-01)

<a id="layers"></a>

## Fit garment layers and rigid details

**Task** `character-review` **Stage** `P07`

**Procedure** Compare body, inner layer and coat circumference at corresponding sections. Check local armpit, shoulder and back gaps. Separate removable pieces, coverage masks and hardware. Compare nearby loops and weights.

**Check** Inspect inner layer alone, full outfit and after removing the coat. Replay arm lift, crossed arms, twist and squat. Check neckline, under-sleeve and badge shape.

**If it fails** At rest adjust pattern and thickness. For motion-only clipping check weights or collision. Use stable anchors or separate bones for flattening hardware.

**Local files** [character-review.md](character-review.md)

**Research records** [P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P07-T-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-t-01) · [P07-D-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-d-gen-01) · [P07-D-GEN-02](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-d-gen-02)

<a id="mesh"></a>

## Protect the editable source before topology lock

**Task** `model` **Stage** `P08`

**Procedure** Record polygon types, openings, duplicate faces and key dependencies separately on cage, evaluated mesh and export. Keep a light cage. Mark intended eye, mouth, cuff and pattern boundaries.

**Check** Disable subdivision for original faces. Enable it to inspect cuts and highlights. Favor quads outside engine delivery and document necessary triangles and deformation impact.

**If it fails** Undo the last local operation for new defects. Send damaged faces to mesh repair and flow or key-region mapping to topology. Retest UVs and motion after connectivity changes.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="texture"></a>

## Separate pattern errors from shape errors

**Task** `model` **Stage** `P09`

**Procedure** Apply unlit color, checker and final pattern to one mesh in succession. Lock panel edges and overlap. Mark alignment points, mirroring limits and unique artwork.

**Check** Compare checks at rest and in motion, seam color at two distances and pattern direction. Keep the source when only the target fails.

**If it fails** For a stretched outline inspect panels and skinning. For deformed checks inspect unwrap. For dark distant seams inspect margins and dilation.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="light"></a>

## Hand lighting issues to technical art

**Task** `model` **Stage** `P10`

**Procedure** Lock camera, exposure and pose. Compare flat base color, clay with original normals, clay with candidate normals and final materials. Isolate face, hair and fabric.

**Check** Sweep side light across eyelids and cheeks for fragmented shadows. Check outline and clipping independently on clay.

**If it fails** For clay errors return to modeling. For lighting-only faults retain geometry and give TA the original normals, bad angle and material slot.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P10-T-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-t-01)

<a id="joint"></a>

## Reproduce a bend from body to clothing

**Task** `model` **Stage** `P11`

**Procedure** On a copy track one main bone and its clothing with all dynamics active. Keep frames immediately around the first failure. Compare the pivot, moving points and inner and outer clothing in matched sections.

**Check** Check rest, midpoint, extreme and reset. Distinguish existing offset from folding caused by skinning.

**If it fails** If the body fails, inspect axis, weights and flow. If only the outer layer fails, confine repairs to it.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="expression"></a>

## Split and recombine expression keys

**Task** `model` `character-review` **Stage** `P12`

**Procedure** Save the neutral basis. Split bilateral displacement on identical topology with complementary masks, optionally halving the center. Use check_split.py to compare the weighted sum with the original. If a smile and open mouth fail only together, trial a product-driven corrective for the residual.

**Check** Test zero, half blink, extremes, each side, recombination, open jaw with lips closed and smiling while blinking. For flat shading test lid and brow cues for cheek raise or nose wrinkle. Verify actual target bindings by name even if counts agree.

**If it fails** For zero errors check basis and order. For a central bulge check double influence. Fix failing single keys first. Send export-only issues to reimport checks.

**Local files** [check_split.py](../scripts/check_split.py) · [建模执行规范.md](建模执行规范.md)

**Research records** [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P12-K-PRO-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-pro-01) · [P12-T-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-t-01) · [P12-D-GEN-02](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-d-gen-02) · [P12-D-PRO-02](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-d-pro-02) · [P12-D-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-d-gen-01)

<a id="dynamic"></a>

## Locate a motion fault by layer

**Task** `model` **Stage** `P13`

**Procedure** Warm up from the same pose and compare controls and solver outputs with every original dynamic chain running. Track the supporting foot, hair tips, hems and attachments at matched times.

**Check** Compare idle, walking, running, abrupt stop, landing and outfit changes. Mark first penetration and settling. Align different frame rates in seconds.

**If it fails** Locate the first deviation across body controls, binding, collisions, constraints and solve order. Keep every dynamic bone active and preserve the original configuration.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="roundtrip"></a>

## Find the first point of data loss

**Task** `model` **Stage** `P14`

**Procedure** Keep the source. Record units, axes, visible objects, hierarchy, key names and counts, slots and maps on the export copy. Reimport the same file into an empty project and compare with the target pose.

**Check** Compare height, bone direction, ground, full blink, normals and transparent garments. Cross-check with an independent reader if importer limitations are plausible.

**If it fails** Trace source omissions upstream. For a first reimport failure inspect selection and modifiers. For target-only issues inspect import switches and bindings. Change one variable at a time. Verify units before any scaling.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01) · [P14-D-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-pro-01)

<a id="release"></a>

## Retest affected dependencies after a local edit

**Task** `model` `character-review` **Stage** `P15`

**Procedure** List targets, protections and downstream work. For a hem change with stable order keep the facial order and key baseline. Trial local attribute correction and check UV drift. For new loops retain a mapping and weight comparison.

**Check** Revisit the reported pose, both sides, full body, affected actions and reimport. Check other parts and shared materials for unintended edits.

**If it fails** On any protected change return to a separate part repair. Leave untested engine, playback and appearance judgments pending.

**Local files** [character-review.md](character-review.md) · [check_targets.py](../scripts/check_targets.py)

**Research records** [P15-K-GEN-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P15-T-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-t-01)

<a id="mouth"></a>

## Fold in the eye rim and build the mouth cavity

**Task** `model` **Stage** `P03`

**Procedure** Trace a continuous eyelid or lip loop. Around solid eyes fold the socket rim inward to conceal the gap. Extrude inward around the mouth in rings with clearance for teeth and tongue. Keep poles away from the middle upper lid and mouth corners.

**Check** Check inside winding and corner gaps with single-sided display. Inspect half blinks, opening and closed lips from the side for protruding corneas or teeth.

**If it fails** Restore the outer boundary first, then adjust depth and local flow. Preserve flat overlay features unless openings are required.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P03-K-PRO-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-01) · [P03-D-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-d-gen-01) · [P03-D-GEN-03](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-d-gen-03) · [P03-T-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-t-01)

<a id="hinge"></a>

## Leave length outside a bend and room inside

**Task** `model` **Stage** `P04`

**Procedure** Mark the outer arc and inner hollow in the joint plane. Add bands to distribute arc length outside and taper them toward compression. Place redirects and poles in quiet areas. Treat a three-to-one layout as one experiment.

**Check** Test a local pivot for outer flattening, inner stacking and sudden midsection thinning. Check seams at rest.

**If it fails** Reduce crowded inner rings first. If the fold stays off the landmark, ask rigging to check the pivot.

**Local files** [muscle-flow.md](muscle-flow.md)

**Research records** [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P04-D-GEN-02](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-gen-02) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="grip"></a>

## Build palm arches, thumb web and instep

**Task** `model` **Stage** `P05`

**Procedure** Shape transverse and longitudinal palm arches. Bridge from the oblique thumb base and leave flexion space at finger roots. Define foot and upper sections along instep and forefoot support before tapering toward the opening.

**Check** Grip a real handle and inspect tips and webbing, then release. Inspect instep, upper and sole during ankle turns and toe rises.

**If it fails** Design a transition for different wrist counts. Preserve finger spacing, rigid heel shape and the original foot mesh when fitting shoes.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P05-D-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-d-gen-01) · [P05-D-GEN-02](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-d-gen-02) · [P05-T-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-t-01)

<a id="strand"></a>

## Move only the specified lock

**Task** `model` `hair-model` **Stage** `P06`

**Procedure** Mark the tragus and root. On a saved copy run strand_scope.py for shared data and guards. Isolate the connected strip. Extrude through root, middle and tip sections and rotate each plane. For curves adjust local radius and tilt. Use connected-only proportional editing.

**Check** Hide the overlay to spot scalp gaps. Restore neighbors and check occlusion from both profiles, rear oblique and below. Inspect cheek, behind the ear and every user of a shared profile.

**If it fails** Undo width changes that move neighbors. Separate curve data if needed or keep the shared profile fixed and change local radius. Use explicit selections on connected protected layers.

**Local files** [hair-modeling.md](hair-modeling.md) · [strand_scope.py](../scripts/strand_scope.py)

**Research records** [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P06-T-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-t-01)

<a id="cuff"></a>

## Build panels and attachment points from the pattern

**Task** `model` **Stage** `P07`

**Procedure** Follow shoulder seam, armhole, collar and folds with edge bands. Keep inner and outer boundaries separate. For cloth trials check paired seams and normals before solving sequentially from the start. Try a stable three-point or separate bone mount for hardware.

**Check** Raise the arm and bend. Check armpit clearance, lapel interior, rigid hardware and fused seams. Watch for mount flips as the three anchors approach a line.

**If it fails** For collar jitter check panel length, collision thickness and initial overlap. Give flattening hardware an independent transform. Preserve faces and patterns.

**Local files** [建模执行规范.md](建模执行规范.md)

**Research records** [P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P07-D-GEN-03](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-d-gen-03) · [P07-D-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-d-pro-01) · [P07-T-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-t-01)

<a id="study"></a>

## Distinguish hair base, main locks and shading layers

**Task** `hair-study` **Stage** `P06`

**Procedure** Record scalp coverage, main paths, wisps, occlusion and materials read-only. Test apparent connections against shared points, edges, islands and coincident positions. Measure at root, middle and tip.

**Check** Remove material highlights and confirm the separation still reads. Inspect curve guides and dependencies or the mesh’s real longitudinal edges.

**If it fails** Keep two hypotheses for unknown construction. Test an original lock and leave the reference mesh out of production.

**Local files** [hair.md](hair.md) · [hair_flow.py](../scripts/hair_flow.py)

**Research records** [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P06-D-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-d-gen-01) · [P06-D-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-d-pro-01)

<a id="strand-proof"></a>

## Check sharing and section twist

**Task** `hair-review` **Stage** `P06`

**Procedure** Use strand_scope.py for mesh connectivity and shared spline, bevel or taper objects. Fix endpoints and both longitudinal rails. Compare root, middle and tip width, thickness, section orientation and rail turns with hair_review.py and strand_profile.py.

**Check** For ownership only, stop after identifying data users and bevel or taper dependents. For twist compare both oblique views and a view close to perpendicular to each section. Check occlusion when projected width changes but thickness holds.

**If it fails** Resample if the path jumps, branches or changes order. For a real kink, smooth the main arc before adjusting twist and tip.

**Local files** [hair-review.md](hair-review.md) · [strand_scope.py](../scripts/strand_scope.py) · [hair_review.py](../scripts/hair_review.py) · [strand_profile.py](../scripts/strand_profile.py)

**Research records** [P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P06-T-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-t-01)
