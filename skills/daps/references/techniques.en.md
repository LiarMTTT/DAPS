# DAPS · 数字艺术生产管线

[简体中文](techniques.md) · **English** · [Back to the Skill](../SKILL.en.md)

[Spend effort where it will be visible](#brief) · [Retest the dependencies of an edit](#regression) · [Study facial motion in isolation](#facial-study) · [Confirm a selection on visible faces](#pick)

<a id="brief"></a>

## Spend effort where it will be visible

**Task** `project-scope` **Stage** `P00`

**Procedure** Annotate the closest shot with occluded areas, silhouette turns, hand contacts and independently moving attachments. Track source mesh, export triangles, material slots and simulation chains per use. Stills and real-time delivery can share a master with separate budgets.

**Check** Switch to a low-detail copy in the same view. Inspect face and hand readability, edge shimmer and chains still attached to hidden outfits. Leave unmeasured budgets, vertex order and permissions unknown.

**If it fails** Find invisible duplicates and unused simulations first. Test lower detail on one accessory. Preserve accepted faces and silhouettes for the artist’s choice.

**Local files** [knowledge.md](knowledge.md) · [bus.py](../scripts/bus.py)

**Research records** [P00-K-GEN-01](library/01-设计与造型/P00-立项与验收.md#p00-k-gen-01) · [P00-K-PRO-01](library/01-设计与造型/P00-立项与验收.md#p00-k-pro-01) · [P00-D-GEN-01](library/01-设计与造型/P00-立项与验收.md#p00-d-gen-01) · [P00-D-GEN-02](library/01-设计与造型/P00-立项与验收.md#p00-d-gen-02) · [P00-D-GEN-03](library/01-设计与造型/P00-立项与验收.md#p00-d-gen-03) · [P00-D-PRO-01](library/01-设计与造型/P00-立项与验收.md#p00-d-pro-01) · [P00-D-PRO-02](library/01-设计与造型/P00-立项与验收.md#p00-d-pro-02) · [P00-T-01](library/01-设计与造型/P00-立项与验收.md#p00-t-01)

<a id="regression"></a>

## Retest the dependencies of an edit

**Task** `delivery-review` **Stage** `P15`

**Procedure** Track editable source, keyed master, textures and export separately. Save object, bone, key and external reference lists per revision. For color changes inspect materials near and far. For moved vertices add seams, expressions and motion. For rewiring also check mapping, weights, bakes and reimport.

**Check** Open a copy without the original machine’s cache. Inspect missing maps, dependencies, renamed objects and protected regions. Separate shape, technical, motion, reimport and target evidence.

**If it fails** Find the earliest inconsistent artifact. Redo only affected parts and dependencies. Keep prior versions and outstanding checks. Reopening alone cannot establish appearance.

**Local files** [project.md](project.md) · [project_receipts.py](../scripts/project_receipts.py)

**Research records** [P15-K-GEN-01](library/06-输出与维护/P15-交付、复开与回归.md#p15-k-gen-01) · [P15-K-PRO-01](library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P15-D-GEN-01](library/06-输出与维护/P15-交付、复开与回归.md#p15-d-gen-01) · [P15-D-PRO-01](library/06-输出与维护/P15-交付、复开与回归.md#p15-d-pro-01) · [P15-T-01](library/06-输出与维护/P15-交付、复开与回归.md#p15-t-01)

<a id="facial-study"></a>

## Study facial motion in isolation

**Task** `face-study` **Stage** `P03` `P12`

**Procedure** Use only a separate research sample. Replay neutral, half blink, open mouth and combined expressions. Record eye corners, lips and cheeks from one camera. When permitted, extract only movement relationships to test.

**Check** Keep research assets, vertices and driver output separate from production. Compare reset, side occlusion and visible mouth folds.

**If it fails** If the study tool is unconfirmed, keep it unavailable. Independently recreate test poses on the production character without importing research assets or inference output.

**Local files** [blender.md](blender.md)

**Research records** [P03-K-GEN-01](library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P12-K-GEN-01](library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P12-K-PRO-01](library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-pro-01)

<a id="pick"></a>

## Confirm a selection on visible faces

**Task** `pick` **Stage** `P08` `P09`

**Procedure** Lock the instance, topology and annotation camera. Project hits onto the frontmost visible surface. Follow shared edges in order. Test the path against existing seams, pins and protected boundaries.

**Check** Check oblique and reverse views for jumps between layers. Confirm endpoints and continuity. Record allowed gaps separately.

**If it fails** For missed hits, branches, occlusion or instance changes retain the original stroke and reselect on a matched copy. Keep edge candidates separate from seam changes.

**Local files** [selection.md](selection.md)

**Research records** [P08-K-GEN-01](library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P09-K-GEN-01](library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01)
