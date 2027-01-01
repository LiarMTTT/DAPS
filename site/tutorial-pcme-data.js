// PCME 1.6.1 · Gemini tutorial copy, with access by stage from DAPS bus.py and the release smoke test.
window.dapsPcmeData = {
  "guide": {
    "title": "PCME 接入与实操教程",
    "intro": "PCME 是本机三维编辑引擎与工作台，配合已有 DAPS 技能查模型、试改副本并交回复核。真实数据留在本机，原件只读，最终由你人工签收。",
    "entry": "需要 Agent 在本机查模型和试改副本时，进入 PCME 工作台与接入教程。",
    "mapIntro": "上表按每道工序的全部阶段统计。仅看默认阶段时，pcme workflows 会列出 22 道只读、1 道仅选区和 10 道可试改。差异来自 paint，默认 P09 只读，P10 才能试绘。请选中下方工序与阶段，操作前再核对在线权限。",
    "headless": {
      "title": "用无窗口沙盒单独自测",
      "text": "配好依赖后在同一个 PowerShell 窗口运行下方代码。它用 with Sandbox 另起无窗口空工程查版本与修订号，不连正在编辑的窗口，退出时自动关闭该实例。连接已有工作台仍用常规 Client。"
    },
    "lessons": [
      {
        "id": "setup",
        "title": "解压工作台并打开副本",
        "goal": "分清技能包与工作台，用自己的模型副本开始",
        "intro": "DAPS 1.4.0 负责技能流程，PCME 1.6.1 提供 Windows x64 工作台与 SDK，配合 DAPS 运行。发布包不含样例模型和参数库，首次打开为空工程，请用自己的副本开始。",
        "steps": [
          [
            "核对两份发行压缩包",
            "下载 DAPS 1.4.0 技能包与 PCME 1.6.1 Windows x64 压缩包，逐一对照旁边的 SHA-256 校验值。手动安装时把 15 个技能目录并排放入客户端的技能目录。Blender 网格高亮插件可单独选装。"
          ],
          [
            "解压并保留同级目录",
            "把 PCME 压缩包解压到可写目录，保持同级的「交付」与「PCME」两个文件夹在一起。工作台自带桌面运行环境，SDK 脚本、依赖清单和客户端配置模板都保存在「PCME」目录里。"
          ],
          [
            "保护原件并打开副本",
            "把原始模型单独存成只读备份，双击「交付」里的 PCME.exe 打开空白工作台。按 Ctrl+N 新建工程，或从文件菜单导入自己的模型，立即按 Ctrl+S 另存为工作副本。"
          ],
          [
            "核对视口与基础界面",
            "按 Q 点选物件，按 F 聚焦到画面中央，按 F3 呼出工具搜索面板。看底部状态栏显示的当前点面数、工程单位和版本号，确认副本已正常载入。拖动旋转时可在底栏查看 GPU 或 CPU 指示与帧率。"
          ]
        ],
        "pass": "工作台载入自己的副本，状态栏显示点面数、单位和版本，按 Q、F、F3 正常响应，原件保持只读。",
        "fail": "打不开工作台先查「交付」与「PCME」是否同级且目录可写。导入失败先核对文件格式与来源完整性，保持原件不动。",
        "prompt": "请只读核查我本机的 DAPS 技能目录与解压后的 PCME 目录结构。确认 DAPS 版本、同级的交付目录与 PCME SDK 目录是否完整，并分别核对交付子目录下的工作台程序、SDK 子目录下的依赖清单以及我的只读原件备份。先不要改动文件或安装依赖，缺项请立即停下并交回核查清单。",
        "terms": [
          [
            "工作台",
            "PCME 自带的 Windows x64 原生桌面窗口，用来查看模型、划定选区和人工接管操作。"
          ],
          [
            "工作副本",
            "从原始模型另存出来供本轮修改的独立工程文件，用来确保原始资产始终保持只读。"
          ],
          [
            "SDK 目录",
            "解压包中名为 PCME 的文件夹，集中存放 Python 接口脚本、依赖清单和客户端模板。"
          ]
        ]
      },
      {
        "id": "connect",
        "title": "配好环境并连通工作台",
        "goal": "配好 Python 3.12 并完成首次只读状态核对",
        "intro": "DAPS 原生接口使用 Python 3.12 x64 与 DAPS_PCME_ROOT 指向的 SDK 目录。连接后先用 status 只读查状态，MCP 按需配置，DSH 每次调用须带 dsh 标识。",
        "steps": [
          [
            "准备 Python 3.12 x64 环境",
            "在 PCME 解压根目录用 Python 3.12 x64 建独立虚拟环境，按 SDK 目录里的依赖清单安装依赖。把环境变量 DAPS_PCME_ROOT 指向 PCME 文件夹，并让运行 DAPS 的 Agent 共用同一解释器和该变量。"
          ],
          [
            "按需启动工作台",
            "只有需要打开工作台时才运行 pcme launch。已打开同一工程时会复用窗口，发现其他工程时保留现场。核对 ready、action 和 project 后再查 status。启动工作台不授予写入权限。"
          ],
          [
            "按需配置 MCP 兼容入口",
            "走 DAPS 总线和原生 SDK 时不必配置 MCP。需要 MCP 工具清单时，保持工作台运行，参照 SDK 目录里的客户端模板把引擎程序绝对路径合并到对应配置，接入外部模型前先确认可共享的数据范围。"
          ],
          [
            "显式指定 DSH 客户端标识",
            "使用 DeepSeek Harness 时，总线传 --actor dsh，SDK 指定 actor 参数为 dsh，MCP 配置保留 --client dsh。仅总线与 SDK 省略标识会默认按 codex 归属，该标识只约束同一候选的试改与提交，独立 handback 复测无需传入。"
          ],
          [
            "运行首次只读 status 检查",
            "确认工作台正开着你的工作副本，让 Agent 执行一次只读的 status 状态查询。核对返回的版本号、可用状态、当前修订号、选区点数和读写权限，首次连接不做任何修改。"
          ]
        ],
        "pass": "status 返回可用状态、配套版本和当前修订号，工程单位与选区同工作台一致，客户端标识无误。",
        "fail": "连不上先查工作台、Python 3.12 x64 与 SDK 路径。DSH 报错先查对应入口是否带 dsh 标识。",
        "prompt": "请只读核对当前会话里 DAPS 与 PCME 的连接状态，确认 Python 版本、DAPS_PCME_ROOT 路径、PCME 版本、客户端标识、当前修订号与写入权限。使用 DSH 时请显式传入 dsh 标识。若环境缺失、版本不配套或未连上运行中的工作台请先停下说明原因，不要改动配置或工程，交回只读状态清单。",
        "terms": [
          [
            "DAPS_PCME_ROOT",
            "指向本机可信 PCME SDK 文件夹的环境变量，用来告诉 DAPS 从哪里加载原生适配器。"
          ],
          [
            "客户端标识",
            "区分同一候选试改与提交归属的调用方标识，不提供账号认证，独立交回复测不依赖它。"
          ],
          [
            "修订号",
            "随工程打开、改动、换选或撤销同步更新的状态编号，用来阻断基于旧版本的过期写入。"
          ]
        ]
      },
      {
        "id": "inspect",
        "title": "扫描遮挡并按需读几何",
        "goal": "核对选区、原面编号与背面遮挡，只读必要局部数据",
        "intro": "工作台和 Agent 共享同一份本机空间沙盒，完整网格、原面映射和共享页都留在本机。按需只查目标选区、少数邻环和所需字段，能减少等待和 token 消耗，返回进对话的摘要仍会占用上下文。",
        "steps": [
          [
            "在工作台选区并锁定周边",
            "在左侧大纲搜部位或用 Q 点选、B 框选、Shift+B 套索、C 圈选划定目标，先锁定周边保护区。按 Alt+Z 切半透明或按 I 固定隔离，按 V 只切换框选、套索和圈选的穿透方式。"
          ],
          [
            "按空格扫描并排查背面遮挡",
            "普通视口按空格执行空间扫描，按 T 开关被遮挡的扫描点，点击交点查看沿视线的层序、层间距和原面编号。按左右方括号键前后切层，按 J 在同层重合面间切换，确认内层没有遗漏。"
          ],
          [
            "让 Agent 按需读取局部几何",
            "请 Agent 绑定当前修订号，只读取目标选区和少量邻环的局部几何，需要时再附带 UV 或权重。真实点面数组保留在本机共享页，只把紧凑摘要和命中统计传回对话。"
          ],
          [
            "核对两边编号并控制返回量",
            "对照 Agent 回传的部位名、稳定原面编号、选中点数和锁定点数，与工作台选区和扫描结果逐项确认。信息足够判断时就停止扩查，不要请求整模顶点列表或整张贴图进入对话。"
          ]
        ],
        "pass": "查询返回的选中点数、锁定点数和目标原面编号与工作台选区和扫描结果一致，前后遮挡层序清楚。",
        "fail": "点数对不上先重查状态，确认没换副本或改选。漏看内壳时在扫描栏切穿透层级、按 T 显示遮挡点，或整模复查遮挡。",
        "prompt": "请对当前工作台打开的副本做一次只读空间检查。按最新修订号读取我当前选区和少量邻环的局部摘要，核对实际部位名、选中与锁定点数、关键原面编号以及沿视线的前后遮挡关系。完整网格数据留在本机，不要输出整模顶点数组、不要扩大选区，也不要改动模型。若修订号已变或未选中目标请先停下，交回紧凑的局部观察报告。",
        "terms": [
          [
            "空间沙盒",
            "在本机统一持有工作副本网格、原面编号、选区锁区和检查数据的运行环境。"
          ],
          [
            "原面编号",
            "多边形原面自带的稳定编号，可从求交三角面反查来源并在多次观察间保持对应。"
          ],
          [
            "按需局部读取",
            "只把目标选区及少量邻域的摘要传给对话的做法，用来减少等待和上下文消耗。"
          ]
        ]
      },
      {
        "id": "workflows",
        "title": "查清工序阶段和在线权限",
        "goal": "按专项和阶段分清读写边界，再对照在线工程权限",
        "intro": "DAPS 的 53 道工序中，总技能和 13 个专项共接入 33 道 PCME 原生工序。按全部阶段统计，21 道只读、1 道仅调整选区，11 道可在指定阶段试改。其余 20 道回到原专项处理。",
        "steps": [
          [
            "离线查清工序和阶段范围",
            "不启动引擎，先让 Agent 通过 DAPS 离线工序列表按专项、任务和 P 阶段筛选当前步骤。确认对应工序属于只读核查、仅调整选区，还是在当前阶段允许发起试改。"
          ],
          [
            "对照同一工序的阶段差异",
            "留意同一任务在不同阶段的权限变化，例如模型编辑在建模阶段可出候选，到了形态验收或汇总阶段转为只读，纹理绘制在展开阶段只做诊断，进入材质阶段才允许试绘。"
          ],
          [
            "在线核对实权再决定行动",
            "离线计划只划定能力上限，再读在线状态核对实际访问级别、控制模式和锁区。在线可能比离线更严，遇到只读、暂停、接管或专项独占时按更严边界停写，仅在宿主允许读取时继续检查，不挪用其他工序绕开保护。"
          ],
          [
            "核对六道新增只读工序",
            "reference 按参考图点对查配准，verify 查 UV 质量，controls-check 核对姿势和变形骨组。motion-check、physics 和 physics-check 可查全链解算与碰撞，仍要回原宿主核对完整依赖和动作表现。"
          ]
        ],
        "pass": "离线计划查清了当前阶段的能力上限，在线状态确认了实际权限，且满足本步读写或只读检查需要。",
        "fail": "离线允许试改、在线权限更严时，先查工作台是否只读、暂停、接管或缺依赖。仅专项支持的工序回到原 DAPS 专项继续。",
        "prompt": "请先离线查询我当前任务对应的 DAPS 原生工序和所处阶段计划，列出这一阶段的能力上限和必核证据。再读取正在运行的 PCME 在线状态，确认当前工程的实际权限、控制模式与锁区。若本步打算试改却遇到离线或在线只读、缺写入权或需回原专项，请停在只读并说明原因，不要发起试改，交回权限对照表。",
        "terms": [
          [
            "原生工序",
            "DAPS 中已与 PCME 对接的 33 道工序，各自说明能回传的证据和仍需人工复核的内容。"
          ],
          [
            "阶段权限",
            "随 P00 到 P15 制作进度变化的读写上限，同一工序在不同阶段开放的能力不同。"
          ],
          [
            "离线计划",
            "无需启动引擎即可通过 DAPS 查到的工序分工、前置条件与验收要点清单。"
          ]
        ]
      },
      {
        "id": "tools",
        "title": "查参数工具并测桌面落点",
        "goal": "查清吸附参数，选中杯子并锁定桌面，核对目标原面",
        "intro": "PCME 提供 94 个内置建模与编辑工具，另有 9 组基础工具、71 项操作。先查当前工程可用的动作和参数，再拿自己的杯子和桌面副本测落点。",
        "steps": [
          [
            "打开自己的杯子与桌面副本",
            "打开你自己准备的杯子与桌面道具副本，没有现成模型也可在空工程新建两个简易几何体代替。确保原件只读留底、杯桌名称清楚，本练习不依赖随包场景。"
          ],
          [
            "按工程状态查可用参数工具",
            "在工作台按 F3 搜索精确变换或按 P 展开面板，同时让 Agent 按当前工程状态查询可用基础工具。进一步展开表面吸附的参数定义、必填字段、默认单位和前置权限。"
          ],
          [
            "选定杯子并锁定桌面周边",
            "在左侧大纲选中杯子，将桌面以及桌旁其他道具全部锁定。核对状态栏的工程单位，确认尺寸已按毫米定标，若缺少有效比例则只按原工程单位记录而不硬换毫米。"
          ],
          [
            "实测桌面目标原面与朝向",
            "在精确变换里把吸附设为表面、枢轴设为底部，用工作台预览后按 Esc 取消，或让 Agent 只读探测桌面落点，读出目标原面编号与法线朝向。确认目标面朝上后先不写入，留给下一节出候选。"
          ]
        ],
        "pass": "已查清表面吸附的参数与条件，选定杯子并锁定桌面，拿到了目标桌面的稳定原面编号和工程单位。",
        "fail": "工具显示不可用先查是否选中了杯子且未锁定。探不到桌面或朝向不对时，复查桌面法线、隐藏状态与视角位置。",
        "prompt": "请针对当前打开的杯子与桌面副本，只读查询当下可用的精确变换与表面吸附工具，列出吸附动作的参数、单位和前置条件。再核对我选中的杯子、已锁定的桌面和工程单位，只读探测目标桌面的稳定原面编号与法线朝向。若未选定杯子、桌面未锁定或缺少目标面请先停下，不要试改或写入，交回工具清单与目标面核对表。",
        "terms": [
          [
            "参数化工具目录",
            "引擎按当前工程状态生成的可用工具清单，可逐项查看字段定义、默认值和限制。"
          ],
          [
            "吸附枢轴",
            "执行贴合定位时用来对准目标表面的基准点，例如以杯底作为落到桌面的基准。"
          ],
          [
            "工程单位",
            "当前模型记录坐标与位移使用的标尺，未确认实物比例前不能直接当毫米计算。"
          ]
        ]
      },
      {
        "id": "trial",
        "title": "在限制内试改并练习接管",
        "goal": "对同一杯子跑通受限试算、结果对比与人工接管停写",
        "intro": "在 P02 通用建模练习中，使用 --task mesh 和 --stage P02，绑定最新修订号生成受限候选。核对落点误差与受影响范围后，练习人工接管。本节只试算，不提交。",
        "steps": [
          [
            "绑定新修订号并设局部限制",
            "沿用上一节的杯子与桌面副本，先读取最新修订号，确认仅杯子在选区内、桌面和旁物已锁。向 Agent 明确本轮允许移动的点数范围、位移限制以及禁止改动选区外的要求。"
          ],
          [
            "只生成候选并留存证据",
            "让 Agent 发起杯底吸附试算，严禁提交，记下返回的候选编号、基准修订号以及落点误差、移动点数和选区外变化等必要证据。逐项对照这些数据，确认未越界且无新增穿插。"
          ],
          [
            "遇拒查原因而不放宽规则",
            "如果试算被引擎拦下，读取失败记录和异常位置，核对吸附面、锁区、位移上限或修订号是否过期。定位原因后调整输入再试算，绝不放宽检查条件或删掉保护锁。"
          ],
          [
            "练习人工接管并确认停写",
            "在工作台切到接管或暂停，或手动微调选区，观察修订号更新并确认旧候选作废、外部写入停止。练习完接管后，下一节恢复权限时须重读状态并重新试算新候选，不能沿用已作废的旧候选。"
          ]
        ],
        "pass": "已记下合格候选号、基准修订号和零越界证据，接管后旧候选作废且当前工作副本尚未写入。",
        "fail": "提示修订号过期时重新读取状态再试算。若试算因超点数、超位移或触碰锁区失败，先核对选区和目标面，不要强行提交。",
        "prompt": "请在当前杯子与桌面副本上只执行一次受限试算，严禁提交或覆盖文件。按计划使用 --task mesh --stage P02，先核对最新修订号，确认仅杯子在选区内且桌面与周边已锁，按我确认的点数和位移边界把杯底吸附到目标桌面原面。若状态变化、已接管、触碰锁区或检查未通过请停下汇报，不要放宽限制，交回候选号、基准修订号、落点误差和选区外变化证据。",
        "terms": [
          [
            "候选",
            "试算后暂存的待审结果，用来核对位移、误差和异常，不会改动当前工作副本。"
          ],
          [
            "局部限制",
            "试算时约定的最大移动点数、最大位移和保护范围，任何越界都会被引擎直接拒绝。"
          ],
          [
            "人工接管",
            "创作者随时拿回操作控制权的机制，接管期间外部写入立即停止且既有候选失效。"
          ]
        ]
      },
      {
        "id": "handback",
        "title": "确认提交并复测回执",
        "goal": "确认杯子候选后安全提交、防重发并完成人工签收",
        "intro": "试改结果经你确认后才能提交，并另存为新的工作副本。每次提交绑定唯一请求号以防超时重发造成重复写入，随后由 DAPS 重开副本并独立重放操作历史，最后由你亲眼检查签收。",
        "steps": [
          [
            "确认有效候选后再授权提交",
            "若上一节练习过接管或改选，恢复可写权限后先让 Agent 重读最新修订号、重新试算并确认新的候选号与基准修订号。核对无误后再明确授权提交并另存新副本，试改与提交沿用同一客户端标识。沿用候选的阶段，例如本练习为 --stage P02。切换阶段后须重新按计划试算。"
          ],
          [
            "管好请求号防止重复写入",
            "每笔新提交使用新的请求号，完成后立即记录返回的新修订号供后续使用。如果提交中途超时或断连，只允许原样带上旧请求号、原修订号和相同参数重试，确保改动最多生效一次。"
          ],
          [
            "留齐四件文件并跑交回复核",
            "把编辑前快照、编辑后 .pcme、同名 .pcme.history 和 .pcme.daps.json 四件一起保留，.pcmez 归档不能代替它们。执行独立的 DAPS 交回复核，无需传客户端标识，系统会重开新副本、重放历史并核对原件摘要与篡改。检查 stage 与 stage_verified 字段。缺少阶段记录的旧回执仅用于只读复测，标记为阶段未核实。"
          ],
          [
            "重开新副本完成人工签收",
            "技术回执通过仅登记为待验收，视觉效果仍需人工确认。在工作台重开新保存的副本，绕杯子底沿和桌面多角度核对贴合与周边物件位置，确认满意后再由你完成人工签收。"
          ]
        ],
        "pass": "四件交回文件齐全，独立交回重放通过且原件未变，你在工作台重开查看杯底贴合满意。",
        "fail": "提示重发冲突或候选已作废时先重读状态并重算新候选，切勿盲目换请求号提交。交回报错缺文件先查四件是否同目录。",
        "prompt": "请先核对当前杯子吸附候选和基准修订号是否仍有效，若因上一节接管或改选已作废，请先重读状态并重新试算给我确认。候选有效且经我确认后，用同一客户端标识和同一阶段 --stage P02 提交并另存新副本，新提交用新请求号，超时仅原样重发。提交后核齐四件交回文件再跑独立 DAPS 交回复核，失败请停下，交回新修订号与复核摘要。",
        "terms": [
          [
            "请求号",
            "单笔提交的唯一编号，超时重试时原样复用可防止同一编辑被引擎重复执行。"
          ],
          [
            "交回复核",
            "由 DAPS 读取编辑前后副本、历史与回执并独立重放操作的技术核验流程。"
          ],
          [
            "人工签收",
            "创作者重开成品亲眼查看造型与贴合后做出的最终认可，技术通过不能替代。"
          ]
        ]
      },
      {
        "id": "surface",
        "title": "核查网格、UV、材质与实时光影",
        "goal": "核对发束衣物选区、网格、UV 贴图与同机位材质",
        "intro": "处理角色发束或衣物时，选区、拓扑、UV 贴图和材质互相牵连。PCME 允许在副本里分步查面朝向、复制 UV 图层和固定机位对比画面，保持原件和贴图留在本地，减少返工。",
        "steps": [
          [
            "框定发束或衣物并锁定内层",
            "打开自己的角色副本，按部位、材质或连通块只选目标发束或衣片，先锁定头脸和内层身体。用半透明视图与空间扫描核对前后遮挡和层间距，防止误选到贴近的皮肤或内衬。"
          ],
          [
            "查网格朝向并保护设计开口",
            "按 N 打开网格面板，用 Alt+N 和 Alt+B 核对法线朝向与背面剔除，把衣领、袖口这类设计开口与坏面分开。用按距离合并或雕刻写回前先留独立备份，确保形态键和接缝受保护。"
          ],
          [
            "复制 UV 图层查展开与纹理",
            "按 U 进入 UV 与纹理工作台，优先复制新图层再做展开、排岛或转印，保留原始贴图可对照。检查重叠、拉伸、岛间距、漏烘像素和过小三角面，记住纹理绘制在展开阶段只做诊断。"
          ],
          [
            "在旋转中检查工程灯与投影",
            "在普通建模视口打开「视口显示与隔离」中的「视口阴影」。确认工程、灯和投影物件的渲染开关。拖动旋转或按 Ctrl+Q 切四视图，悬停底栏 GPU 标记，核对显卡、工程灯数、投影灯数和阴影贴图状态。仅移动相机时复用阴影贴图。"
          ],
          [
            "固定同机位核对材质与光照",
            "按 L 打开材质与渲染界面，先确认选区覆盖了目标材质槽的全部使用面。按 2 后点摄影机卡的「写入取景」固定机位，按 B 再点「法线」并横拖分界对照，保持机位与曝光不变再按 F9 输出对照图。"
          ]
        ],
        "pass": "发束衣物选区准确无误选，设计开口完整，UV 无意外重叠与漏烘，同机位分屏和出图外观一致。",
        "fail": "改 UV 后贴图错位先撤销并改用复制新层。材质试改被拒先查选区是否涵盖同槽全部面以及当前阶段是否允许写材质。",
        "prompt": "请对当前角色副本里已选中的发束或衣物做只读表面检查。核对内层是否锁定，检查面朝向、异常边、设计开口，以及当前 UV 的重叠、拉伸与留边。查材质时确认选区覆盖同槽全部使用面并固定同机位条件，贴图留在本机。工序只读不影响本次只读检查，若选区不完整或未打开目标副本请停下，不要改网或提交，交回核查表。",
        "terms": [
          [
            "设计开口",
            "衣领、袖口、眼裂或口腔这类按结构需要留出的开放边界，修网时不能一律封口。"
          ],
          [
            "UV 图层",
            "保存三维表面摊平到二维贴图坐标的独立层，先复制新层再改可留住原外观对照。"
          ],
          [
            "同机位对照",
            "在完全相同的摄影机位置、灯光和曝光条件下比较前后画面的视觉核验方式。"
          ],
          [
            "实时阴影",
            "GPU 视口随相机移动更新遮挡，支持平行光、点光、聚光和面光。大屏精修已取消 210 万像素限制。CPU 回退时使用预览光，场景静止后计算简化投影。镜面、透射、完整材质节点和最终软阴影请用 F9 核对。"
          ]
        ]
      },
      {
        "id": "motion",
        "title": "核对骨架、控件与原动骨",
        "goal": "核对骨架权重、控件切换、骨骼动画与原动骨全开",
        "intro": "PCME 支持直接查改真实骨架、蒙皮权重、FK 与 IK 控件及骨骼曲线。新动作只写骨骼曲线，不做顶点动画，模型自带的全套原动骨和碰撞配置必须全程保持开启，依赖不全时停手留原件。",
        "steps": [
          [
            "核对绑定接口与整模权限",
            "按 K 进入绑定与动画工作台，确认运行实例支持绑定接口并匹配当前阶段权限。在 1 号骨架页核对真实骨名、父子层级和关节限位，改动骨架、控件或动作前须确认整模可写。"
          ],
          [
            "在锁列保护下查蒙皮权重",
            "切到 2 号蒙皮页，只在选区且未锁定顶点范围内查看权重热力图或试画权重。先锁定已调好骨骼的权重列，排查衣袖、肩腋和接缝处有没有误沾邻骨权重，避免破坏原绑定。"
          ],
          [
            "试摆控件并验证保姿切换",
            "切到 3 号控件页，试拖 FK 旋转轴、IK 末端目标和双节链极向手柄，实测正反解保姿切换的连续性。核对最终蒙皮表面和复位偏差，不能仅靠骨名或静态参数判定控件合格。"
          ],
          [
            "写骨骼曲线并保持原动骨全开",
            "切到 4 号动画页新建片段，只记录骨骼曲线，原始动作轨道只读且不做顶点动画。全程保持紫色原动骨全开，核对完整骨链、碰撞配置和急停回稳，缺原宿主依赖时保留原件并说明阻塞。"
          ],
          [
            "核对全链解算记录",
            "运行 pcme physics，核对各条动骨链、碰撞测试次数和实际接触，按 next 继续翻页。若任何一条未测试，单独记录原因。零次测试不能证明没有穿插。"
          ]
        ],
        "pass": "骨架层级、权重点与控件复位均无异常，新动作只写骨骼曲线，全套原动骨与碰撞配置全程运行正常。",
        "fail": "提示无法编辑骨架或动画先查是否整模可写、是否存在未应用修改器。遇原物理系统缺失或动骨报错立即停写，绝不关层降级。",
        "prompt": "请对当前打开的角色绑定副本做只读核查。先查绑定接口与当前权限，再核对骨名、层级、目标区权重、FK 与 IK 切换复位以及全套原动骨和碰撞配置。只读阶段照常完成检查，严禁关层减骨、做顶点动画或改动原配置。若未连上副本、缺绑定接口或原物理依赖缺失请停下留原件，交回结构、动骨与未测项清单。",
        "terms": [
          [
            "权重锁列",
            "冻结指定骨骼权重分布的保护开关，修画邻近骨骼蒙皮时可防止误改已有权重。"
          ],
          [
            "保姿切换",
            "在正向 FK 与反向 IK 间切换控制模式时保持骨链当前姿势连续不跳变的操作。"
          ],
          [
            "原动骨全开",
            "排查、播放和交付全程保留全部原始物理动骨与碰撞配置，不关层减骨也不转顶点动画。"
          ]
        ]
      },
      {
        "id": "recover",
        "title": "留好恢复点并重开交付件",
        "goal": "用恢复点防丢改、拆包对照版本并重开核验交付件",
        "intro": "长流程修改最怕异常退出、版本混淆和移交漏文件。善用自动恢复、手动恢复点和完整归档，可以在不覆盖原件的前提下随时回退或双版对照，并在收尾时重开交付副本做独立复核。",
        "steps": [
          [
            "开启自动恢复并手动留点",
            "按 Ctrl+Shift+S 打开工程与恢复面板，确认自动恢复已开启，大改动前按 Ctrl+Alt+S 主动留一个恢复点。按 Ctrl+Alt+Z 查看历史时间线，留意历史会随步数和内存上限滚动清理。"
          ],
          [
            "拆出独立副本做双版对照",
            "需要回看旧版本或比对改前后差异时，把恢复包或归档拆成独立工程再对照，不要直接覆盖正在编辑的文件。源文件变动或丢失时引擎会拦截直接恢复，先核对源摘要。"
          ],
          [
            "按需要打包归档或严格导出",
            "整包移交可编辑工程、历史、贴图和参考图时，按 Ctrl+Alt+P 生成 .pcmez 归档并查不可用依赖，需走 DAPS 交回另须留齐四件交回文件。导出 OBJ、glTF 或 FBX 时按 Ctrl+E 打开交换面板，按严格检查选项核查并另存原工程。"
          ],
          [
            "关闭重开交付件完成收尾",
            "关闭窗口后重开交付的 .pcme 副本复查摘要、贴图与历史重放，导出的交换文件则重开核对几何、贴图和格式读回，不要求导出文件自带工程历史。将自动复核、未测边界和人工签收分开记录。"
          ]
        ],
        "pass": "恢复点与归档可独立重开，交回四件与导出件核查无漏项，自动化复核与人工签收边界清楚。",
        "fail": "恢复被拒先核对原件摘要是否被改动或移位，改用拆成独立副本查看。导出遇降级警告先查交换面板的严格检查明细，留存原工程。",
        "prompt": "请帮我整理当前工作副本的恢复点、版本对照与交付复开清单。先核对修订号、自动恢复状态、最近恢复点和可回放历史，再分别核对工程归档、交换导出与 DAPS 交回四件配套文件及不可用依赖。不要覆盖原件、不要跳过交换面板的严格选项，也不要代签。原件摘要异常或配套文件缺失请停下说明，交回复开核对表。",
        "terms": [
          [
            "恢复点",
            "大改动前主动留存的独立状态记录，遇到意外退出或方向失误时可随时安全回退。"
          ],
          [
            "工程归档",
            "把模型副本、操作历史、内嵌贴图、参考图和标注整体打包的 .pcmez 文件，不代替交回四件输入。"
          ],
          [
            "重开复查",
            "关闭窗口后重新打开副本或导出文件，按各自格式核对完整性、历史或画面结果的收尾步骤。"
          ]
        ]
      }
    ],
    "faq": [
      [
        "用 DeepSeek Harness 调用 PCME 时报错或无法提交候选怎么办？",
        "先确认 DAPS 1.4.0 与 PCME 1.6.1 已同步更新，并核对总线 --actor dsh、SDK 的 actor 参数或 MCP 的 --client dsh 是否配对。仅总线与 SDK 省略标识会默认按 codex 归属，另一标识无法提交该候选，独立 handback 复测不传标识且能查出篡改，补齐标识后重读修订号再试算。"
      ],
      [
        "怎么防止 Agent 连错工程，或者读到我已经切走的老画面？",
        "不必关闭电脑里其他工作台实例，先确认 Agent 使用的 SDK 目录与目标工作台属于同一套安装，再跑一次只读 status。将 status 返回的工程、修订号、选区点数和单位，与工作台打开的副本、选区面板及状态栏点面数、单位和版本逐项核对，切工程或手动改选后重读状态。"
      ],
      [
        "把编辑后的副本发给同事或挪到别的目录后，无法看历史和交回复核怎么办？",
        "单拷 .pcme 只会带走模型本体。要做 DAPS 交回复核，必须把编辑前快照、编辑后 .pcme、同名 .pcme.history 和 .pcme.daps.json 四件一起保留，.pcmez 归档适合整包移交工作副本与贴图，不能代替这四件交回输入。"
      ],
      [
        "刚才试算还通过，准备提交时提示权限不足、人工接管或修订号过期怎么处理？",
        "切到暂停、人工接管、改选区、撤销、换阶段或改锁区都会让旧修订号和未提交候选立即失效。先在工作台确认当前控制模式、选区和锁区无误，再让 Agent 重新跑一次只读状态核对，基于最新修订号重新试算后再提交。"
      ],
      [
        "打开 PCME.exe 后里面是空的，安装包里带示例模型和角色生成参数库吗？",
        "不带。PCME 1.6.1 发行包默认打开为空工程，不包含样例模型、个人配置或角色生成参数库。先将你自己的模型原件保存为只读备份，再在工作台新建工程或导入模型并另存为工作副本即可练习。"
      ],
      [
        "连上 PCME 做局部查询后，对话上下文是不是就完全不占 token 了？",
        "真实网格、点面数组和共享页都留在本机，按需只读目标选区和少量邻环能减少等待时间与 token 消耗。同时，返回进对话的摘要、编号、检查结果和预览图依然会占用上下文，排查时按需分段查询即可。"
      ],
      [
        "PCME 是一个新的 DAPS Skill 吗，原来用 Blender 的项目必须切换吗？",
        "PCME 属于独立运行的本机三维编辑引擎与工作台，和已有 DAPS 技能配合工作，不需要按新 Skill 去装。原有 Blender 流程仍可继续单独使用，依赖原宿主自定义节点、物理或完整场景的工程也请保留原工程。"
      ],
      [
        "角色动画里原动骨报错或缺少物理配置时，能不能先关几条动骨或改成顶点动画？",
        "不能。绑定与动画流程要求全套原动骨全程开启并保留完整骨链和碰撞配置，新动画只写骨骼曲线，不做顶点动画。遇到原宿主插件、约束或物理配置缺失时，保留原件并停手记录阻塞，不要擅自关层降级。"
      ],
      [
        "为什么旋转时看不到投影？",
        "先悬停底栏 GPU 或 CPU 标记，查看当前后端与回退原因。普通 GPU 视口需开启视口阴影、工程阴影和灯的投影开关，投影物件须可见并勾选参与渲染。半透明分层等模式回退到 CPU，场景在静止时才会显示简化阴影。"
      ],
      [
        "怎样选择 AMD 或 NVIDIA 显卡？",
        "Windows x64 默认按高性能顺序选择支持 Direct3D 11 功能级别 11_0 的设备。关闭当前工作台后，可在交付目录运行 .\\PCME.exe --gpu=amd 或 .\\PCME.exe --gpu=nvidia，核对底栏实际设备。指定设备不可用时回退到 CPU。本版已在 AMD Radeon RX 7900 XTX 上实测，NVIDIA 尚未实机验证。"
      ]
    ]
  },
  "index": {
    "labels": {
      "reference": "角色设定集",
      "model": "角色建模",
      "character-start": "角色起步路线",
      "character-review": "角色造型复核",
      "hair-study": "发型结构研习",
      "hair-model": "逐束发型建模",
      "hair-review": "发束走线复核",
      "assess": "网格体评估",
      "base-register": "素体信息登记",
      "base-fit": "素体拟合",
      "base-identity": "素体脸型拟合",
      "base-stature": "素体体型拟合",
      "base-check": "素体拟合复核",
      "mesh": "通用建模",
      "shape-review": "形体轮廓复核",
      "topology-check": "拓扑连接检查",
      "topology-plan": "重拓扑规划",
      "topology-trial": "局部拓扑试片",
      "key-compare": "形态键对照",
      "pose-compare": "同姿改线对照",
      "mesh-check": "网格坏面检查",
      "mesh-fix": "网格局部修复",
      "diagnose": "UV 贴图诊断",
      "trial": "UV 局部试片",
      "unwrap": "UV 切缝展开",
      "paint": "纹理绘制烘焙",
      "repair": "贴图局部补绘",
      "verify": "贴图重开验证",
      "preview": "贴图现场预览",
      "dynamic-uv": "动态 UV 检查",
      "material-readback": "材质导出回读",
      "ta": "技术美术着色",
      "ta-check": "技术美术复核",
      "rig": "骨骼与蒙皮",
      "rig-check": "绑定权重复核",
      "rig-presets": "绑定平台预设",
      "controls": "角色控件搭建",
      "controls-check": "控件切换复核",
      "controls-route": "角色控件选型",
      "animate": "三维动作制作",
      "retarget": "动作重定向",
      "motion-check": "动作表现复核",
      "physics": "物理动骨调试",
      "physics-check": "物理动骨复核",
      "live2d": "二维角色制作",
      "live2d-layers": "二维分层组装",
      "live2d-rig": "二维网格绑定",
      "live2d-motion": "二维动作编排",
      "live2d-check": "二维运行核对",
      "project-scope": "项目深度评估",
      "delivery-review": "交付逐件复核",
      "face-study": "隔离面部研究",
      "pick": "精准选区核对"
    },
    "modes": {
      "read_only": "只读查询当前工程的几何、原面、UV、绑定或材质摘要并核对检查，不能发起试改或写入。",
      "candidate_only": "允许在当前阶段与授权选区内按最新修订号生成试改候选，通过引擎检查并经你确认后再提交副本与交回。",
      "selection_only": "仅调整选区，核对锁区并回传命中摘要，不修改网格几何，也不能直接切缝或提交改模。",
      "specialist_only": "该工序不经 PCME 原生接口执行，需回到对应 DAPS 专项和原宿主软件按既有流程完成。"
    },
    "lab": {
      "inspect": "切换仅可见与穿透视图，对比表层与被挡住内层的原面编号，体会为何先查遮挡再选区。",
      "tools": "把吸附枢轴定在杯底，先只读探测桌面朝上的目标原面编号，再按工程单位对齐贴合。",
      "trial": "在下方示意图中切换编辑前与试改后，对照杯底落点和受影响点范围，确认选区外零改动。",
      "handback": "双桌小店实测移动 308 点、选区外 0 点，生成 1 份回执且 6 项复测通过，案例文件不随包。"
    },
    "actor": "执行 PCME 总线子命令时，请在 pcme 后显式传入 --actor {actor}，试改与提交保持同一标识，不要给 plan 和 handback 追加该参数。",
    "offline": "本页只负责生成复制指令并展示已核验的本地案例记录，不会连接、读取或改动你的工程文件，实际读写权限以本机运行中的 PCME 宿主为准。",
    "connect": "装依赖在解压后的 PCME 根目录执行，接入命令切到总技能 daps 目录运行。两步须在同一 PowerShell 窗口依次完成，以沿用刚配好的 Python 与环境变量。"
  },
  "version": "1.4.0",
  "engine": "1.6.1",
  "procedures": {
    "reference": {
      "skill": "角色设定集",
      "stages": {
        "P01": "read_only",
        "P00": "read_only"
      }
    },
    "model": {
      "skill": "角色建模",
      "stages": {
        "P02": "candidate_only",
        "P00": "read_only",
        "P01": "read_only",
        "P03": "candidate_only",
        "P04": "candidate_only",
        "P05": "candidate_only",
        "P06": "candidate_only",
        "P07": "candidate_only",
        "P08": "candidate_only",
        "P09": "read_only",
        "P10": "read_only",
        "P11": "read_only",
        "P12": "read_only",
        "P13": "read_only",
        "P14": "read_only",
        "P15": "read_only"
      }
    },
    "character-start": {
      "skill": "角色建模",
      "stages": {
        "P01": "specialist_only",
        "P00": "specialist_only",
        "P02": "specialist_only",
        "P03": "specialist_only",
        "P04": "specialist_only"
      }
    },
    "character-review": {
      "skill": "角色建模",
      "stages": {
        "P02": "read_only",
        "P06": "read_only",
        "P01": "read_only",
        "P03": "read_only",
        "P04": "read_only",
        "P05": "read_only",
        "P07": "read_only",
        "P12": "read_only",
        "P15": "read_only"
      }
    },
    "hair-study": {
      "skill": "角色建模",
      "stages": {
        "P06": "read_only"
      }
    },
    "hair-model": {
      "skill": "角色建模",
      "stages": {
        "P06": "candidate_only"
      }
    },
    "hair-review": {
      "skill": "角色建模",
      "stages": {
        "P06": "read_only"
      }
    },
    "assess": {
      "skill": "网格体评估",
      "stages": {
        "P02": "read_only",
        "P08": "read_only",
        "P00": "read_only"
      }
    },
    "base-register": {
      "skill": "素体拟合",
      "stages": {
        "P04": "read_only",
        "P02": "read_only",
        "P00": "read_only",
        "P03": "read_only"
      }
    },
    "base-fit": {
      "skill": "素体拟合",
      "stages": {
        "P04": "specialist_only",
        "P02": "specialist_only",
        "P03": "specialist_only",
        "P05": "specialist_only",
        "P07": "specialist_only"
      }
    },
    "base-identity": {
      "skill": "素体拟合",
      "stages": {
        "P03": "specialist_only",
        "P01": "specialist_only"
      }
    },
    "base-stature": {
      "skill": "素体拟合",
      "stages": {
        "P04": "specialist_only",
        "P01": "specialist_only"
      }
    },
    "base-check": {
      "skill": "素体拟合",
      "stages": {
        "P04": "read_only",
        "P03": "read_only",
        "P05": "read_only",
        "P08": "read_only"
      }
    },
    "mesh": {
      "skill": "通用建模",
      "stages": {
        "P02": "candidate_only",
        "P03": "candidate_only",
        "P04": "candidate_only",
        "P05": "candidate_only",
        "P06": "candidate_only",
        "P07": "candidate_only",
        "P08": "candidate_only"
      }
    },
    "shape-review": {
      "skill": "通用建模",
      "stages": {
        "P02": "read_only",
        "P03": "read_only",
        "P04": "read_only",
        "P05": "read_only",
        "P06": "read_only",
        "P07": "read_only"
      }
    },
    "topology-check": {
      "skill": "拓扑优化",
      "stages": {
        "P08": "read_only",
        "P04": "read_only",
        "P12": "read_only"
      }
    },
    "topology-plan": {
      "skill": "拓扑优化",
      "stages": {
        "P08": "read_only",
        "P04": "read_only",
        "P03": "read_only",
        "P07": "read_only",
        "P14": "read_only"
      }
    },
    "topology-trial": {
      "skill": "拓扑优化",
      "stages": {
        "P08": "candidate_only",
        "P04": "candidate_only",
        "P07": "candidate_only",
        "P14": "read_only"
      }
    },
    "key-compare": {
      "skill": "拓扑优化",
      "stages": {
        "P12": "read_only",
        "P08": "read_only",
        "P14": "read_only"
      }
    },
    "pose-compare": {
      "skill": "拓扑优化",
      "stages": {
        "P11": "specialist_only",
        "P04": "specialist_only",
        "P08": "specialist_only",
        "P13": "specialist_only"
      }
    },
    "mesh-check": {
      "skill": "网格纠错",
      "stages": {
        "P08": "read_only",
        "P03": "read_only",
        "P04": "read_only",
        "P06": "read_only",
        "P07": "read_only"
      }
    },
    "mesh-fix": {
      "skill": "网格纠错",
      "stages": {
        "P08": "candidate_only",
        "P03": "candidate_only",
        "P04": "candidate_only",
        "P06": "candidate_only",
        "P07": "candidate_only"
      }
    },
    "diagnose": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "read_only",
        "P10": "read_only"
      }
    },
    "trial": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "specialist_only"
      }
    },
    "unwrap": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "candidate_only"
      }
    },
    "paint": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "read_only",
        "P10": "candidate_only"
      }
    },
    "repair": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "specialist_only",
        "P10": "specialist_only"
      }
    },
    "verify": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "read_only",
        "P14": "read_only"
      }
    },
    "preview": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "specialist_only",
        "P10": "specialist_only"
      }
    },
    "dynamic-uv": {
      "skill": "UV 与纹理",
      "stages": {
        "P09": "specialist_only",
        "P13": "specialist_only",
        "P08": "specialist_only",
        "P07": "specialist_only"
      }
    },
    "material-readback": {
      "skill": "UV 与纹理",
      "stages": {
        "P14": "read_only",
        "P09": "read_only",
        "P10": "read_only"
      }
    },
    "ta": {
      "skill": "技术美术",
      "stages": {
        "P10": "candidate_only",
        "P06": "read_only",
        "P09": "read_only"
      }
    },
    "ta-check": {
      "skill": "技术美术",
      "stages": {
        "P10": "read_only",
        "P14": "read_only"
      }
    },
    "rig": {
      "skill": "骨骼与蒙皮",
      "stages": {
        "P11": "candidate_only",
        "P12": "read_only",
        "P05": "read_only",
        "P04": "read_only"
      }
    },
    "rig-check": {
      "skill": "骨骼与蒙皮",
      "stages": {
        "P11": "read_only",
        "P04": "read_only",
        "P05": "read_only",
        "P07": "read_only",
        "P12": "read_only",
        "P13": "read_only",
        "P14": "read_only"
      }
    },
    "rig-presets": {
      "skill": "骨骼与蒙皮",
      "stages": {
        "P11": "specialist_only",
        "P14": "specialist_only"
      }
    },
    "controls": {
      "skill": "角色控件",
      "stages": {
        "P11": "candidate_only"
      }
    },
    "controls-check": {
      "skill": "角色控件",
      "stages": {
        "P11": "read_only"
      }
    },
    "controls-route": {
      "skill": "角色控件",
      "stages": {
        "P11": "specialist_only"
      }
    },
    "animate": {
      "skill": "三维动作",
      "stages": {
        "P13": "candidate_only",
        "P12": "read_only"
      }
    },
    "retarget": {
      "skill": "三维动作",
      "stages": {
        "P13": "specialist_only",
        "P11": "specialist_only",
        "P05": "specialist_only"
      }
    },
    "motion-check": {
      "skill": "三维动作",
      "stages": {
        "P13": "read_only",
        "P05": "read_only",
        "P11": "read_only",
        "P12": "read_only",
        "P14": "read_only",
        "P15": "read_only"
      }
    },
    "physics": {
      "skill": "物理调试",
      "stages": {
        "P13": "read_only",
        "P06": "read_only",
        "P07": "read_only"
      }
    },
    "physics-check": {
      "skill": "物理调试",
      "stages": {
        "P13": "read_only",
        "P06": "read_only",
        "P07": "read_only"
      }
    },
    "live2d": {
      "skill": "二维角色制作",
      "stages": {
        "": "specialist_only"
      }
    },
    "live2d-layers": {
      "skill": "二维角色制作",
      "stages": {
        "": "specialist_only"
      }
    },
    "live2d-rig": {
      "skill": "二维角色制作",
      "stages": {
        "": "specialist_only"
      }
    },
    "live2d-motion": {
      "skill": "二维角色制作",
      "stages": {
        "": "specialist_only"
      }
    },
    "live2d-check": {
      "skill": "二维角色制作",
      "stages": {
        "": "specialist_only"
      }
    },
    "project-scope": {
      "skill": "DAPS",
      "stages": {
        "P00": "specialist_only"
      }
    },
    "delivery-review": {
      "skill": "DAPS",
      "stages": {
        "P15": "specialist_only"
      }
    },
    "face-study": {
      "skill": "DAPS",
      "stages": {
        "P03": "specialist_only",
        "P12": "specialist_only"
      }
    },
    "pick": {
      "skill": "DAPS",
      "stages": {
        "P08": "selection_only",
        "P09": "selection_only"
      }
    }
  },
  "demo": {
    "face": 3360,
    "moved": 308,
    "outside": 0,
    "receipts": 1,
    "error_mm": 0.0,
    "checks": 6
  },
  "catalog": {
    "title": "九组基础工具速查",
    "intro": "下表列出 9 组工具的 71 项操作和 112 个参数字段，字段按组计数。选择动作可复制 SDK 只读查询。DAPS 总线只对允许的阶段开放精确变换、物件、网格与形态四组编辑试算。",
    "groups": {
      "select": {
        "title": "编辑选区",
        "tip": "只想框正面轮廓时关闭穿透，比如修袖口先框出外缘再扩选一圈，误选时可直接退回选区历史。",
        "fields": {
          "domain": "vertex|edge|face",
          "combine": "replace|add|subtract|intersect|toggle",
          "through": "bool",
          "cull": "bool",
          "path": "projection [[x,y],...] mm",
          "eye": "vec3 mm",
          "direction": "vec3",
          "up": "vec3",
          "focal": "0 ortho, >0 perspective mm",
          "items": "stable IDs or edge pairs",
          "steps": "1..64"
        },
        "actions": {
          "box": {
            "label": "矩形框选",
            "permission": "state",
            "fields": [
              "domain",
              "combine",
              "through",
              "cull",
              "path",
              "eye",
              "direction",
              "up",
              "focal"
            ],
            "required": [
              "path"
            ]
          },
          "lasso": {
            "label": "套索选取",
            "permission": "state",
            "fields": [
              "domain",
              "combine",
              "through",
              "cull",
              "path",
              "eye",
              "direction",
              "up",
              "focal"
            ],
            "required": [
              "path"
            ]
          },
          "items": {
            "label": "按编号选取",
            "permission": "state",
            "fields": [
              "domain",
              "combine",
              "items"
            ],
            "required": [
              "items"
            ]
          },
          "all": {
            "label": "全选允许范围",
            "permission": "state",
            "fields": [
              "domain"
            ]
          },
          "clear": {
            "label": "清空选区",
            "permission": "state",
            "fields": []
          },
          "invert": {
            "label": "反选",
            "permission": "state",
            "fields": [
              "domain"
            ]
          },
          "grow": {
            "label": "沿拓扑扩选",
            "permission": "state",
            "fields": [
              "domain",
              "steps"
            ]
          },
          "shrink": {
            "label": "沿拓扑缩选",
            "permission": "state",
            "fields": [
              "domain",
              "steps"
            ]
          },
          "back": {
            "label": "选区后退",
            "permission": "state",
            "fields": []
          },
          "forward": {
            "label": "选区前进",
            "permission": "state",
            "fields": []
          }
        }
      },
      "precision": {
        "title": "精确变换",
        "tip": "把杯底贴向桌面时优先选表面吸附配底部枢轴，局部微调再用平移或旋转并核对影响点数。",
        "fields": {
          "offset": "vec3 mm",
          "pivot": "center|base|top|cursor|vec3 mm",
          "cursor": "vec3 mm",
          "space": "world|local|normal",
          "basis": "3x3 axes",
          "radius": "falloff mm",
          "falloff": "smooth|linear|sharp|constant",
          "connected": "bool",
          "children": "bool",
          "target": "vec3 mm",
          "snap": "off|vertex|edge|face|grid",
          "step": "grid mm",
          "point": "vertex ID",
          "edge": "two IDs",
          "face": "face ID",
          "limit": "max snap distance mm",
          "axis": "x|y|z|vec3",
          "degrees": "angle",
          "scale": "number|vec3",
          "matrix": "3x3"
        },
        "actions": {
          "move": {
            "label": "精确平移",
            "permission": "edit",
            "fields": [
              "offset",
              "pivot",
              "cursor",
              "space",
              "basis",
              "radius",
              "falloff",
              "connected",
              "children",
              "target",
              "snap",
              "step",
              "point",
              "edge",
              "face",
              "limit"
            ]
          },
          "rotate": {
            "label": "精确旋转",
            "permission": "edit",
            "fields": [
              "offset",
              "pivot",
              "cursor",
              "space",
              "basis",
              "radius",
              "falloff",
              "connected",
              "children",
              "target",
              "snap",
              "step",
              "point",
              "edge",
              "face",
              "limit",
              "axis",
              "degrees"
            ],
            "required": [
              "degrees"
            ]
          },
          "scale": {
            "label": "精确缩放",
            "permission": "edit",
            "fields": [
              "offset",
              "pivot",
              "cursor",
              "space",
              "basis",
              "radius",
              "falloff",
              "connected",
              "children",
              "target",
              "snap",
              "step",
              "point",
              "edge",
              "face",
              "limit",
              "scale"
            ],
            "required": [
              "scale"
            ]
          },
          "matrix": {
            "label": "矩阵变换",
            "permission": "edit",
            "fields": [
              "offset",
              "pivot",
              "cursor",
              "space",
              "basis",
              "radius",
              "falloff",
              "connected",
              "children",
              "target",
              "snap",
              "step",
              "point",
              "edge",
              "face",
              "limit",
              "matrix"
            ],
            "required": [
              "matrix"
            ]
          },
          "snap": {
            "label": "吸附对齐",
            "permission": "edit",
            "fields": [
              "offset",
              "pivot",
              "cursor",
              "space",
              "basis",
              "radius",
              "falloff",
              "connected",
              "children",
              "target",
              "snap",
              "step",
              "point",
              "edge",
              "face",
              "limit"
            ]
          }
        }
      },
      "measure": {
        "title": "标尺、角度和标注",
        "tip": "改位置前先用吸附探测读出桌面目标原面和法线，或用两点测距记录杯底到台面的间隙。",
        "fields": {
          "points": "two or three vec3 mm",
          "ids": "stable vertex IDs",
          "label": "text",
          "index": "annotation ID",
          "start": "offset",
          "target": "vec3 mm",
          "snap": "vertex|edge|face|grid",
          "step": "grid mm",
          "point": "vertex ID",
          "edge": "two IDs",
          "face": "face ID",
          "limit": "max distance mm"
        },
        "actions": {
          "distance": {
            "label": "两点测距",
            "permission": "read",
            "fields": [
              "points",
              "ids"
            ],
            "one_of": [
              "points",
              "ids"
            ]
          },
          "angle": {
            "label": "三点测角",
            "permission": "read",
            "fields": [
              "points",
              "ids"
            ],
            "one_of": [
              "points",
              "ids"
            ]
          },
          "add": {
            "label": "添加标注",
            "permission": "state",
            "fields": [
              "points",
              "ids",
              "label"
            ],
            "one_of": [
              "points",
              "ids"
            ]
          },
          "remove": {
            "label": "移除单条标注",
            "permission": "state",
            "fields": [
              "index"
            ],
            "required": [
              "index"
            ]
          },
          "clear": {
            "label": "清空全部标注",
            "permission": "state",
            "fields": []
          },
          "list": {
            "label": "列出标注",
            "permission": "read",
            "fields": [
              "start"
            ]
          },
          "snap": {
            "label": "吸附探测",
            "permission": "read",
            "fields": [
              "target",
              "snap",
              "step",
              "point",
              "edge",
              "face",
              "limit"
            ],
            "required": [
              "target"
            ]
          }
        }
      },
      "project": {
        "title": "工程安全",
        "tip": "大改动前先留手动恢复点，需要对照旧版时用解包拆成独立工程，不要直接覆盖当前副本。",
        "fields": {
          "index": "history index",
          "seconds": "0 or 5..3600",
          "key": "recovery ID",
          "start": "offset",
          "file": "local filename"
        },
        "actions": {
          "status": {
            "label": "查工程状态",
            "permission": "read",
            "fields": []
          },
          "history": {
            "label": "查历史记录",
            "permission": "read",
            "fields": []
          },
          "goto": {
            "label": "跳转历史步骤",
            "permission": "state",
            "fields": [
              "index"
            ],
            "required": [
              "index"
            ]
          },
          "autosave": {
            "label": "设自动恢复间隔",
            "permission": "state",
            "fields": [
              "seconds"
            ],
            "required": [
              "seconds"
            ]
          },
          "checkpoint": {
            "label": "留手动恢复点",
            "permission": "file",
            "fields": []
          },
          "recover": {
            "label": "从恢复点恢复",
            "permission": "file",
            "fields": [
              "key"
            ],
            "required": [
              "key"
            ]
          },
          "list": {
            "label": "列恢复列表",
            "permission": "read",
            "fields": [
              "start"
            ]
          },
          "archive": {
            "label": "打包工程归档",
            "permission": "file",
            "fields": [
              "file"
            ]
          },
          "unpack": {
            "label": "解包归档副本",
            "permission": "file",
            "fields": [
              "file"
            ],
            "required": [
              "file"
            ]
          }
        }
      },
      "object": {
        "title": "管理物件",
        "tip": "长期引用杯子或配饰时先查对象树拿稳定编号，改链接实例的网格或 UV 前先转为独立物件。",
        "fields": {
          "start": "offset",
          "targets": "object IDs or names",
          "name": "new name",
          "collection": "path",
          "parent": "object ID",
          "offset": "vec3 mm",
          "visible": "bool",
          "selectable": "bool",
          "render": "bool",
          "scan": "bool",
          "combine": "replace|add|subtract|toggle"
        },
        "actions": {
          "tree": {
            "label": "查对象树",
            "permission": "read",
            "fields": [
              "start"
            ]
          },
          "rename": {
            "label": "重命名物件",
            "permission": "edit",
            "fields": [
              "targets",
              "name"
            ],
            "required": [
              "name"
            ]
          },
          "collection": {
            "label": "移入集合",
            "permission": "edit",
            "fields": [
              "targets",
              "collection"
            ],
            "required": [
              "collection"
            ]
          },
          "parent": {
            "label": "建立父级",
            "permission": "edit",
            "fields": [
              "targets",
              "parent"
            ],
            "required": [
              "parent"
            ]
          },
          "unparent": {
            "label": "解除父级",
            "permission": "edit",
            "fields": [
              "targets"
            ]
          },
          "duplicate": {
            "label": "独立复制",
            "permission": "edit",
            "fields": [
              "targets",
              "name",
              "offset"
            ]
          },
          "instance": {
            "label": "创建链接实例",
            "permission": "edit",
            "fields": [
              "targets",
              "name",
              "offset"
            ]
          },
          "unique": {
            "label": "实例转独立",
            "permission": "edit",
            "fields": [
              "targets"
            ]
          },
          "join": {
            "label": "合并静态物件",
            "permission": "edit",
            "fields": [
              "targets",
              "name"
            ]
          },
          "split": {
            "label": "分离选中面",
            "permission": "edit",
            "fields": [
              "targets",
              "name"
            ]
          },
          "visibility": {
            "label": "切物件可见性",
            "permission": "state",
            "fields": [
              "targets",
              "visible",
              "selectable",
              "render",
              "scan"
            ],
            "required": [
              "targets"
            ],
            "one_of": [
              "visible",
              "selectable",
              "render",
              "scan"
            ]
          },
          "select": {
            "label": "选中物件",
            "permission": "state",
            "fields": [
              "targets",
              "combine"
            ],
            "required": [
              "targets"
            ]
          }
        }
      },
      "mesh": {
        "title": "网格维护",
        "tip": "合并重合顶点前先用只读网格检查或合并预览核对影响点数，并保持接缝和属性保护开启。",
        "fields": {
          "distance": "positive mm",
          "protect_seams": "bool",
          "preview_only": "bool",
          "outward": "bool",
          "angle": "0..180 degrees",
          "normal": "vec3"
        },
        "actions": {
          "audit": {
            "label": "只读网格检查",
            "permission": "read",
            "fields": [
              "distance",
              "protect_seams",
              "preview_only"
            ]
          },
          "flip": {
            "label": "翻转面朝向",
            "permission": "edit",
            "fields": []
          },
          "recalc": {
            "label": "重算法线朝向",
            "permission": "edit",
            "fields": [
              "outward"
            ]
          },
          "hard": {
            "label": "设置硬边",
            "permission": "edit",
            "fields": [
              "angle"
            ]
          },
          "soft": {
            "label": "设置软边",
            "permission": "edit",
            "fields": []
          },
          "split_normals": {
            "label": "写分裂法线",
            "permission": "edit",
            "fields": [
              "normal"
            ],
            "required": [
              "normal"
            ]
          },
          "reset_normals": {
            "label": "重置分裂法线",
            "permission": "edit",
            "fields": []
          },
          "merge_distance": {
            "label": "按距离合并",
            "permission": "edit",
            "fields": [
              "distance",
              "protect_seams",
              "preview_only"
            ]
          }
        }
      },
      "shape": {
        "title": "形态键与捏人",
        "tip": "试调表情或体型先用预览对照原形，非人形部件例如尾段或衣片生成调整组时优先选局部范围。",
        "fields": {
          "start": "offset",
          "values": "name to value",
          "blend": "bool",
          "zero": "bool",
          "scope": "selection|all",
          "name": "new key",
          "offset": "vec3 mm",
          "profile": "SFW|NSFW",
          "domain": "face|body|local",
          "front": "axis",
          "up": "axis"
        },
        "actions": {
          "list": {
            "label": "列形态键",
            "permission": "read",
            "fields": [
              "start"
            ]
          },
          "preview": {
            "label": "预览形态混合",
            "permission": "state",
            "fields": [
              "values",
              "blend",
              "zero"
            ]
          },
          "reset": {
            "label": "复位形态预览",
            "permission": "state",
            "fields": []
          },
          "defaults": {
            "label": "存为默认形态",
            "permission": "edit",
            "fields": [
              "values",
              "blend",
              "zero",
              "scope"
            ]
          },
          "create": {
            "label": "新建形态键",
            "permission": "edit",
            "fields": [
              "values",
              "name",
              "offset",
              "profile",
              "domain",
              "blend",
              "zero"
            ],
            "one_of": [
              "offset",
              "values"
            ]
          },
          "convert": {
            "label": "生成形态组",
            "permission": "edit",
            "fields": [
              "domain",
              "scope",
              "profile",
              "front",
              "up"
            ],
            "required": [
              "domain"
            ]
          }
        }
      },
      "exchange": {
        "title": "交换格式",
        "tip": "导给外部软件前先查支持格式，导出 FBX 或 glTF 时勾选严格检查，遇降级告警先留原工程。",
        "fields": {
          "file": "filename within store",
          "unit": "mm|cm|m",
          "name": "output base name",
          "format": "obj|fbx|glb|gltf",
          "surface": "base|evaluated",
          "selection": "bool",
          "strict": "bool"
        },
        "actions": {
          "formats": {
            "label": "查支持格式",
            "permission": "read",
            "fields": []
          },
          "import": {
            "label": "导入模型文件",
            "permission": "file",
            "fields": [
              "file",
              "unit",
              "name"
            ],
            "required": [
              "file"
            ]
          },
          "export": {
            "label": "导出交换文件",
            "permission": "file",
            "fields": [
              "format",
              "file",
              "name",
              "unit",
              "surface",
              "selection",
              "strict"
            ],
            "one_of": [
              "format",
              "file"
            ]
          }
        }
      },
      "workspace": {
        "title": "视口和偏好",
        "tip": "做正侧对位时可用参考图并切四视图，查快捷键或命令列表均为只读，不会改动模型数据。",
        "fields": {
          "perspective": "bool",
          "quad": "bool",
          "fov": "degrees",
          "cull": "bool",
          "orientation": "bool",
          "view": "0..4",
          "snap": "off|vertex|edge|face|grid",
          "step": "mm",
          "space": "world|local|normal",
          "pivot": "center|cursor|base|top",
          "cursor": "vec3 mm",
          "radius": "mm",
          "falloff": "smooth|linear|sharp|constant",
          "connected": "bool",
          "left": "bool",
          "right": "bool",
          "left_width": "pixels",
          "right_width": "pixels",
          "page": "index",
          "name": "layout",
          "filter": "text",
          "start": "offset",
          "key": "shortcut",
          "command": "ID",
          "file": "image name",
          "axis": "front|side|top",
          "scale": "reference scale",
          "offset": "vec3 mm",
          "opacity": "0..100 percent"
        },
        "actions": {
          "state": {
            "label": "查视口状态",
            "permission": "read",
            "fields": []
          },
          "set": {
            "label": "调视口选项",
            "permission": "state",
            "fields": [
              "perspective",
              "quad",
              "fov",
              "cull",
              "orientation",
              "view",
              "snap",
              "step",
              "space",
              "pivot",
              "cursor",
              "radius",
              "falloff",
              "connected"
            ],
            "one_of": [
              "perspective",
              "quad",
              "fov",
              "cull",
              "orientation",
              "view",
              "snap",
              "step",
              "space",
              "pivot",
              "cursor",
              "radius",
              "falloff",
              "connected"
            ]
          },
          "layout": {
            "label": "调面板布局",
            "permission": "state",
            "fields": [
              "left",
              "right",
              "left_width",
              "right_width",
              "page"
            ]
          },
          "save_layout": {
            "label": "保存布局",
            "permission": "state",
            "fields": [
              "name",
              "left",
              "right",
              "left_width",
              "right_width",
              "page"
            ]
          },
          "restore_layout": {
            "label": "恢复布局",
            "permission": "state",
            "fields": [
              "name"
            ]
          },
          "keymap": {
            "label": "查快捷键表",
            "permission": "read",
            "fields": [
              "filter",
              "start"
            ]
          },
          "bind": {
            "label": "绑定快捷键",
            "permission": "state",
            "fields": [
              "key",
              "command"
            ],
            "required": [
              "command",
              "key"
            ]
          },
          "reset_keys": {
            "label": "恢复默认键位",
            "permission": "state",
            "fields": []
          },
          "commands": {
            "label": "查命令目录",
            "permission": "read",
            "fields": [
              "filter",
              "start"
            ]
          },
          "reference": {
            "label": "挂视口参考图",
            "permission": "state",
            "fields": [
              "file",
              "axis",
              "scale",
              "offset",
              "opacity"
            ]
          },
          "clear_reference": {
            "label": "清除参考图",
            "permission": "state",
            "fields": []
          }
        }
      }
    }
  }
};
