# Physics Tuning · 物理调试

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Tune dynamic bones, cloth and rigid accessories](#solve) · [Find hair crossing shoulders or kicks breaking through skirts](#swing) · [Compare trajectories layer by layer](#isolate)

<a id="solve"></a>

## Tune dynamic bones, cloth and rigid accessories

**Task** `physics` **Stage** `P13` `P06` `P07`

**Procedure** Keep the body animation unchanged. Pin hair roots and tune chain stiffness, damping and colliders. Pin the cloth attachment, then adjust bending and collision clearance. For a pendant use its pivot and a joint limit.

**Check** Use a fresh simulation from the same start after each change. Check anchor drift, peak swing, contact and time to settle. Compare the same input with physics off.

**If it fails** If the base pose fails, check the rig or garment fit first. If only simulation fails, restore the last settings and check scale, duplicate drivers and stale caches. Never animate mesh points or corrective shapes to imitate physics.

**Local files** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py)

**Research records** [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-D-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-gen-01) · [P13-D-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="swing"></a>

## Find hair crossing shoulders or kicks breaking through skirts

**Task** `physics-check` **Stage** `P06` `P07`

**Procedure** Locate the first segment crossing a surface. For missed contact near the shoulder, enlarge only the middle collider or replace scattered spheres with a continuous capsule. Check leg colliders before testing forward skirt response or inward limits.

**Check** Replay turns, stops, runs, jumps and leg lifts from the same start. Look for floating, snagging or reverse folds. Repeat after removing the outfit.

**If it fails** If clipping persists without physics, revisit hair shape, cloth panels or weights. For one failing layer, restore its settings and narrow the intervention.

**Local files** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py)

**Research records** [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="isolate"></a>

## Compare trajectories layer by layer

**Task** `physics-check` **Stage** `P13`

**Procedure** Keep identical body motion and warm-up. Record all off, each alone and all on. Mark roots, middle contact segments, tips and front skirt bones. Choose idle, sudden stop, landing, squat and outfit changes as needed.

**Check** At matched times measure peak offset, first penetration, contact duration and settling time. Compare the target sampling rate with another rate and check for jumps after re-enabling.

**If it fails** When individual layers pass but combinations fail, check duplicate collisions, solve order and caches. Settle at a pace that suits the action rather than a fixed frame count.

**Local files** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py)

**Research records** [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)
