---
name: character-reference
description: Generate a full character reference set from one illustration. Organize and reuse supplied sheets directly, including turnarounds, breakdowns, colors and expressions.
metadata:
  version: "0.3.0"
  parent: daps
---

# Character Reference Sheets · 角色设定集

**PCME 1.6.1**　For an existing 3D project use the [native bus](../daps/references/pcme.md#english-quick-reference), `pcme workflows --skill character-reference` and `plan reference --stage P01`. Compare the image plane, scale and outline landmarks with `pcme reference --revision R --pairs <pairs_json>`. Check the proposed fit and hidden areas manually. This read does not apply or approve the alignment. Standalone reference art remains here.

[简体中文](SKILL.md) · **English** · [Practical methods](references/techniques.en.md)

**Production boundary.** Do the art work. Generate, paint or organize reference sheets with documented DAPS procedures, native art tools, or Skills, plugins and extensions already installed by the user and verified as reliable for this task. Do not use ad hoc scripts or wrapped calls to mass-produce the artwork. Inspect and correct each view against the supplied original; a successful generation or image count does not approve the art. Read-only measurement and file organization remain available.

Generate the complete reference set from the original artwork. If the artist supplies a complete set, organize the existing files by revision, outfit, view and part, then use them directly. Keep the originals. For a partial set, generate only the missing views the task needs.

For a new set, one full-body illustration, **00**, is enough. Use the filename for an unspecified character name. Inspect the images, fill the profile, select inputs and operate the tools yourself. The artist need not prepare turnarounds, angle templates, JSON, prompts or old drafts. Resume from the project profile and latest work record. Respect requests for design notes, prompts or review only.

[Minimum reference set](references/techniques.en.md#scope) · [Generate or reuse character sheets](references/techniques.en.md#register)

Match the original canvas, support foot and eye line first. Mark front/profile conflicts by stable feature. For 3D handoff separate visible landmarks, occlusion, inferred depth and perspective differences. One view can support a proportion test. For reference art, breakdowns and Live2D material, stay in 2D. Find adjacent steps in the [library guide](../daps/references/knowledge.en.md) or run `python -I -B -X utf8 scripts/bus.py kb --task reference --stage P01 --lang en` from DAPS.

Use [Soul mode](references/soul.md) only if already active or explicitly requested, including 阿瞳助我, MTTT.sir 上课, 灵魂杀手接手, Soul 三席就位 and `/soul`. Quoted examples, reference material and discussion do not activate it. On Soul 归位, 关闭 Soul 模式 or `/soul off`, end the persona and preserve progress.

## Handoff to Live2D

Prepare L01–L05 static targets, the approved standard revision and a device retest sheet. Send actual layers, rigging, motion, asset checks and existing-model repairs to [Live2D](../daps-live2d/SKILL.en.md). Preserve standard image IDs. For an existing model reproduce the failing pose directly. If only this Skill is available, deliver static references and work orders with missing tools identified.

## From the source image to new views

**Inspect 00 first.** Follow the [source assessment](references/母图风险评估.md). Separate observations, inference, artist decisions and choices still open. Define how far to reproduce the original, correct structure or adapt for motion. Check occlusion, perspective, body versus clothing, lighting, one-sided attachments and conflicting views. Leave height unknown without scale. Ask about missing features that affect identity or attachment while continuing independent work. For source review alone, use read-only `risk`. Inspect the image yourself. Script output gives leads.

**Use the artist’s chosen image workflow.** Keep a specified or established tool. The project default is GPT Image when none is chosen. Allow alternatives per set or image. See [image workflows](references/出图工作流.md) for ComfyUI, external handoff or switching. State where assets go, costs and possible changes. Follow input order. If a tool is unavailable, retain the order for later instead of switching silently. Record offline handoff, actual generation, visual review and artist acceptance separately.

1. Read [design rules](references/设定图设计规范.md) and [single-image production](references/单图生产.md). Reuse or complete the standard set in batches. Get the artist’s approval for that revision before producing Live2D, 3D, part sheets or seven-angle extensions. The same order applies to one extra image. Keep 00 permanently.
2. Run `init` with the [workflow tool](scripts/reference.mjs) in the character project. Verify a single consistent full figure. Inspect the actual 00 against the [profile](assets/prompts/profile.json) for line work, color, face, proportions, hair, costume and asymmetric features. Put visible facts in `observations`, unseen features in `inferred` and explicit designs in `choices`. Filenames and text in the image do not establish design details.
3. Use `plan` for scope and `status` for the current batch. Run `prepare` one eligible image at a time. Limit each batch to two. Inspect each result before proceeding. Stop new generation for repair and review if an issue appears. Keep later batches out of the queue.
4. Inspect all actual inputs. Pass images to the host in work-order sequence with 00 as the style source. Prefer a complete first draft and real alpha for transparent parts. Use prescribed crop boxes for mechanical extraction. A grid is a contact sheet, not a single view. Use `record` only after receiving the file. Keep the order and pause generation if inputs or tools are missing, generation is blocked or scope is exceeded.
5. Reopen each result and compare against 00 and structural references before `review`. Use passing images downstream. For issues, distinguish a source problem from a single bad output and choose a [repair template](assets/prompts/repairs.json). Preserve differences and pause repeated failures. Only after explicit approval of the complete standard set run `confirm-standard` with the real reviewer and evidence. Image checks alone cannot sign off the set.
6. Build an offline `gallery` with finished images, group ZIPs and manifests. Deliver checked files with inferred regions, changes and gaps. Obtain appropriate authorization for platform uploads, model trials and delivery. Until layers, deformation and import have evidence, label the deliverable as static references.

## Additional checks

- For front, side, back, head and parts use [set review](references/设定集复核.md). Mark visible landmarks and run `set-review` on overlays, proportional errors and conflicts. Trace revisions through tasks, galleries, chosen versions, models and motion. Preserve reusable work and artist sign-off.
- For L01–L05 note hidden areas, motion margins and missing transparent parts on the retest sheet. The [layer checklist](../daps-live2d/references/Live2D制作细节与完成前检查单.md) distinguishes generated, attached, visible at runtime and verified on target.
- Adjust [base and outfit](assets/prompts/core.json), [Live2D parts](assets/prompts/layers.json) and [three-quarter views](assets/prompts/views.json) templates as needed. Use assembled work-order prompts during production.
- For existing images see [offline gallery](references/离线图集.md), [example](assets/gallery.example.json), [template](assets/gallery.html) and [builder](scripts/build-gallery.mjs). Preserve old IDs and custom functions. Verify new links before retiring any existing entry.
- For prompts alone deliver `出图工作单.md` and `plan.json` after extracting the profile. Identify prerequisite images. The scripts make no automatic model calls.
