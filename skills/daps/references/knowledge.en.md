# DAPS character library

[简体中文](knowledge.md) · **English** · [DAPS](../SKILL.en.md)

Start with the intended use, symptom and areas to protect. The current project, artist decisions and the responsible Skill guide production. The [offline viewer](library/打开知识库.html) and [research index](library/README.md) preserve the original Chinese research, test designs and sources. Local lookup needs no network. External sources require a connection.

## Find the right Skill

1. Identify whether the artist wants an explanation, diagnosis, sample, edit or delivery. When the task is known, go directly to its Skill or plan. Otherwise give `kb` the affected part, symptom and circumstances.
2. Check `primary.skill`, `primary.method`, `knowledge` and the actual target. Open `primary.skill_path` and use `primary.plan` to retrieve the procedure. Look up independent problems separately. `inspect_separately` lists limited candidates. On a miss, keep the original issue and try a shorter phrase or the catalog.
3. Before making changes verify the object, source revision, locks and rollback. Keep review requests read-only. Leave unknown measurements blank. Research instructions, batch commands, thresholds, permissions and sample approvals apply only in their original contexts. Verify version, purpose and sources before using any values.
4. Retest the original view or frame, neighboring parts, protected areas and affected downstream work. Separate technical checks, shape, motion, reimport and target results.

From the DAPS Skill folder, try these read-only examples.

~~~sh
python -I -B -X utf8 scripts/bus.py kb "The wrong lock of hair behind the ear was edited" --lang en
python -I -B -X utf8 scripts/bus.py route "Hair swings into the face after a sudden stop" --lang en
python -I -B -X utf8 scripts/bus.py kb --skill daps-general-modeling --stage P07 --lang en
python -I -B -X utf8 scripts/bus.py kb --task base-fit --stage P04 --lang en
python -I -B -X utf8 scripts/bus.py plan character-review --stage P06 --lang en
python -I -B -X utf8 scripts/bus.py plan hair-review --stage P06 --lang en
python -I -B -X utf8 scripts/bus.py plan model --stage P12 --lang en
python -I -B -X utf8 scripts/bus.py kb --id P06-K-PRO-01 --lang en
python -I -B -X utf8 scripts/bus.py kb P06-T-01 --lang en
python -I -B -X utf8 scripts/bus.py kb --find "袖窿" --limit 2 --lang en
python -I -B -X utf8 scripts/bus.py kb-check
~~~

`route` is an alias for `kb`. With no question, browse stages and owners. Supply a stage, task or Skill to see available combinations in `routes` and a suggested entry in `primary`. Add filters to narrow a question. A filter cannot manufacture a match. An incompatible task and stage are an input error. Use `--lang en` for English Skill links and methods. The research records, some diagnostic notes and literal source search use the original language.

Paths are relative to this Skill. A missing sibling returns `installed: false`. For status or a board use `primary.entry`. Export only on request to an agreed destination. Live2D layers, parameters and runtime packages have a separate 2D route. Static reference sheets belong to Character Reference. Ordinary props rarely need the full library.

## Read a method

The local specialist supplies `version`, `path`, `action`, `check` and `fallback`. Use `files` for scripts or notes, `missing_files` for gaps and `records` for source IDs. On an unavailable method inspect `reason`. A lookup leaves work and acceptance unchanged.

- For [shared hair or twists](../../character-modeling/references/techniques.en.md#strand-proof) use `plan hair-review --stage P06 --lang en`. When sharing is the only question, start with [strand_scope.py](../../character-modeling/scripts/strand_scope.py) and stop once ownership is clear.
- For [split expressions](../../character-modeling/references/techniques.en.md#expression) use `plan model --stage P12 --lang en`. [check_split.py](../../character-modeling/scripts/check_split.py) compares effective displacement on a common basis. Verify sides, drivers and motion in playback.
- Use `kb --id P06-K-PRO-01 --lang en` to find linked methods, or `kb --find "中线" --lang en` for a literal source search. `primary` identifies the owner and `methods` lists other uses.

## Examples

| Symptom | First check | If conditions change |
| --- | --- | --- |
| Half the face is hidden in the drawing | Label visible, hidden and inferred features. | Test depth on a camera-matched blockout. |
| An idea without assets | At P00 establish use, silhouette and recognizable features. | Register one or more views at P01. |
| The intended lock never changed | Match the target and protected regions across revisions. | Edit only the confirmed lock. |
| Bangs enter the face at rest | Inspect the isolated lock and profile at P06. | If motion alone causes it, compare controls and solver outputs with every dynamic chain active at P13. |
| The cuff stretches on an arm raise | Check whether silhouette and pattern deform together. | Inspect UVs for pattern drift, weights for torso drag and physics settings for overshoot. |
| New triangles after editing | Compare source and evaluated mesh. | Send reversed, duplicate or internal faces to repair. |
| A key disappears in the engine | Compare export and clean import. | If missing earlier after retopology, inspect key correspondence. |
| A garment vanishes after export | Check geometry, culling and alpha at P14. | Use rigging for bone offsets and export settings for lost keys. |

## Evidence and limits

- The [task map](library-routes.json) and [English terms](../scripts/daps_english.py) route symptoms to a single owner per task in [bus.py](../scripts/bus.py). The [method reader](../scripts/daps_methods.py) reads local instructions. Without a terminal use the [stage index](library/索引.json).
- `plan` supplies a method and applicable stage. `kb` adds references and tests. Use full IDs with `--id`. K means procedure or case, D conditional data, T proposed test, R resource and license lead, S source. Reading R or S retrieves metadata only.
- See [pending measurements](library/00-使用与检索/G-待测项与整理记录.md) for empty values, CSV repairs and source limits. `kb-check` verifies files, links and coverage. Real tests and approval require separate evidence.
- Matching uses local phrases. Specify whether the issue occurs at rest or in motion, in source or after export, and in 2D or 3D. Ranking is not a probability. Use explicit task and stage IDs when a phrase is ambiguous.
- Follow the relevant part of the [modeling specification](../../character-modeling/references/建模执行规范.md). Start, repair and delivery are independent entry points.
