# Base Mesh Fitting · 素体拟合

**简体中文** · [English](techniques.en.md)

按实际输入分路。标准素体是可复用输入，具体点数、骨位和接口取自本次文件。记录格式、绑定和接颈条件仍按本技能原规范。 拟合前只选 head 或 body，未选时只读。单项失败回到上版，不切换部位。接颈与焊接单独立项。

[验证复用前提与同构关系](#register) · [分开拟合骨段和软组织](#fit) · [先配颈线再决定是否焊接](#neck) · [用临时穿戴姿势测接口](#fit-wear) · [用同一原头比较身份拟合](#face) · [先从图里剔除鞋跟、头饰和姿势误差](#stature) · [重开后排除隐藏的依赖损坏](#proof)

<a id="register"></a>

## 验证复用前提与同构关系

**工序**　`base-register`　**阶段**　`P04` `P02` `P00` `P03`

**做法**　在只读副本分别记录单位、局部轴、对象变换、静置姿态、顶点顺序、按序面连接、UV 层、键和骨权重。给颈、腕、踝各选有方向的起点，记录环长、走向与相邻面。

**复查**　两套模板先核坐标系和对应点，再看接口与连通关系。相同顶点数只能排除部分错误。手工抽查耳、眼角与关节两侧的语义对应。

**失败处理**　未证实同构就停用按索引传形。保留未测项，另建锚点映射和局部试片。

**本地配套**　[plan.md](plan.md) · [fit_source.py](../scripts/fit_source.py)

**研究对照**　[P00-K-GEN-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P00-D-GEN-03](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-d-gen-03) · [P04-D-GEN-03](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-gen-03) · [P00-T-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-t-01)

<a id="fit"></a>

## 分开拟合骨段和软组织

**工序**　`base-fit`　**阶段**　`P02` `P04`

**做法**　只在已选 body 时调整骨段和截面，冻结整头、脚底基准和接口。沿躯干轴在胸廓、腰、骨盆取截面，再修宽、厚和体积。衣物外廓单独记录。

**复查**　同姿同尺对照正侧投影、斜视和截面曲线。弯腰或屈膝复查关节周长变化与压缩侧折叠。

**失败处理**　只有穿衣状态偏大时先查松量，不能反推裸身。若关节轴偏离或接口漂移，恢复上一段参数，分开校正骨位与体积。

**本地配套**　[plan.md](plan.md) · [fit_sections.py](../scripts/fit_sections.py)

**研究对照**　[P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="neck"></a>

## 先配颈线再决定是否焊接

**工序**　`base-fit`　**阶段**　`P03`

**做法**　拟合阶段只读检查颈线。使用同一条有向颈环固定前中、后颈与双侧锚点，比较环间距和切向。配准、接头、试焊另开独立副本和工序。

**复查**　用左右转头、低头和抬头看缝隙、法线、肤色及锁区。复查原头表情是否还能归零。

**失败处理**　错位或有损点序时保留分件，停止本轮写入，记录接口差异。在后续接颈任务中检查环向与过渡权重。

**本地配套**　[socket.md](socket.md) · [fit_socket.py](../scripts/fit_socket.py)

**研究对照**　[P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-D-GEN-03](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-gen-03) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="fit-wear"></a>

## 用临时穿戴姿势测接口

**工序**　`base-fit`　**阶段**　`P05` `P07`

**做法**　记录裸身基准，另建符合目标鞋楦或衣层的试穿姿势。脚部按净跟差试足弓、前掌与骨盆补偿，衣物优先取下层对应截面及权重作候选。

**复查**　平底与换鞋状态比较鞋底接触、足踝和膝轴。对内外衣分别做抬臂和下蹲，恢复裸身检查接口。

**失败处理**　使用可回退的局部遮罩或单独的穿戴修正。卸装后身体变化时撤回对主体的永久变形。

**本地配套**　[motion.md](motion.md) · [fit_contact.py](../scripts/fit_contact.py)

**研究对照**　[P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P05-T-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-t-01) · [P07-T-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-t-01)

<a id="face"></a>

## 用同一原头比较身份拟合

**工序**　`base-identity`　**阶段**　`P03` `P01`

**做法**　只拟合 head，冻结身体、颈口及共享绑定。以原始中性头建立正面、斜侧和侧面相机。保留眼口、耳根、颈环和表情基准，分别对照控制笼、关键点插值、局部保形和多视角联合候选。把横向眼距与局部深度误差分开。

**复查**　去掉遮脸发束，核对正面五官、斜视眼裂和侧面唇颏。带回原发型、微笑、眨眼与低头，比较锁区和材质。

**失败处理**　眼口脱位、下颌断裂、锁区变化或表情无法回零，直接回退。只有侧面不符时从原头锁正面投影，单试局部深度。

**本地配套**　[identity.md](identity.md) · [fit_identity_blender.py](../scripts/fit_identity_blender.py)

**研究对照**　[P01-K-PRO-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-pro-01) · [P03-K-PRO-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-01) · [P03-K-PRO-02](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-02) · [P03-T-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-t-01)

<a id="stature"></a>

## 先从图里剔除鞋跟、头饰和姿势误差

**工序**　`base-stature`　**阶段**　`P04` `P01`

**做法**　只拟合 body，锁住整头及表情。对齐测量姿势，选平足基准，把头顶、脚底、髋膝踝投到同一实尺。缺绝对身高时保留比例。沿骨段分别校准长度，再用正面宽度和侧面厚度约束控制笼。

**复查**　双脚落地、头型锁定、膝轴和手腕位置要同时成立。检查最大截面变化和弯曲时的局部拉长。

**失败处理**　若必须改头或拉长脚才能对齐，回查原稿透视、鞋底高度与骨盆倾斜。不要把人群均值当角色目标。

**本地配套**　[stature.md](stature.md) · [fit_stature.py](../scripts/fit_stature.py) · [fit_stature_blender.py](../scripts/fit_stature_blender.py)

**研究对照**　[P01-K-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-gen-01) · [P01-D-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-01) · [P01-D-GEN-02](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-02) · [P01-D-GEN-03](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-03) · [P01-D-GEN-04](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-d-gen-04) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="proof"></a>

## 重开后排除隐藏的依赖损坏

**工序**　`base-check`　**阶段**　`P04` `P03` `P05` `P08`

**做法**　只读重开原件和候选，核同名对象、点序与接口、UV、键、骨轴和约束。先记录零态，再用相同动作采样接颈、屈肘、膝弯和换鞋。

**复查**　将表面偏差与关节截面、局部拉伸和纹样滑移并列。已有键单开、组合与回零各查一次。

**失败处理**　先定位首个出错状态。映射不明回登记，受力不对回绑定，只有导出后丢键转回读。保留未测姿势。

**本地配套**　[review.md](review.md) · [fit_verify.py](../scripts/fit_verify.py)

**研究对照**　[P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)
