# Review skin deformation by joint

[简体中文](joint-review.md) · **English** · [Methods](techniques.en.md#volume) · [Reference study and independent rebinding](rebind.en.md)

A reviewer may prefer the new hip transition and the original knee in the same pose. Attach each finding to a character, side, joint, pose, view and scope. Preserve the source and approved areas. When the request is for review, record differences and leave the assets intact.

## Decide what the comparison can establish

1. **Reproduction**　Use the author's saved setup and normal controls as the reference. In an independent exercise, save the first rig, joints and pose list before inspecting the original. Match character space, camera and starting pose. Record control input, evaluated bone response and surface motion. When vertex order differs, restrict comparisons to verified landmarks or sections.
2. **Shape**　Inspect the whole pose and neighboring regions first. Then compare local outlines, creases and original edge flow at the same scale. Preserve intentional contact and stylized planes. Contact counts, local volume and displacement differences cannot rank appearance.
3. **Coordination**　Use a single input to identify the area it affects. Keep the original control chain, constraints and all dynamic bones active. Use the normal controls for the full movement and observe when each neighboring joint joins in. Record what missing bones or views leave uncertain.

## Four joint reviews

The angles below are examples. Adapt them to the character's range. Inspect the start, middle, end and reset for each test.

| Region | Inputs and views | Watch for | First isolation test |
|---|---|---|---|
| Hip and upper thigh | Flex the hip, then hold thigh direction while bending the knee. Use front, side and rear three-quarter views | Where the groin crease begins, how the lower buttock meets the thigh and whether a sharp hollow or round bulge appears in profile. Preserve intentional contact | Check pelvic rotation, hip depth and inner versus outer thigh weights. Save approved transitions for later comparison |
| Knee | Hold the thigh steady through slight, roughly 60° and deep flexion. Repeat with the hip flexed. Inspect the side, front oblique and back | Follow the front of the knee into the shin, the onset of folding behind the knee, abrupt corners and flat spots | Compare pivot, bend plane and front and back weight bands in thigh space. Report whole-leg travel caused by the hip separately |
| Shoulder | Try upper arm alone, shrug alone and a natural overhead reach and return. Match upper arm direction relative to the torso where possible. Inspect front, side and back | Record neck slope, shoulder tip, deltoid and armpit shape separately from the timing of the clavicle, shoulder blade region, upper arm and chest | Read actual arm and girdle responses. An arm-only test establishes shape under that input. If no scapular bone exists, describe visible back motion and mark unobserved motion as unknown |
| Elbow | Start with a neutral forearm at about 60°, then a right angle and deep flexion. Add pronation or supination last. Inspect the outside and the inner crease | Track the elbow tip, the outer arc into the forearm and the onset of compression inside the elbow. Record any flat segment or kink at mid-flexion | Hold the upper arm and forearm twist steady. Check hinge axis and bend plane. Read weight contours on the outer and inner sides separately before checking twist and corrective drivers |

## Keep the parts that work

- **Report by region**　Identify what to retain from each version, what remains unresolved and the evidence. Record original, trial, mixed or insufficient evidence. One pose can have multiple rows. Shoulder shape and coordination may receive different findings.
- **Test changes only when authorized**　On a copy, vary one pivot, weight distribution, helper or corrective driver at a time. Repeat the isolated and combined poses, check approved neighbors and garment layers, then reset. Revert a change that harms a protected area. Test local topology separately if needed.
- **Measure differences**　Use the [paired samples and weight contours](rebind.en.md) to distinguish travel, paired differences and local shape. P95 summarizes a sample distribution. Subtracting two travel percentiles cannot recover the percentile of paired differences. Whole-limb travel includes parent motion.
- **Optional human reference**　Choose adult model sequences cleared for the intended use. Prefer synchronized views, stable framing and lighting, and both directions of motion. Note support, load, trunk direction and forearm rotation. Use visible contours and crease timing to guide the shape. Photos cannot uniquely determine pivots, weights or driver relationships. Test mechanisms against an authored rig and choose what suits the character style.

| Character / side / joint | Pose / view / load | Input and evaluated response | Visual decision / protected area | Unknowns and retest |
|---|---|---|---|---|
| One joint per row | Reuse a combined pose when needed | Record parent and target | Identify reviewer and scope | State missing views or actions |
