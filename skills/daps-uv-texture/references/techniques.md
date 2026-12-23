# UV & Textures · UV 与纹理

**简体中文** · [English](techniques.en.md)

先核目标图集、受检 UV 层、材质槽、贴图通道与读写范围。已能交付的展开只复查受影响的岛。

[沿格线、底色与受光分层查缝](#localize) · [在同一个岛比较两种切缝](#seam) · [按纹素和最终采样尺寸留白](#unwrap) · [让图案分界顺着已有边走](#draw) · [只补错误像素和必要的扩色区](#patch) · [回读图集和烘焙依据](#verify) · [用同镜头确认修补效果](#preview) · [沿同一条边比较几何伸缩与图案滑移](#strain) · [区分衣发丢失、背面剔除与透明排序](#readback)

<a id="localize"></a>

## 沿格线、底色与受光分层查缝

**工序**　`diagnose`　**阶段**　`P09` `P10`

**做法**　同一位置依次看棋盘、无光底色、纯灰法线和正式材质。放大接缝两边核对应面角，缩小到实际使用距离看采样。

**复查**　格线断裂先核 UV 与几何，底色错查贴图对应与扩色，只有斜光冒棱查顶点法线、切线和烘焙副本的对角线。

**失败处理**　只改一个变量做对照。若各层几何都错回查源网，避免反复重画同一条缝。

**本地配套**　[seams.md](seams.md) · [tools.md](tools.md)

**研究对照**　[P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="seam"></a>

## 在同一个岛比较两种切缝

**工序**　`trial`　**阶段**　`P09`

**做法**　在副本保存接缝、原 UV、钉点与选区。沿内臂、发际、枕颈或裁片接合处做一组藏缝候选，与另一条更短的路径同尺度展平比较。

**复查**　看检查格角度、面积差、关键图案跨缝和可见长度。确认改动没有越过预定岛，撤回时连同原属性恢复。

**失败处理**　若局部接缝变少却提高脸手畸变，保留原岛或只拆高弯曲段。

**本地配套**　[seams.md](seams.md) · [uv_workflow.py](../scripts/uv_workflow.py)

**研究对照**　[P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="unwrap"></a>

## 按纹素和最终采样尺寸留白

**工序**　`unwrap`　**阶段**　`P09`

**做法**　选择实际使用的 UV 层，分开标硬边、接缝和需独立烘焙的左右面。保留非对称面独占区。按目标像素间距分别除以图宽和图高换算 U、V 距离，确认打包工具使用单边还是总间距。

**复查**　回读最终图集测最近边界像素距离，并看多级缩略图。对照脸手与躯干的纹素密度，查翻岛与未授权重叠。

**失败处理**　退回受影响的岛，优先补采样空间与边缘扩色。不要把某张方图的数值套给其他分辨率。

**本地配套**　[seams.md](seams.md) · [uv_workflow.py](../scripts/uv_workflow.py)

**研究对照**　[P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P09-D-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-d-gen-01) · [P09-D-GEN-02](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-d-gen-02) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="draw"></a>

## 让图案分界顺着已有边走

**工序**　`paint`　**阶段**　`P09` `P10`

**做法**　标出布料饰边与发条主方向，只在允许重排的 UV 岛把对应边链拉直。对齐底图的直线色带或墨线像素列，必要时将非对称 AO 与重复纹样分开画。

**复查**　用近景掠射与远景缩略图复查锯齿、对位和色边。测试两侧同方向的跨缝采样，核对透明边缘颜色。

**失败处理**　拉直导致大面积扭曲时恢复原岛并改画线条。只有明确允许改网时才另试支撑环。

**本地配套**　[paint.md](paint.md) · [paint_set.py](../scripts/paint_set.py)

**研究对照**　[P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="patch"></a>

## 只补错误像素和必要的扩色区

**工序**　`repair`　**阶段**　`P09` `P10`

**做法**　以原图和同版 UV 面覆盖生成局部范围，分开图案主体、边缘扩色和保护区。先校正跨缝两边的方向，再在新图层补绘。

**复查**　按通道对比差异，核非目标像素、原透明度、邻岛和收缩后的低分辨率采样。检查图集仍引用正确图像。

**失败处理**　保护区变化立即恢复原图。缝只在动作中错位先查动态 UV，只有灯光下有痕先查法线。

**本地配套**　[paint.md](paint.md) · [texture_job.py](../scripts/texture_job.py)

**研究对照**　[P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01)

<a id="verify"></a>

## 回读图集和烘焙依据

**工序**　`verify`　**阶段**　`P09` `P14`

**做法**　从保存副本独立重开，核材质槽、UV 层名、面覆盖、图像尺寸、色彩空间、纹理路径和实际像素。切线法线烘焙在独立低模上固定对角线，保留可编辑源件。

**复查**　低模、烘焙副本与重导件用同方向光照看凹凸。用已知朝向的小样核目标端通道约定，不能仅凭引擎名反相。

**失败处理**　缺图先修路径和绑定。切线、对角线或投射笼不一致时只重烘受影响部分。

**本地配套**　[tools.md](tools.md) · [model_io.py](../scripts/model_io.py)

**研究对照**　[P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="preview"></a>

## 用同镜头确认修补效果

**工序**　`preview`　**阶段**　`P09` `P10`

**做法**　保持相机、曝光、输出色彩变换和灯光，保存原图、候选底色和材质预览。斜角查看法线、衣摆、发梢透明边与跨缝纹样。

**复查**　近看采样与锐度，再按目标距离查色块、发丝和闪变。无光图和正式渲染分别记录。

**失败处理**　对照条件变了先恢复变量。预览正确而交付图错误，查实际引用与保存后的文件。

**本地配套**　[tools.md](tools.md)

**研究对照**　[P09-K-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-pro-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P10-T-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-t-01)

<a id="strain"></a>

## 沿同一条边比较几何伸缩与图案滑移

**工序**　`dynamic-uv`　**阶段**　`P09` `P13` `P08` `P07`

**做法**　固定拓扑、UV 层、动作和采样时间，跟踪同一组三角或面角。对照参考与动作中的边长比和面积变化，在物理同向的缝两边取等距颜色样本。

**复查**　同时看袖口轮廓、检查格和花纹。几何与纹样一起拉长先查绑定，格线稳定但颜色断开查接缝，空白或退化样本单列。

**失败处理**　点序或对角线已变就先恢复可比较映射。不能靠自动抹平跨缝颜色掩盖材料分界或关节变形。

**本地配套**　[dynamic.md](dynamic.md) · [dynamic_plan.py](../scripts/dynamic_plan.py) · [dynamic_check.py](../scripts/dynamic_check.py)

**研究对照**　[P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P09-T-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-t-01)

<a id="readback"></a>

## 区分衣发丢失、背面剔除与透明排序

**工序**　`material-readback`　**阶段**　`P14` `P09` `P10`

**做法**　用同一文件在空工程重导并对照目标端。先查物体与面是否存在，再依次用不透明无光材质、单侧显示、原透明材质测试。核底色、数据贴图和通道绑定。

**复查**　分别记录源件、重导和目标端的可见性与材质槽。检查贴图颜色管理、蒙皮、转身时叠层、法线方向和目标着色器。

**失败处理**　无几何回查导出选择，曲线发还要核对导出器是否保留该类型，在副本检查转网格后的截面。只有背面消失查绕序与剔除，关闭透明后恢复则转 TA。保留源文件和原材质。

**本地配套**　[dynamic.md](dynamic.md) · [model.md](model.md)

**研究对照**　[P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P10-K-GEN-01](../../daps/references/library/04-拓扑与表面/P10-材质、风格与渲染.md#p10-k-gen-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)
