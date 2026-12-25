# Base Mesh Fitting · 素体拟合

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

Select head or body before fitting. Until then only inspect and measure. Roll back failed edits. Keep neck assembly and welding separate.

[Verify compatibility before reuse](#register) · [Fit bone lengths separately from volume](#fit) · [Align the neck before choosing a weld](#neck) · [Test garment and shoe interfaces](#fit-wear) · [Compare identity fits from one head](#face) · [Remove footwear, ornament and pose bias](#stature) · [Find hidden dependency damage after reopening](#proof)

<a id="register"></a>

## Verify compatibility before reuse

**Task** `base-register` **Stage** `P04` `P02` `P00` `P03`

**Procedure** On read-only copies record units, axes, transforms, rest pose, vertex order, ordered faces, UVs, keys and weights. Choose oriented starting points for neck, wrists and ankles. Record ring lengths, direction and neighbors.

**Check** Compare coordinate frames, point correspondence, sockets and connectivity. Equal counts are only a preliminary check. Sample ears, eye corners and both sides of joints by meaning.

**If it fails** Disable indexed transfer until topology correspondence is proven. Keep missing tests open and build an anchor map and local sample.

**Local files** [plan.md](plan.md) · [fit_source.py](../scripts/fit_source.py)

**Research records** [P00-K-GEN-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P00-D-GEN-03](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-d-gen-03) · [P04-D-GEN-03](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-gen-03) · [P00-T-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-t-01)

<a id="fit"></a>

## Fit bone lengths separately from volume

**Task** `base-fit` **Stage** `P02` `P04`

**Procedure** For body only, lock the entire head, sole baseline and interfaces. Set segment lengths from scale landmarks. Sample comparable torso sections at rib cage, waist and pelvis, then adjust width, depth and volume. Keep clothing outlines separate.

**Check** Compare matched front, side, oblique and section views. Bend at waist or knee to inspect joint circumference and compression folds.

**If it fails** For excess width in clothing alone, check garment allowance. If axes or interfaces drift, restore the previous section and correct bone placement and volume separately.

**Local files** [plan.md](plan.md) · [fit_sections.py](../scripts/fit_sections.py)

**Research records** [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="neck"></a>

## Align the neck before choosing a weld

**Task** `base-fit` **Stage** `P03`

**Procedure** During fitting, only inspect the neckline. Mark front center, nape and both sides on a consistently directed ring. Compare gaps and tangents. Register, join or weld parts in a separate task on a new copy.

**Check** Turn both ways, nod and look up. Check gaps, normals, skin color, protected regions and expression reset.

**If it fails** Preserve the separate parts and stop on misalignment or broken order. Document socket differences. Review ring offsets and transition weights during assembly.

**Local files** [socket.md](socket.md) · [fit_socket.py](../scripts/fit_socket.py)

**Research records** [P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-D-GEN-03](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-gen-03) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="fit-wear"></a>

## Test garment and shoe interfaces

**Task** `base-fit` **Stage** `P05` `P07`

**Procedure** Record the uncovered base, then make a temporary fitting pose for the shoe last or garment. Test arch, forefoot and pelvic compensation for net heel rise. Start from underlying sections and weights for garments.

**Check** Compare sole contact, ankle and knee axes across footwear. Raise arms and squat in each layer. Remove clothing and check the base interfaces.

**If it fails** Try a reversible mask or separate wearable corrective. Undo permanent body distortion that persists after removal.

**Local files** [motion.md](motion.md) · [fit_contact.py](../scripts/fit_contact.py)

**Research records** [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P05-T-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-t-01) · [P07-T-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-t-01)

<a id="face"></a>

## Compare identity fits from one head

**Task** `base-identity` **Stage** `P03` `P01`

**Procedure** Fit the head only. Freeze the body, socket and shared rig. Set front, three-quarter and profile cameras on the original neutral head. Retain eye, lip, ear, neck and expression anchors. Compare cage, interpolation, local preservation and multi-view candidates. Separate eye spacing from local depth.

**Check** Hide occluding hair. Check front features, oblique eye opening and profile lips and chin. Restore hair and test smile, blink and nod with materials and protected regions.

**If it fails** Roll back displaced eyes or mouth, jaw breaks, protected changes and failed expression resets. For an isolated profile error, restore the source, lock the front projection and test local depth.

**Local files** [identity.md](identity.md) · [fit_identity_blender.py](../scripts/fit_identity_blender.py)

**Research records** [P01-K-PRO-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-pro-01) · [P03-K-PRO-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-01) · [P03-K-PRO-02](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-02) · [P03-T-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-t-01)

<a id="stature"></a>

## Remove footwear, ornament and pose bias

**Task** `base-stature` **Stage** `P04` `P01`

**Procedure** Fit the body only. Freeze the head and expressions. Match poses and use a flat-footed baseline. Project crown, soles, hips, knees and ankles at one scale. Keep ratios when real height is unknown. Adjust segment lengths before constraining cage width and profile depth.

**Check** Check floor contact, locked head, knee axes and wrist placement together. Inspect the largest section change and local elongation during bends.

**If it fails** If alignment requires altering the head or stretching feet, recheck perspective, sole height and pelvic tilt. Use the character’s own proportions.

**Local files** [stature.md](stature.md) · [fit_stature.py](../scripts/fit_stature.py) · [fit_stature_blender.py](../scripts/fit_stature_blender.py)

**Research records** [P01-K-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-gen-01) · [P01-D-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-01) · [P01-D-GEN-02](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-02) · [P01-D-GEN-03](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-03) · [P01-D-GEN-04](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-04) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="proof"></a>

## Find hidden dependency damage after reopening

**Task** `base-check` **Stage** `P04` `P03` `P05` `P08`

**Procedure** Open source and candidate read-only. Compare object identity, order, interfaces, UVs, keys, axes and constraints. Record neutral before matching samples of neck, elbow, knee and shoe changes.

**Check** Compare surface error, joint sections, local stretch and texture drift together. Test individual keys, combinations and reset.

**If it fails** Find the first bad state. Return unknown mapping to registration, loading errors to rigging and export-only lost keys to reimport checks. List untested poses.

**Local files** [review.md](review.md) · [fit_verify.py](../scripts/fit_verify.py)

**Research records** [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)
