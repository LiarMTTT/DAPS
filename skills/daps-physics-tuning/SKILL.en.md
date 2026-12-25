---
name: daps-physics-tuning
description: Tune dynamic bones, cloth, rigid joints and collisions for hair, clothing and accessories. Investigate damping, clipping and caches independently of body animation.
metadata:
  version: "0.2.0"
  parent: daps
---

# Physics Tuning · 物理调试

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Build physics assets with documented DAPS capabilities, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to build meshes or fit shapes through bulk vertex edits in place of live art work. Read-only checks and documented DAPS tools retain their stated uses. Inspect playback, collision and settling; counts and tool success do not approve the result.

Tune the physical simulation for hair, garments and moving accessories. Keep the [body action](../daps-animation/SKILL.en.md) independent. Never write per-frame vertex positions, shape keys or extra action curves to imitate motion. Skinning and solver output remain live.

[Dynamic bones and cloth](references/techniques.en.md#solve) · [Collisions](references/techniques.en.md#swing) · [Isolated replay](references/techniques.en.md#isolate)

1. Identify the target solver, unit scale, gravity, frame rate, attachment and collision groups. Preserve the source scene and caches. Replay with physics disabled. If the defect remains, inspect binding, starting pose, geometry or the garment fit first.
2. **Hair** uses a chain rooted to the head. Check parent space, stiffness, damping, angle limits and capsule coverage from root to tip. Use the target application’s spring bones or a real physics proxy that drives the chain.
3. **Cloth** uses simulated fabric with pinned attachment regions or dynamic bone chains. Check bend resistance, air damping, collision distance and self-collision. Keep the same anchors when comparing.
4. **Accessories** that hang freely need a pivot or dynamic chain. Test gravity, mass, angular limits and collision layers. Leave fixed hardware attached to its parent.
5. Change one setting at a time on a copy. Recalculate from the same warm-up, compare isolated and combined runs, then replay on the target. Avoid double solving. Report first contact, maximum swing, return time and remaining problems.

Use [the Blender tuning helper](scripts/physics_tune.py) for supported native setups. See [scope and replay](references/verification.md). From DAPS run `python -I -B -X utf8 scripts/bus.py kb --task physics-check --lang en`.
