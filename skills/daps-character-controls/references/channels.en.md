# Same-frame channel probes

[简体中文](channels.md) · [Controls](../SKILL.en.md) · [probe_channels.py](../scripts/probe_channels.py)

Run from the skill root. Use the [inventory](workflow.en.md) to obtain exact names. Place inputs and fresh outputs in the isolated test directory. Substitute actual names and limits. Pass plain data only. Keep embedded source scripts disabled.

~~~sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 source.blend --python scripts/probe_channels.py -- --spec input.json --out response.json
~~~

~~~json
{
  "rig": "Controls",
  "watch": [
    {"id":"left", "object":"Deform", "bone":"Forearm.L"},
    {"id":"right", "object":"Deform", "bone":"Forearm.R"},
    {"id":"blink", "object":"Face", "key":"Blink.L"},
    {"id":"grip", "object":"Prop"}
  ],
  "trials": [
    {"name":"roll", "setup":[{"owner":"Arm.L", "key":"IK_FK", "value":0}],
     "move":[{"bone":"Wrist.L", "channel":"rotation_deg", "axis":"Y", "value":15}]},
    {"name":"blink", "move":[{"bone":"Lid.L", "channel":"location_add", "axis":"Z", "value":-0.002}]},
    {"name":"curl", "move":[{"bone":"Finger.L", "channel":"scale_set", "axis":"Y", "value":0.95}]},
    {"name":"mix", "move":[{"owner":"@object", "key":"Blink", "value":0.5},
                          {"bone":"Lid.L", "channel":"location_add", "axis":"Z", "value":-0.001}]}
  ]
}
~~~

## Configure the inputs

- Remove unsupported trials and watches. Use exact names from the current view layer. Give each watch a unique ID. An omitted object means the input rig. Supply a bone, a shape key on a named object or neither for an object transform. Name the output armature for a cross-rig test. Include a guard such as the opposite side or foot.
- Each trial starts at the current frame's original values. Optional `setup` sets existing numeric properties and establishes a fresh evaluated baseline. Use absolute values. Valid owners are a bone name, `@object` and non-shared `@data`. Respect the original type and declared hard range. Flag missing driver dependencies.
- In `move`, isolate each input before combining them. Location adds local channel units. Euler rotation adds degrees to that channel. Quaternion rotation post-multiplies a local turn. Scale sets the requested value. The tool refuses translation on connected bones, locked components, axis-angle rotation, ambiguous quaternion locks and nonpositive scale.
- By default the input must be selectable in the current context. Use `--include-hidden` only for explicit diagnosis. Axis locks still apply. A panel can expose a hidden property owner. Verify actual interaction separately. Other armatures are observation targets only. Shared armature data cannot be a property input. Changes stay in the temporary process without keys or saves.

## Interpret results

1. Compare requested and evaluated settings. `setup_change` shows changes from the mode alone. `response` compares against that mode's baseline. Each update uses three passes and an additional round checks stability. `@input/` records actual handles and `inputs.exposed` reports selection rules only.
2. `mm` measures the world distance of an object origin or bone head, `delta_mm` gives the signed vector and `degrees` gives the shortest orientation change. Check `tail_mm`, `length_delta_mm` and B-Bone interiors via `inner_mm` and `inner_deg`. Keys report start, end and delta. Verify unitless scale and possible nonuniform scale effects.
3. `repeated` and `restored` summarize watched outputs and transform inputs only. If a residual appears, save the report and reopen separately to check switches, animation, driver overrides and evaluation latency. For limb reach, poles and world vectors use [probe_limb.py](../scripts/probe_limb.py). It evaluates hidden channels and reports mode-specific `exposed` separately.
4. Inspect the actual surface after measuring keys or matrices. Distinguish evaluated instances, outfit variants and hidden proxies. Compare the same mesh with verified vertex correspondence or ordered topology. Avoid subtracting indices across unrelated meshes.
Each trial reports `readback` with the requested local value, the stored value after update and the evaluated value. Translation and scale report all local components. Euler angles use radians, quaternions use WXYZ. Multiple axes use the last group value in that stage. Check `reset_channels` before and after restoration. On a synthetic rig a driver replaced both requested 0.63 inputs with 0.27. Check overrides before diagnosing the output.
