# Compare the high and rebuilt base without editing them

[简体中文](rebuild-check.md) · **English** · [Surface retopology](rebuild.en.md)

[rebuild_check.py](../scripts/rebuild_check.py) checks geometry for a reduction task. It reads one pair of saved meshes in a fresh background Blender process, verifies input hashes and writes only a new report. Use the [edit check](edit-check.md) for local edit diagnostics.

## Match the scope

- Use object mode, the same neutral pose, units, world placement and orientation. Match coverage and mirror expansion. If one cage represents half the body, normalize coverage on comparison copies first. For separate objects compare matching parts and reconcile the whole-body totals and any gaps. One pair measures only its own scope.
- With matching live Mirror modifiers, a raw comparison covers only authored portions. For different axes, an evaluated high or a subdivision preview, first expand mirrors consistently on comparison copies. Preserve original keys and check the seam, mirror planes and asymmetry.
- Budgets always use the authored meshes. Supply a base cage with the intended surface placement committed. If it still depends on Shrinkwrap or other adjustments, realize those on a comparison copy while preserving the original project. The report lists viewport modifiers.
- Distances use authored high geometry by default. Use `--evaluated-high` for detail supplied by viewport subdivision, multiresolution or similar effects. Verify the intended level, active keys and pose occur in that evaluation. Evaluated counts are reported separately. The budget baseline stays fixed. If the user specifies a separate realized high as the budget reference, supply it directly. Inspect shader detail, render displacement and unrealized instances separately.

## Run

From the Retopology Skill directory, replace the example files, names and material. Choose a new report path.

```powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python scripts/rebuild_check.py -- High.blend Base.blend --object Body --base-object BodyLow --inner-material "Inner" --preview 1 --report comparison.json
```

- Omit `--base-object` for matching names. For two objects in one file, supply the same path twice and name each object.
- Repeat `--inner-material` for functional layers with exact matching material names. Omitting it measures totals only. Where materials do not separate layers, review exterior and inner coverage and budgets separately.
- Repeat `--rebuild-group` for source vertex groups **explicitly requiring new flow**. It checks faces with positive group weights at all corners. Matching all their exact world-space corner sets on the base, regardless of vertex indices, is a blocker. Groups can overlap. Do not sum their counts or name protected or intentionally reused regions. Moving points can break equality, so differences cannot establish progress.
- `--preview 1` or `2` measures an in-memory Catmull-Clark preview of the base cage at the specified level. The original stack, active key deformation and bakes are excluded from this preview. Default is the raw base only.
- If specified by the brief, `--max-triangles` caps total base triangle equivalents and `--max-distance` caps the largest two-way sampled deviation in world Blender units. Distance limits apply to the preview when enabled and otherwise to the base. No tolerance is assumed.

## Read the report

- `budget` records authored face counts and triangle equivalents. An n-gon contributes n−2. Verify exported triangles separately. This reduction check requires both measures to decrease for the total and any separately measured exterior. Missing requested layers and exceeded limits are also listed in `blockers`. Correct mismatched inputs first.
- In `distances`, use `from_high` to investigate lost peaks or missing features and `to_high` to investigate protrusions or bridging over grooves. Revisit the section at the world coordinates `maximum.point` and `nearest`. Check layers and pinching. Each direction per layer samples up to 50,000 triangles evenly by index, configurable with `--samples`. Each triangle contributes three corners and its centroid to nearest-surface distances. P95 includes repeated corners. Sampling can miss extrema, reversed normals and wrong correspondences within a layer.
- A successful process exit means measurement completed. Check JSON `status` for `blocked` or `needs_review`. The report always has `signoff: null`. Review [coverage, edge flow, detail transfer, dependencies and deformation](rebuild.en.md) separately.
