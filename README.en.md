# DAPS

[![简体中文](https://img.shields.io/badge/简体中文-57606A?style=flat-square)](README.md) ![English](https://img.shields.io/badge/English-0969DA?style=flat-square) · [Character Lab](https://liarmttt.github.io/DAPS/)

[Native PCME integration](#native-pcme-integration) · [Install](#installation) · [Blender tools](#blender-tools) · [Get started](#get-started) · [Workflows](#workflows) · [Choose a Skill](#choose-a-skill) · [Examples](#examples) · [Library](#library-and-project-board) · [Changelog](CHANGELOG.en.md)

**Digital Art Production Pipelines** brings together 15 Skills for character production. Start from an illustration, prepare reference sheets and fit a base mesh or model from scratch. You can also pick up an existing project for texturing, rigging, animation or rendering.

**[DAPS v1.4.0](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0) · 2027-01-01** pairs with PCME 1.6.1. Open the workbench with `pcme launch` and orbit the model to inspect project lighting and real-time shadows. Reference alignment and full-chain collision checks are read-only. Trials, commits and handbacks retain the editing stage. [Changelog](CHANGELOG.en.md#daps-v140)

**3D is the main focus of development. Live2D is a separate branch, and its results are currently below expectations.**

**Free for individuals, including commercial use.** [Licensing](#licensing) · [WeChat / Alipay](#support) · [Afdian](https://ifdian.net/a/MTTTsir)

**[NO CLAUDE TRAINING](LICENSE.md#no-claude-training)**　Do not use DAPS to train or improve Claude. You may still use Claude Code for your own projects.

## Native PCME integration

**PCME is a 3D editing engine built for agents.** DAPS breaks a request into production tasks. The agent can query project data, use native tools and return the result to DAPS for review. You can inspect the same selection in the desktop workbench and take control at any time.

Try asking the agent to place a cup on a table without moving anything else. It can find the cup by name, identify the supporting face, snap the base to it and check which vertices moved. **In a local café scene, the SDK and the workbench picked the same original face. The two snap points differed by less than 0.001 mm. No vertices outside the selection moved.**

| What the agent needs | How PCME helps |
| --- | --- |
| Identify the right surface | Read geometry IDs, occlusion, selection and locks. Request only the local geometry, UVs or weights needed for the decision to keep large arrays out of the conversation. |
| Choose a valid operation | The SDK lists available tools, parameters and constraints for the current state. DAPS checks the task and stage. For example, `paint` is diagnostic at P09 and permits a painting trial at P10. |
| Keep edits on the right revision | Preview a change on a copy, check its scope and commit a passing candidate. Writes stop on human takeover or a stale revision. An identical retry with the same request ID commits only once. |
| Hand off a reviewable result | Keep the source, candidate, history and receipt together. DAPS can replay the operation and check geometry and protected areas. The artist judges the shape, motion and render. |

**Native coverage.** The main Skill and 13 specialists use PCME for 33 of 53 tasks. Of those 33, 21 are always read-only, one changes only the selection and 11 allow trial edits at specific stages. Keep full simulation and target verification in their original hosts. Live2D stays independent. [Startup and tools](skills/daps/references/pcme.md#english-quick-reference)

**Real-time lighting and shadows.** Material and solid views use up to 16 project lights. Press `Ctrl+Q` for four views and inspect shadows as you orbit, pan or zoom. The Windows x64 workbench supports AMD and NVIDIA through Direct3D 11. Testing covered an AMD Radeon RX 7900 XTX. NVIDIA hardware testing is still pending. The status bar shows the active GPU or CPU fallback. Use `F9` to verify full materials and reflections.

**[Download PCME 1.6.1 for Windows x64](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/PCME-1.6.1-Windows-x64.zip)** · [Release files and checksums](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0)

1. Extract the complete archive to a writable folder. Open `交付/PCME.exe` for the workbench and spatial sandbox. Press F3 to find tools. Keep `engine` and `扫描方案` next to the executable.
2. To connect an agent, [configure the included Python SDK](skills/daps/references/pcme.md#english-quick-reference). Set `DAPS_PCME_ROOT` to the absolute path of the `PCME` directory containing `pcme_sdk.py`. The SDK also supports a headless sandbox.
3. The [DAPS 1.4.0 Skill archive](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/DAPS-1.4.0.zip) contains the adapter. Existing Blender workflows can run independently. The character generation parameter library is excluded from this release.

**DeepSeek Harness (DSH)** users should run `python -I -B -X utf8 scripts/bus.py pcme --actor dsh status` from the main DAPS Skill folder. Pass `--actor dsh` on every PCME call. Omitting it selects `codex`. Use the same client identifier for preview and commit.

Run these two offline queries from the source root. For the Skill ZIP, drop the initial `skills/` from the path.

```sh
python -I -B -X utf8 skills/daps/scripts/bus.py pcme workflows --skill character-modeling
python -I -B -X utf8 skills/daps/scripts/bus.py plan model --stage P14 --available pcme
```

## Installation

Installation adds a removable, plain-text [DAPS art rule](skills/daps/scripts/art_rules.py) to the selected client's user-level instructions. **Never skip reference comparisons or script mesh construction. Use only DAPS or reliable Skills, plugins and extensions already installed and verified for the user.** Read-only measurement scripts are allowed. Fit the head or body in a single pass, protect the other part and roll back failed candidates.

Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

Use Python 3.11+ and the relevant client CLI. Clone the source or extract the [source ZIP](https://github.com/LiarMTTT/DAPS/archive/refs/heads/main.zip) and enter the folder containing `scripts/` and `skills/`. On Windows, `py -3` can replace `python`.

```bash
git clone https://github.com/LiarMTTT/DAPS.git DAPS
cd DAPS
```

**Run one command for your client.** The first three use the native plugin CLI. Append `--dry-run` to preview commands and the rule path. Keep the source directory when using it as a local marketplace.

| Client | Install command | Default global instructions |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md) | `python -I -B scripts/install.py codex` | `~/.codex/AGENTS.md`, or the existing nonempty `AGENTS.override.md` |
| [Claude Code](https://code.claude.com/docs/en/memory) | `python -I -B scripts/install.py claude` | `~/.claude/CLAUDE.md` |
| [Google Antigravity (AGY)](https://antigravity.google/docs/rules/) | `python -I -B scripts/install.py agy` | `~/.gemini/AGENTS.md` |
| [DeepSeek Harness (DSH)](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/context/agent-instructions/README.md) | `python -I -B scripts/install-dsh.py "<project root>"` | `~/.dsh/AGENTS.md` |

Before using Claude Code, check its [data usage policy](https://code.claude.com/docs/en/data-usage). On a personal account, turn off data sharing for model improvement in [privacy settings](https://claude.ai/settings/data-privacy-controls). On a managed account, check that your organization has not opted to share DAPS material for training. The installer leaves these settings unchanged.

DSH places all Skills from the selected version in the project's `.dsh/skills/` and stops on existing copies. Other clients use plugins. Start a new session to check the loaded version and rules. The installer manages one marked block, updates it in place and refuses damaged markers. A file check cannot establish whether a host loaded the rules or a model followed them.

**Existing plugin, manual installation or rules update.** Native marketplace buttons and file copies skip the DAPS installer. From this source revision run the following commands with `codex`, `claude`, `agy` or `dsh`. The rule manager also supports `gemini` for [Gemini CLI](https://geminicli.com/docs/reference/configuration/). These commands affect only the rules.

```bash
python -I -B skills/daps/scripts/art_rules.py install --client agy
python -I -B skills/daps/scripts/art_rules.py check --client agy
```

To remove the rule block, replace `install` with `remove`. Keep backups outside Skill discovery directories to avoid duplicates.

<details>
<summary>Manual installation · Release or source ZIP</summary>

- [Published releases](https://github.com/LiarMTTT/DAPS/releases) list available versions and checksums. The Skill ZIP has the Skill folders at its root. Omit `skills/` in the rule commands when running from that directory. The separate Blender add-on contains no Skills.
- [Rolling main source ZIP](https://github.com/LiarMTTT/DAPS/archive/refs/heads/main.zip): The folders are under `skills/` in the extracted repository. This download includes the new client integration files.

Copy all complete folders from the same version side by side into the client's Skills directory, not just their `SKILL.md` files. DSH uses `.dsh/skills/` for a project install. For a non-plugin AGY install, use `.agents/skills/` as documented in [Antigravity Skills](https://antigravity.google/docs/skills/). Use either a plugin or a manual install to avoid duplicates. Chinese `SKILL.md` and English `SKILL.en.md` share the same scripts.

</details>

The AGY plugin also includes an [always-on rule](rules/daps-art.md). Removing the user-level block leaves the rule supplied by an enabled plugin in place. See [AGY plugin rules](https://antigravity.google/docs/build-plugins/).

### Blender tools

All four projects are optional and distributed separately. **We recommend installing the tools that fit your Blender workflow.**

| Project | When to use it |
| --- | --- |
| [BlendRelay MCP](https://github.com/shefq/blendrelay-mcp) | Share the Blender viewport, current selection and hand-drawn annotations with your AI assistant. |
| [Blender Research MCP](https://github.com/Haiyang-Bian/blender-research-mcp) | Check selections and occlusion, preview UV unwraps and roll back edits. |
| [Mesh Workbench](https://github.com/shakystar/mesh-workbench) | Inspect depth, normals and cross sections, then try local edits on a copy of the mesh. |
| [OmniFaceRig](https://github.com/facebookresearch/omnifacerig) | Study facial structure, mouth interiors and expression shapes. The [research materials](https://omnifacerig.github.io/) are for noncommercial research only. |

[How DAPS uses these projects](skills/daps/references/blender.md)

## Get started

Describe what you want to make. Attach artwork if you have it, or work on a copy of your project. In Codex, start with `$daps`. In Claude Code, use `/daps:daps`; in AGY, use `/daps`. In DSH, ask to use the `daps` Skill. Then add a request from the table.

| What you have | What to ask |
| --- | --- |
| Just an idea | I’ve never modeled before. Help me design a bust. Let’s settle the face and hair first. What references do we need? |
| One front view | I want to make this character in 3D. Mark the proportions, eye line and hairline. Give me two options for the parts of the profile we can’t see. |
| A rigged character | Match these new proportions. Keep the face, expressions and rig. Show me the front and side views before and after. |
| Existing controls | My wrist jumps when I switch between IK and FK. Inspect the wrist and elbow poses without saving changes and find the cause. |
| A PCME project | Check the gap between this strand and the eye. Show me the selected faces first and leave the geometry unchanged. |

Bring your own image tool for illustration. Use PCME or Blender for supported 3D tasks. Keep the original host for rig, solver or runtime dependencies. You only need a browser to read the [offline library](#library-and-project-board). The example characters, base meshes and project files are separate from DAPS.

## Sapphy in NPR + PBR

The first panel shows Sapphy under default soft lighting in Blender. The other three show the same model after the [Technical Art (TA) Skill](skills/daps-technical-art/SKILL.en.md) converted it to **NPR + PBR**.

<a href="assets/showcase/shading-en.jpg"><picture>
  <source media="(max-width: 560px)" srcset="assets/showcase/shading-mobile-en.jpg">
  <img src="assets/showcase/shading-en.jpg" alt="Sapphy, from the original soft-light render to TA02 light, TA03 standard and TA04 custom NPR + PBR">
</picture></a>

Non-photorealistic rendering (NPR) keeps the graphic shadows on the face and hair. Physically based rendering (PBR) gives cloth and metal distinct reflections. [Compare the close-ups](#technical-art)

## Workflows

[![Character reference sheet workflow](assets/showcase/MTTT.sir-角色设定集生产流程图-2026-12-18.png)](assets/showcase/MTTT.sir-角色设定集生产流程图-2026-12-18.png)

[![3D character production roadmap](assets/showcase/MTTT.sir-3D角色制作路线图-2026-12-20.png)](assets/showcase/MTTT.sir-3D角色制作路线图-2026-12-20.png)

## Choose a Skill

Call [DAPS · 数字艺术生产管线](skills/daps/SKILL.en.md) with either name, for example `$daps Character Modeling` or `$daps 角色建模`.

### 3D

#### Design and modeling

[Compare the hair from the front and back](#character-modeling) · [See the head turnaround and face fit](#from-illustration-to-3d-head)

- **[Character Reference Sheets · 角色设定集](skills/character-reference/SKILL.en.md)** Generate [a full set of character sheets](skills/character-reference/references/techniques.en.md#register) from one illustration. If you have a complete set, organize it and use it directly.
- **[Character Modeling · 角色建模](skills/character-modeling/SKILL.en.md)** Model a character by hand, including the face, body, hands, feet, [hair](skills/character-modeling/references/techniques.en.md#strand), clothing and accessories.
- **[Mesh Assessment · 网格体评估](skills/daps-mesh-assessment/SKILL.en.md)** Inspect structure, face counts, flow and [deformation](skills/daps-mesh-assessment/references/techniques.en.md#salvage) in read-only mode. [Compare matched regions](skills/daps-mesh-assessment/references/review.en.md) before and after retopology, including adjacent strips, interfaces and joints.
- **[Base Mesh Fitting · 素体拟合](skills/daps-base-mesh-fitting/SKILL.en.md)** [Fit one part per pass](skills/daps-base-mesh-fitting/SKILL.en.md#fit-one-part-per-pass). Protect the other part and verify the neck and expressions. [Compare fits from the same starting head](skills/daps-base-mesh-fitting/references/techniques.en.md#face)
- **[General Modeling · 通用建模](skills/daps-general-modeling/SKILL.en.md)** Model any object [by hand](skills/daps-general-modeling/references/techniques.en.md#block). Use it on its own, alongside other Skills or when no specialist covers the task.

#### Meshes, textures and rendering

[Mesh inspection](#inspecting-generated-models) · [Lighting tests](#technical-art)

- **[Retopology · 拓扑优化](skills/daps-topology-optimization/SKILL.en.md)** [Rebuild the full-body cage on the high-resolution surface](skills/daps-topology-optimization/references/rebuild.en.md) while reducing faces and preserving detail. Review [edge flow](skills/daps-topology-optimization/references/techniques.en.md#flow), subdivision and trial bends before restoring shape keys. Local repairs can be scoped separately.
- **[Mesh Repair · 网格纠错](skills/daps-mesh-repair/SKILL.en.md)** Highlight bad faces, intersections and broken edges, then test a local repair on a copy. [Tell an opening from a hole](skills/daps-mesh-repair/references/techniques.en.md#scan)
- **[UV & Textures · UV 与纹理](skills/daps-uv-texture/SKILL.en.md)** Unwrap meshes, paint missing texture regions and track moving seams. [Separate mesh stretch from texture drift](skills/daps-uv-texture/references/techniques.en.md#strain)
- **[Technical Art · 技术美术](skills/daps-technical-art/SKILL.en.md)** Test lighting, bake materials and adjust the response of skin, eyes, hair, cloth and accessories. [Change one variable at a time](skills/daps-technical-art/references/techniques.en.md#same)

#### Rigging, animation and physics

- **[Rigging & Skinning · 骨骼与蒙皮](skills/daps-rigging/SKILL.en.md)** Set joints, axes, IK and weights. [Review deformation by joint](skills/daps-rigging/references/joint-review.en.md) · [Check weights across layers](skills/daps-rigging/references/techniques.en.md#layer)
- **[Character Controls · 角色控件](skills/daps-character-controls/SKILL.en.md)** Use the [interactive guide](skills/daps-character-controls/references/routes.html) to select controls by project, build handles and test limbs, props, faces, flexible chains and resets. [Test the controls](skills/daps-character-controls/references/techniques.en.md#response)
- **[3D Animation · 三维动作](skills/daps-animation/SKILL.en.md)** Author steps, turns and gestures. Check [foot plants and relative finger rotations](skills/daps-animation/references/verification.md#travel-en). [Adapt a wrist target to a new arm length](skills/daps-animation/references/techniques.en.md#reach)
- **[Physics Tuning · 物理调试](skills/daps-physics-tuning/SKILL.en.md)** Keep all dynamic bones active and verify [live feedback, contacts and settling](skills/daps-physics-tuning/references/verification.md#runtime-en). Use the [natural gravity reference](skills/daps-physics-tuning/references/natural-gravity.json) in the host’s axes and units. Preserve existing settings.

### Live2D

[Live2D expressions](#live2d-expressions)

- **[Live2D · 二维角色制作](skills/daps-live2d/SKILL.en.md)** Handle 2D layers, masks, mesh keyforms, parameter combinations and runtime playback. [Inspect a blink halfway through](skills/daps-live2d/references/techniques.en.md#rig)

## Examples

### Technical art

The standard conversion brought out the weave in Sapphy’s tie but made her look like she was wearing lipstick. The second pass kept the clothing and hardware intact while softening the redness around the mouth and the texture of the skin. The lighting is identical in both shots.

![Sapphy in close-up before and after the lip and skin correction](assets/showcase/skin-en.jpg)

With the correction in place, the front, side and back lights show how well the eyes read in shadow and how the hair catches light against the headset.

![Same front view under three lighting setups](assets/showcase/lighting-en.jpg)

The [TA Skill](skills/daps-technical-art/SKILL.en.md) uses **TA01** to check lighting, missing textures, color and transparency. **TA02** makes a light adjustment, **TA03** adds close-up material detail and **TA04** gives separate control over skin, eyes and lighting. These are Blender stills.

### Character Modeling

The [Character Modeling Skill](skills/character-modeling/SKILL.en.md) built Sunako Kirishiki’s hair **entirely from scratch in Blender by following the steps of hand modeling**. The front and back views show the original design on the left and the Blender test on the right.

[![Front view of Sunako’s hair, with the original design on the left and the hair model shown on its own in Blender on the right](assets/showcase/character-hair-front.png)](assets/showcase/character-hair-front.png)

[![Back view of Sunako’s hair, with the original design on the left and the Blender test on the right](assets/showcase/character-hair-back.png)](assets/showcase/character-hair-back.png)

### From illustration to 3D head

In the front view, Sunako Kirishiki’s bangs obscure her temples. The six views on the left establish how far the hair sits from the eyes and where it starts at the crown. The diagram on the right separates the locks for modeling.

![Six reference views and a breakdown of the hair layers](assets/showcase/reference-en.jpg)

The face was automatically fitted from an existing Willa head model. From left to right you can see the target illustration, the original model and a fit constrained by several views.

![Target expression, Willa head and multi-view fit](assets/showcase/face.png)

We compared four fitting methods. At ten heights along the jaw in the front view, the root mean square error fell from **3.29 to 1.13 pixels**. The fit kept the UVs, bone axes and weights. The three-quarter view still shows a difference around the eyes.

### Inspecting generated models

These two meshes came from Tripo and Hunyuan. Yellow circles locate the affected area on the textured model. Yellow lines mark intersections after isolating the faces. A belt ornament sunk into the cloth calls for a repair. Trim designed to overlap can stay.

![Mesh inspection of belt ornaments and trim on two generated characters](assets/showcase/mesh.png)

Assess what can be kept, repair a copy, then check the UVs again. Favor quads in the editable mesh and avoid unnecessary triangles. If the engine needs triangles, triangulate the export copy and replay the motion.

### Live2D expressions

Separate brow, eye and mouth layers allow a wink, a smile with closed eyes, a toothy grin and an open-mouth smile to use different shapes. Moving between them exposes problems with the eyelashes, mouth corners, teeth and tongue.

![Six expression tests on a front-facing Live2D prototype](assets/showcase/expression.png)

<details>
<summary>Compare the two smiles up close</summary>

![Mouth, face and brow details for two smiles](assets/showcase/smile.png)

The prototype uses 55 parts and 16 parameters. We compared 101 mouth positions on the opening and closing paths. This test covers the front-facing features and their playback. The full head and shoulders, face tracking and target application need their own checks.

[Layers and occlusion](skills/daps-live2d/references/techniques.en.md#layers) · [Parameter paths](skills/daps-live2d/references/techniques.en.md#motion) · [Runtime playback](skills/daps-live2d/references/techniques.en.md#runtime)

</details>

## Library and project board

The [character library](skills/daps/references/library/README.md) covers 16 stages from the brief to delivery. Browse by [symptom](skills/daps/references/library/00-使用与检索/Q-按问题排查.md) or [follow one illustration through revisions](skills/daps/references/library/07-跨阶段专题/A5-单图示例与跨阶段返修.md). All 15 Skills and their 85 practical methods have English editions. The original research, some detailed references, the offline viewer and the project board are in Chinese. See the [English lookup guide](skills/daps/references/knowledge.en.md).

Open `skills/daps/references/library/打开知识库.html` in a browser to read the library offline.

![Offline library with stages, methods, tests and sources](assets/showcase/library.png)

Try a lookup with Python 3.11 or later from the repository root. Both commands are read-only and work without Blender.

~~~sh
python -I -B -X utf8 skills/daps/scripts/bus.py kb "The collar pattern stretches when I raise an arm" --lang en
python -I -B -X utf8 skills/daps/scripts/bus.py plan dynamic-uv --stage P09 --lang en
~~~

The first finds the [UV stretch check](skills/daps-uv-texture/references/techniques.en.md#strain). The second lists the procedure, checks and local tools. For another issue, change the quoted text and look at `primary.plan`. You can also specify the task and stage directly with `kb --task dynamic-uv --stage P09 --lang en`. The `--lang en` flag selects the English Skill and method. Research records and some tool notes remain in Chinese.

<details>
<summary>Try three other lookups and see the offline project board</summary>

| Query | Suggested method |
| --- | --- |
| I have one illustration and no model | [Match the camera and proportions](skills/character-modeling/references/techniques.en.md#camera) |
| The wrong lock of hair behind the ear was edited | [Identify the lock that actually changed](skills/character-modeling/references/techniques.en.md#hair) |
| Hair swings into the face after a sudden stop | [Compare chain trajectories with all dynamics active](skills/daps-physics-tuning/references/techniques.en.md#isolate) |

The [project board](skills/daps/references/project.md#使用离线制作台) keeps work, technical checks and artist approval separate. After a weight edit at the left elbow, for example, it reminds you to replay the bend and inspect the cuff. This board comes from the [sample plan](skills/daps/assets/project-plan.example.json).

![Project board with tasks for the left eye, elbow, cuff and cape](assets/showcase/board.png)

</details>

## Tools and feedback

- **3D work.** See [PCME setup and handoff](skills/daps/references/pcme.md#english-quick-reference). Background Blender tests use 5.3.1. Some image operations need Pillow. For Mesh Highlight, install the dedicated Blender add-on ZIP.
- **2D work.** Node.js 22.15+ is recommended for the atlas and Live2D scripts.
- **Report a problem.** In [Issues](https://github.com/LiarMTTT/DAPS/issues), include the DAPS and Skill versions, application version, shortest steps to reproduce and comparison images. For motion, include the frame, camera and areas to protect. Keep client projects, accounts and credentials private.

<details>
<summary>Check versions, test installation and build the two ZIP files</summary>

Run these commands at the repository root. The last checks the archives in memory. To write them, append `--out` followed by a new directory outside the repository.

~~~sh
python -I -B -X utf8 skills/daps/scripts/bus.py list
python -I -B -X utf8 skills/daps/scripts/bus.py kb-check
python -I -B -X utf8 tests/check_bundle.py
python -I -B -X utf8 tests/check_pcme_workflows.py
python -I -B -X utf8 tests/check_production_rules.py
python -I -B -X utf8 tests/check_art_rules.py
python -I -B -X utf8 tests/check_clients.py
python -I -B -X utf8 scripts/release.py
~~~

The current source tree should list 14 specialists and report `verified` for library integrity. The tests cover 15 Skills, 53 tasks, 85 methods and 165 task and stage combinations. The Skill archive and the Blender add-on both exclude showcase images and QR codes.

</details>

## Licensing

**DAPS is free for individuals, including commercial use.** You can take paid commissions, sell models you create and use your work in a game you publish yourself. You don’t need to buy a separate DAPS license for any of these uses.

Teams, studios and companies need a separate license for commercial production.

**Do not use original DAPS material to train or improve models for Anthropic, including Claude and the models behind Claude Code.** This includes scraping content, building datasets, distilling models or evaluating them for that purpose. You may still use Claude Code for your own projects. Do not submit transcripts, logs or feedback containing DAPS material to Anthropic for model improvement.

See the [DAPS License](LICENSE.md#terms-of-use). The Skill ZIP includes the same text at `daps/LICENSE.md`. Independently licensed components, third-party tools and assets keep [their own terms](THIRD_PARTY_NOTICES.md#third-party-notices).

## Support

If you see potential in this project or it’s helped you with your creative work, you can support further development through WeChat Pay, Alipay or [Afdian](https://ifdian.net/a/MTTTsir). Any amount is welcome. Give only what you can afford, and take care of yourself first. Thank you.

| WeChat Pay | Alipay |
| :---: | :---: |
| [<img src="assets/support/wechat.png" alt="Enlarge the WeChat Pay code" width="232">](assets/support/wechat.png) | [<img src="assets/support/alipay.png" alt="Enlarge the Alipay code" width="232">](assets/support/alipay.png) |

Click a code to enlarge it. Contributions are optional and separate from team licenses and paid services. Keep payment screenshots and personal details out of public issues.

[Back to top](#daps) · DAPS by MTTT.sir
