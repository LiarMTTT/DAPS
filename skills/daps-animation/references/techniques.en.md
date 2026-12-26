# 3D Animation · 三维动作

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

**Project entry.** Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

Never propose or make vertex animation unless the user explicitly authorizes it. This includes mesh-point writes, shape-key sequences, VAT and mesh caches. Animate primary controls only. Keep all live dynamics running under natural gravity during holds.

[Time poses around contacts](#curve) · [Retarget across body proportions](#reach) · [Review motion with every chain active](#play) · [Verify timing and contact after export](#playback)

<a id="curve"></a>

## Time poses around contacts

**Task** `animate` **Stage** `P13` `P12`

**Procedure** Mark support intervals separately for each foot, then place weight shifts and braking. Anchor the contact region during stance and release it for swing. For waves, separate forearm roll, wrist reversal, thumb opposition and finger spread on editable control curves.

**Check** Inspect balance, contact, shoulder, elbow, wrist, fingertips and release at full speed. Check weighted finger rotation relative to palm or preceding phalanx to exclude inherited motion.

**If it fails** Change only nearby keys and tangents. If balance is wrong, revise the poses before adding detail.

**Local files** [verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py) · [motion_windows.py](../scripts/motion_windows.py)

**Research records** [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="reach"></a>

## Retarget across body proportions

**Task** `retarget` **Stage** `P13` `P11` `P05`

**Procedure** Match units, facing and rest pose. Transfer rotations, root travel and limb targets separately. Scale local shoulder or hip offsets by effective chain length, then constrain contacts to the floor or prop.

**Check** Lock contact anchors through each plant. Check shoe clearance at different heel heights. Compare bend projections independently of end accuracy and inspect palm orientation and grip.

**If it fails** Adjust the root, shoulder, hip or contact timing before considering a documented bone-length change. Recheck rest axes for direction errors.

**Local files** [verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py) · [motion_windows.py](../scripts/motion_windows.py)

**Research records** [P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="play"></a>

## Review motion with every chain active

**Task** `motion-check` **Stage** `P05` `P11` `P12` `P13`

**Procedure** Reopen a working copy with every original dynamic chain active. At matching times inspect controls, deform bones and solver outputs for feet, hands, eyes, mouth and root. Include support, turns and interpolation midpoints.

**Check** Reset the reference at each plant. Separate horizontal drift, sinking and gaps. Check relative finger angles and poses. Keep every chain active and distinguish travel from a required reset.

**If it fails** Identify the first deviation in the controls, rig or simulated response. Report the part and frame range. If the full original configuration cannot run, report the blocker and preserve it.

**Local files** [verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py) · [motion_windows.py](../scripts/motion_windows.py)

**Research records** [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="playback"></a>

## Verify timing and contact after export

**Task** `motion-check` **Stage** `P14` `P15`

**Procedure** Record clip range, frame rate, root policy and footsteps. Reimport into an empty project. Match contacts in seconds and check importer resampling, hierarchy and baked constraints.

**Check** Compare duration, ground and hand contacts, expressions and loop end. Check resting height and root travel for scale errors. Benchmark the same view on the same machine. Separate sampling rate from playback speed.

**If it fails** If the source passes, export only the failing clip again and keep the original curves. Flag untested target playback.

**Local files** [verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py)

**Research records** [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P15-K-GEN-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-gen-01) · [P15-T-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-t-01) · [P12-D-PRO-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-d-pro-01)
