# Physics Tuning · 物理调试

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

**Project entry.** Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

Never propose or make vertex animation unless the user explicitly authorizes it. This includes mesh-point writes, shape-key sequences, VAT and mesh caches. Verify skin weights and actual bone feedback. Use the sole [natural gravity](natural-gravity.json) reference and observe inertia produced by the primary action. Label inherited motion and cache playback separately.

[Tune dynamic bones, cloth and rigid accessories](#solve) · [Find hair crossing shoulders or kicks breaking through skirts](#swing) · [Compare trajectories with every chain active](#isolate)

<a id="solve"></a>

## Tune dynamic bones, cloth and rigid accessories

**Task** `physics` **Stage** `P13` `P06` `P07`

**Procedure** Keep all original dynamics running. Match anchors, joints, limits, collision groups, participation, evaluated feedback and visible weights. Preserve existing settings. Resolve constant natural gravity in world coordinates and solver units.

**Check** With identical warm-up, observe relative angles, anchor drift, collisions and settling during turns, stops and holds. Keep original dynamic bones without visible influences active.

**If it fails** If bodies move without bone feedback, check muted constraints, plugins, output links and competing drivers. Fill confirmed missing settings on a copy only with explicit authorization.

**Local files** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py) · [natural_gravity.py](../scripts/natural_gravity.py) · [natural-gravity.json](natural-gravity.json)

**Research records** [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-D-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-gen-01) · [P13-D-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="swing"></a>

## Find hair crossing shoulders or kicks breaking through skirts

**Task** `physics-check` **Stage** `P06` `P07`

**Procedure** With all chains active, locate the first surface crossing. Inspect hair collision radius, neck and shoulder coverage, leg groups, forward kicks and inward limits. Preserve existing colliders and constraints.

**Check** Replay the affected passage. Separate existing intersections, gaps in collision coverage and visible clipping. Inspect wrist and finger clearance at cuffs.

**If it fails** Compare rig poses, original shapes, weights and simulated trajectories. Report the first failing frame. Change only explicitly authorized settings and retest with every chain active.

**Local files** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py) · [natural_gravity.py](../scripts/natural_gravity.py) · [natural-gravity.json](natural-gravity.json)

**Research records** [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="isolate"></a>

## Compare trajectories with every chain active

**Task** `physics-check` **Stage** `P13`

**Procedure** Keep every chain active with the same action and warm-up. Match source IDs, solver participation and evaluated bone feedback. Record natural gravity, step rate and anchors. Continue solving through the hold.

**Check** Identify the first discrepancy and worst error. Check each ID for omissions, duplicates, overrides and settling. Preserve accepted results and recheck affected passages only.

**If it fails** Inspect duplicate collisions, solve order and caches. Judge recovery against motion timing. Report missing chains without substituting new ones.

**Local files** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py) · [natural_gravity.py](../scripts/natural_gravity.py) · [natural-gravity.json](natural-gravity.json)

**Research records** [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)
