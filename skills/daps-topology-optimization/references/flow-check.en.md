# Regional flow and weld checks

[简体中文](flow-check.md) · **English** · [Body routing](body-flow.en.md) · [Joint review](joint-check.en.md)

Use [flow_check.py](../scripts/flow_check.py) on comparable control cages. If the high is a sculpt or dense triangles, use [rebuild comparison](rebuild-check.en.md) for shape and a prior editable cage for flow. Without a comparable cage, inspect the result and leave improvement unquantified.

## Define regions and goals first

Match pose, scale, world alignment, frame and mirror expansion. Map annotations, neighboring transitions and previously regular areas separately. Split the central breast, outer arcs, sternum and anterior armpit. Check the gluteal cleft, peak, lower fold and thigh separately. Separate outer skin and functional layers. Coordinates, goals and indices here are illustrative.

```json
{
  "regions": [
    {"name":"dense_strip", "min":[-0.1,-0.2,0.8], "max":[0.1,0,0.9], "improve":["density"], "guard":["jump_p95"]},
    {"name":"neighbor", "min":[-0.1,-0.2,0.9], "max":[0.1,0,1.0], "guard":["angle_rate","jump_rate"]}
  ],
  "joins": [
    {"name":"kept_to_new", "chain":[120,121,122,123], "closed":false}
  ]
}
```

```powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P scripts/flow_check.py -- Before.blend After.blend --object Body --inner-material "Inner" --saved-shape --spec regions.json --report flow.json
```

- Run from the Skill folder with a new report path. Use `--base-object` for a different candidate name. The default reads the authored basis. `--saved-shape` reads the saved frame and requires unchanged vertex count and ordered face cycles through evaluation. Both files remain read-only.
- Omit `--spec` for whole layers only. World boxes use Blender units, inclusive minima and exclusive maxima. Select faces by center, points by location, pairs by both faces. Overlapping samples cannot be summed. Repeat `--inner-material` per inner layer. Region `layer` defaults to `exterior`, with `inner/Exact material name` for inner surfaces. Inspect the denominator when faces straddle boundaries.
- Use ordered zero-based indices on the final candidate at retained patch joins. Omit the repeated first point of a closed chain. Inspect two oppositely wound faces per edge, connected vertex fans, near-duplicates, area ratios and valence. Regular four-way points report cross-seam spacing ratio and directional change, 0° for straight continuation. Curvature can explain turning. Trace the actual flow across the seam. `--near-vertex` defaults to 1e-7. Evaluate nearby layers before merging. Undeclared joins remain unchecked. Exclude intentional openings, distinct layers and detachable parts from continuous skin joins.

## Interpreting results

- `faces` counts faces. `density` divides this by total selected whole-face area. Quads average both triangulations. Other faces use a center fan approximation. Judge density against silhouette, openings, folds and key requirements.
- `jump_p95` and `jump_rate` report the 95th percentile and fraction reaching `--area-ratio 2` by default, using the larger divided by the smaller of two adjacent faces. Only two-face edges count. `edge_p95` measures the 95th percentile longest/shortest edge ratio per quad. `angle_rate` counts the fraction of quads with any angle deviating from 90° by more than `--angle-deviation 45` degrees. `pole_rate` counts non-four-valent interior vertices within a layer using full adjacency. Interpret mixed polygons and intentional redirection manually. Check defect geometry, crossings and folds separately.
- `locations` contains local samples for each mesh. `same_skew_corner_sets` counts exact shared world-coordinate corner sets still showing skew. Moving a point breaks equality. No repair or coverage percentage follows from this number.
- Increases are observations by default. Optional `improve` goals require decreases, `guard` disallows increases, with relative tolerance 1e-6. Use these only for justified goals. Joint support may require more faces. Unmet or unmeasurable goals, missing regions or interface defects give `blocked`. Remaining results are `needs_review`. Revisit the annotated area and neighbors with matched wireframes, subdivision highlights and motions. No metric, aggregate or face saving signs off the work.
