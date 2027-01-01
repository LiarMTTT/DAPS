---
name: daps-physics-tuning
description: Check complete live bone feedback, natural gravity, contacts and settling for hair, clothing and accessories. Investigate disconnected rigid bodies, conflicting drivers, clipping, caches and existing cloth parameters.
metadata:
  version: "0.4.0"
  parent: daps
---

# Physics Tuning · 物理调试

**PCME 1.6.1**　Use the [native bus](../daps/references/pcme.md#english-quick-reference), `pcme workflows --skill daps-physics-tuning`, `plan physics --stage P13` or `plan physics-check --stage P13`. Read cumulative all-chain solves, collision tests and contacts with `pcme physics --revision R --clip N --frame F`. Paging only limits returned rows. Distinguish undeclared, blocked and untested cases. Check live feedback and settling in the original host with every chain active. Leave approval to the artist.

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Build physics assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to build meshes or fit shapes through bulk vertex edits in place of live art work. Read-only checks and documented DAPS tools retain their stated uses. Inspect playback, collision and settling; counts and tool success do not approve the result.

**Project entry.** Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

**Hard rule.** Unless the user explicitly authorizes vertex animation for the current task, never propose, prototype, create, bake or deliver it. Do not drive motion with per-frame vertex writes, shape-key sequences, vertex animation textures (VAT), mesh sequences or point-cache playback. Scripts, nodes and shaders must not bypass the rule. Requesting video, clipping fixes or live demos gives no such permission. Record and respect the authorized parts and purpose. Preserve existing assets. Read-only measurements, static weights and ordinary skeletal skinning are allowed.

**Real-time bones.** Keep the [body action](../daps-animation/SKILL.en.md) independent. Verify the weighted bones, anchors, solver, gravity and collision layers for each requested part. Drive bones with a live solver on the target. Leg-follow constraints, preset swing curves, sampled bone poses, cloth mesh deformation and video cannot substitute for required dynamic bones. A solver on another part proves nothing about this one. Label real-time operation, offline re-simulation, cached playback and preview movies separately.

**Natural gravity.** The sole [reference](references/natural-gravity.json) is a constant world acceleration of 9.81 m/s² downward. Convert to the solver’s units and up axis. Preserve a complete existing setup. Distinguish an unloaded dependency from an absent solver. Only with explicit authorization, fill the missing configuration on a copy for all confirmed dynamic bones. Keep the original hierarchy, weights and settings. See [runtime checks](references/verification.md#runtime-en).

**Evidence.** Use a continuous turn, landing or stop to observe inertia relative to moving anchors. Keep simulation running after the primary pose stops. Record solver steps, evaluated bone feedback and the affected skin. Report simulation rate, display rate, collision evidence and untested targets separately. A paused viewport cannot demonstrate settling.

[Dynamic bones and cloth](references/techniques.en.md#solve) · [Collisions](references/techniques.en.md#swing) · [Full dynamics replay](references/techniques.en.md#isolate)

1. Inventory original chains, joints, colliders, groups, constraints and parameters from the native solver. Reopen a copy and check membership and execution. Names, collections and weights alone cannot define coverage. Preserve the source and caches.
2. **Hair** needs root-to-tip inspection of stiffness, damping, angle limits, collider coverage and competing drivers in the original setup.
3. **Clothing** retains its original solver. Verify anchors, clearance and self-collision at the cuffs, hem and legs.
4. **Accessories** retain their original attachments. Inspect pivots, mass, center of gravity, limits and collision groups. Leave fixed pieces unchanged.
5. Repeat the affected passage with identical warm-up after an explicitly authorized adjustment. Record first contact, swing, settling and remaining issues. Preserve the accepted version when the user is satisfied. Avoid unsolicited experiments.

Use [the read-only gravity and feedback helper](scripts/natural_gravity.py) to resolve units or compare runtime observations. Use [the Blender tuning helper](scripts/physics_tune.py) for supported native setups. See [scope and replay](references/verification.md). From DAPS run `python -I -B -X utf8 scripts/bus.py kb --task physics-check --lang en`.
