"""Map common English art terms to the existing symptom rules without a second route table."""
import re
import unicodedata

# Keep artist terms in one place. Task ownership, priorities and exclusions stay in library-routes.json.
_TERMS = {
    '自然重力': r'(?:constant |natural |world )gravity|gravity (?:presets?|reference)',
    '动骨回写': r'(?:simulated |dynamic )?bone (?:feedback|write[ -]?back)',
    '支撑窗': r'(?:foot )?(?:support|stance|plant) (?:windows?|intervals?)',
    '挥手': r'hand[ -]?(?:wave|waving)|wav(?:e|ing) (?:her |his |their |a |the )?hands?|wav(?:e|ing) (?:gesture|animation)',
    '手指动作': r'finger (?:animation|motion|poses?)',
    '动骨': r'(?:dynamic|spring|phys)[ -]?bones?|bone dynamics',
    '关闭物理': r'(?:with )?physics (?:off|disabled)|without physics|(?:disable|turn off) physics',
    '物理': r'physics|physically simulated',
    '布料模拟': r'(?:cloth|fabric) (?:sim(?:ulation)?s?|physics|dynamics)', '布料': r'cloth|fabric',
    '刚体关节': r'rigid[ -]?body (?:joints?|constraints?)', '刚体模拟': r'rigid[ -]?body (?:physics|dynamics|simulations?)',
    '刚体': r'rigid[ -]?bod(?:y|ies)', '阻尼': r'damping|dampening', '刚度': r'stiffness',
    '碰撞体': r'colliders?', '碰撞': r'collisions?', '抖动': r'jitter(?:s|ing)?',
    '挂件': r'pendants?|earrings?|accessor(?:y|ies)|ornaments?', '配饰': r'jewelry|jewellery',
    '衣服': r'clothes|clothing|outfits?|garments?|jackets?', '袖摆': r'hems?',
    '已有设定': r'(?:existing|complete|supplied) (?:character )?(?:reference |design )?(?:set|sheets?)',
    '整理': r'organize|organise|sort|use as is', '设定集': r'(?:character )?reference sets?',
    '双人': r'two[ -]characters?', '双手': r'two[ -]handed|both hands',
    '交接': r'hand[ -]?over|pass(?:ing)? (?=(?:the |a )?(?:long[ -]handled )?(?:prop|weapon))',
    '道具': r'props?|objects?', '椅子': r'chairs?|stools?', '家具': r'furniture|cabinets?|tables?|desks?|bookshelves|bookshelf|shelves|shelf|bookcases?',
    '硬表面': r'hard[ -]surface', '机械': r'mechanical|gears?', '场景道具': r'environment assets?|buildings?',
    '通用建模': r'general modell?ing', '角色建模': r'character modell?ing|(?:build|model|create) (?:a |the )?character(?! (?:reference|design|sheet|turnaround|control|picker|rig))',
    '建模': r'modell?ing|model|build|sculpt', '网格': r'mesh(?:es)?', '身体': r'bod(?:y|ies)',
    '只有想法': r'(?:only |just )?(?:an? )?idea|text only',
    '无图': r'(?:no|without) (?:any )?(?:artwork|images?|pictures?|references?)',
    '无资产': r'(?:no|without) (?:an? |any )?(?:base mesh|models?|assets?)|from scratch',
    '零基础': r'beginner|new to (?:blender|modeling|modelling)',
    '一张立绘': r'(?:one|a single|single|an?) (?:front |character |concept )?(?:illustration|drawing|image|sketch|picture)',
    '立绘': r'illustrations?|concept art|character art',
    '设定图设计': r'(?:character |model )?(?:reference |design )sheets?|turnarounds?',
    '三视图': r'(?:three|3)[ -]views?|front,? side (?:and )?back',
    '绘制': r'draw|generate|create|make',
    '相机': r'cameras?', '透视': r'perspective', '对齐': r'align(?:ment)?',
    '预算': r'budgets?', '面数预算': r'(?:mesh|polygon|triangle) budget',
    '立项': r'project (?:brief|scope)|scope a project',
    '进度面板': r'project board', '查进度': r'(?:project |check )?progress|project status',
    '交付': r'delivery|handoff', '复开': r're[ -]?open(?:ing)?',
    '生成模型': r'(?:ai[ -])?generated (?:character|model|mesh)|scanned model',
    '值得修': r'worth (?:fixing|repairing|keeping|saving)|can (?:we|i) salvage|worth it',
    '网格质量': r'mesh quality|quality of (?:the |my |this |a )?mesh',
    '评估': r'assess(?:ment|ing)?|evaluat(?:e|ing|ion)', '修复成本': r'repair cost',
    '只读': r'read[ -]?only|no edits?|without (?:editing|changing|modifying)',
    '素体': r'base[ -]?(?:mesh|body)|body template',
    '拟合': r'fit(?:ting)?|adapt|match', '复用': r'reuse', '身高': r'height|stature',
    '登记': r'register', '头模': r'head (?:model|mesh)|existing head', '脸型': r'face shape|facial features',
    '面捕': r'(?:face|facial) (?:capture|mocap|tracking)', '直播': r'live[ -]?stream(?:ing)?|stream (?=blinks?|visemes?|lip[ -]?sync)',
    '通道映射': r'(?:channel |facial )?mapping',
    '脸': r'face', '脸部阴影': r'facial shadows?', '嘴巴': r'mouth', '眼睑': r'eyelids?', '眨眼': r'blink(?:s|ing)?',
    '眉毛': r'brows?|eyebrows?', '表情': r'expressions?', '嘴型': r'visemes?|lip[ -]?sync',
    '形态键': r'shape[ -]?keys?|blend[ -]?shapes?', '点序': r'vertex order',
    '灰模': r'clay (?:model|render)|block[ -]?out', '剪影': r'silhouettes?',
    '发束': r'(?:hair )?(?:strands?|locks?(?: of hair)?|clumps?)', '发片': r'hair cards?',
    '发型': r'hair[ -]?style', '头发': r'hair', '耳后': r'behind (?:the |an? )?ears?',
    '耳前': r'in front of (?:the |an? )?ears?', '马尾': r'ponytails?', '刘海': r'bangs|fringe',
    '改错': r'(?:the )?wrong|incorrectly|edited by mistake', '共用': r'shared|sharing',
    '挤出': r'extru(?:de|ding|sion)', '桥接': r'bridg(?:e|ing)', '滑边': r'edge slide',
    '拓扑': r'topology', '重拓扑': r'retopo(?:log(?:y|i[sz](?:e|ing)))?',
    '全身': r'(?:full|whole|entire)[ -](?:body|character)', '重点': r'focus(?:ing)? on|prioriti[sz](?:e|ing)',
    '重铺底模': r'rebuild\b(?=[^,;.!?]*\b(?:on|from|over) (?:a |the |this )?high[ -]?(?:poly|res|resolution)\b)',
    '保留片': r'(?:retained|preserved|kept) (?:patch(?:es)?|regions?)',
    '重铺片': r'(?:rebuilt|retopologized|retopologised|remeshed) (?:patch(?:es)?|regions?)',
    '连续皮面': r'continuous skin', '未焊接': r'unwelded|not welded', '焊接': r'weld(?:s|ed|ing)?',
    '共点共边': r'share (?:the same )?vertices and edges', '线距': r'(?:edge|loop) spacing', '布线密度': r'(?:edge|loop|mesh) density',
    '臀部': r'buttocks?|glutes?|gluteal', '会阴': r'perineum|perineal', '胸部': r'chest', '腋下': r'armpits?|underarms?',
    '肘部': r'elbows?', '膝盖': r'knees?', '关节': r'joints?', '手指': r'fingers?(?! (?:sliders?|controls?|masters?|grip|curl))',
    '棱角': r'angular|blocky|faceted|sharp (?:corners?|angles?)|kinks?',
    '增线': r'add(?:ing)? (?:a |more |extra )?(?:(?:support|edge) )?loops?',
    '保留': r'preserv(?:e|ing)|retain(?:ing)?|keep(?= (?:all |the |my )?(?:shape[ -]?keys?|blend[ -]?shapes?|weights?)\b)', '布线': r'edge flow|edge loops?',
    '三角面': r'triangles?|tris', '四边面': r'quads?', '检查': r'check|inspect|audit',
    '退化面': r'degenerate faces?', '坏面': r'bad faces?|broken faces?', '非流形': r'non[ -]?manifold',
    '自交': r'self[ -]?intersections?', '重叠点': r'duplicate vert(?:ex|ices)',
    '开口': r'opening|open (?:edge|border)s?', '高亮': r'highlight|locate',
    '贴图': r'textures?', '纹理': r'texture maps?', '花纹': r'patterns?|prints?|stripes?',
    '接缝': r'seams?', '展开': r'unwrap(?:ping)?', '衣领': r'collars?|necklines?',
    '拉伸': r'stretch(?:es|ed|ing)?|distort(?:ed|ion|s|ing)?',
    '抬手': r'(?:rais(?:e|es|ed|ing)|lift(?:s|ed|ing)?) (?:my |an? |the |her |his |both )?(?:(?:left|right) )?(?:arms?|hands?)|arm raise',
    '肩膀': r'shoulders?', '袖口': r'cuffs?', '袖子': r'sleeves?', '裙摆': r'skirts?', '披风': r'capes?',
    '阴影': r'shadows?', '试光': r'lighting tests?|test (?:the )?lights?',
    '着色': r'shading|shaders?', '灯光': r'lighting', '逆光': r'backlight(?:ing)?',
    '技术美术': r'technical art', '材质': r'materials?', '渲染': r'render(?:ing|s)?',
    '透明排序': r'(?:alpha|transparency) sort(?:ing)?', '黑斑': r'black (?:patches|spots?)',
    '对比': r'compar(?:e|ing|ison)|differences? between', '权重': r'(?:skin )?weights?|weight painting',
    '绑定方案选型': r'(?:which|what) (?:rigging (?:system|tool|workflow)|rig builder|control rig|rig control setup|picker)|(?:control|rigging|rig) (?:route|roadmap|workflow)(?: (?:map|guide))?',
    '选型': r'should (?:i|we) (?:use|pick|choose)|how (?:do (?:i|we)|to) choose|which (?:is|one|tool) (?:is )?(?:right|better|best)|which (?:system|one|tool) should (?:i|we) use|used for|(?:what (?:is|are)|how (?:does|do)|how (?:do (?:i|we)|to) use) (?=(?:a |an )?(?:rigify|autorigpro|mgear|advanced ?skeleton|humanik|3dsmaxcat|biped|arkit|facs|metahuman|control rig|character picker|full body ik|spline ik)\b)',
    '怎么接': r'how (?:do (?:i|we)|to|can (?:i|we)) (?:connect|link|wire|integrate|map|remap|hook up)',
    '怎么选中': r'how (?:do (?:i|we)|to|can (?:i|we)) select',
    '选不到': r"(?:can(?:not|['’]t)|unable to) (?:select|pick)",
    '不动': r"(?:won['’]t|will not|doesn['’]t|does not|don['’]t|do not) move",
    '选控面板': r'(?:anim(?:ation)? |rig |character |control |pose )pickers?|pickers?(?= (?:for |on )?(?:the |my )?(?:rig|character|bones|hands|fingers|controls))',
    '手指总控': r'(?:finger|hand) (?:master|curl|grip) (?:control|slider)s?|finger sliders?',
    '眼神目标': r'(?:gaze|look[- ]at) (?:target|control)s?',
    '角色控件': r'(?:character|rig|armature|facial|hand|foot|finger|eye|limb|arm|leg|ik|fk|pose|master|offset)[ -]control(?:ler)?s?|control (?:rigs?|bones?|widgets?)',
    '表情滑杆': r'(?:facial|expression|blink|jaw|mouth|eyelid) sliders?',
    '控件': r'controllers?|controls', '极向': r'poles?(?: (?:targets?|vectors?|angles?))?',
    'ikfk': r'(?:ik[ /-]+(?:to[ -]+)?fk|fk[ /-]+(?:to[ -]+)?ik)',
    '空间切换': r'(?:space|parent) switch(?:es|ing)?|switch(?:ing)? (?:parent )?spaces?',
    '试动': r'test(?:ing)?|probe|exercise', '跳变': r'jump(?:s|ed|ing)?|(?:pop|flip)(?:s|ped|ping)?',
    '失灵': r'unresponsive|not responding|does not respond|stuck|broken(?= (?:controls?|(?:finger|facial) sliders?|(?:control |rig )?pickers?))',
    '原绑定': r'(?:original|source|author[’\x27]s) rigs?',
    '独立重绑': r'independent(?:ly)? (?:re[- ]?bind(?:ing)?|re[- ]?rig(?:ging)?|rigs?)|re[- ]?(?:bind|rig) (?:this|my|the|a) (?:character|avatar|model|mesh)',
    '重绑': r're[- ]?(?:bind(?:ing)?|rig(?:ging)?)',
    '复核': r'review(?= [^,;.!?]*\b(?:original rig|re[- ]?bind|re[- ]?rig|skin weights?|skinning)\b)',
    '骨架预设': r'rig presets?', '骨架': r'skeletons?|rigs?|rigging', '蒙皮': r'skinning',
    '关键帧': r'key[ -]?fram(?:e|es|ing)', '做动画': r'animate(?= [^,;.!?]*\b(?:hand[ -]?off|hand[ -]?over)\b)', '动作': r'animation|motion|action',
    '脚滑': r'sliding (?:foot|feet)|(?:foot|feet) (?:slid(?:es?|ing)|slip(?:s|ping)?|drifts?)',
    '分层': r'layer(?:s|ing)?', '蒙版': r'masks?', '参数': r'parameters?',
    '绑定': r'bind(?:ing)?', '静态参考': r'static reference(?:s| sheets?)?',
    '急停': r'sudden stops?|stops? (?:suddenly|abruptly)|hard stop',
    '穿模': r'clip(?:s|ping)? (?:through|into)|intersect(?:s|ing)?', '甩': r'swing(?:s|ing)?',
    '静置时': r'at rest|while static', '转身': r'turn(?:s|ing)?',
    '重定向': r'retarget(?:ing|ed)?', '导出': r'export(?:s|ed|ing)?',
    '回读': r're[ -]?import(?:ed|ing)?', '不见了': r'missing|disappear(?:s|ed)?',
}
_WORDS = re.compile(r'\b(?:' + '|'.join(f'(?P<t{i}>{v})' for i, v in enumerate(_TERMS.values())) + r')\b')
_KEYS = tuple(_TERMS)
_PROTECTED = re.compile(r"^(?:please )?(?:do not|don['’]t|never|avoid) (?:edit|touch|change|alter|modify|re[- ]?bind(?:ing)?|re[- ]?rig(?:ging)?)\b"
                        r"|^(?:please )?(?:protect|preserve)\b|^(?:please )?keep .* (?:intact|unchanged)$")


def control_names(text):
    """Expand whole tool names before removing spaces or translating 'rig' in Auto-Rig Pro."""
    text = unicodedata.normalize('NFKC', text)
    text = re.sub(r'(?<![a-z0-9_])(?:arp|auto[ -]?rig[ -]?pro)(?![a-z0-9_])', 'AutoRigPro', text, flags=re.I)
    # In ordinary English, "cat" may be the subject of the art request.
    context = re.search(r'[\u3400-\u9fff]|\b(?:3ds\s*max|biped|catmotion|catrig)\b', text, re.I)
    return re.sub(r'(?<![A-Za-z0-9_])(?:(?i:3ds\s*max\s*))?CAT(?![A-Za-z0-9_])',
                  '3dsMaxCAT', text, flags=re.I if context else 0)


def symptom(text):
    """Translate for matching only. Preserve original input for IDs, literal searches and user files."""
    text = unicodedata.normalize('NFKC', text).casefold()
    parts = re.split(r'[,，。!！?？;\n]|\bbut\b|(?<!\w)\.|\.(?!\w)', text)
    return ','.join(_WORDS.sub(lambda m: _KEYS[m.lastindex - 1], part)
                    for part in parts if not _PROTECTED.search(part.strip()))
