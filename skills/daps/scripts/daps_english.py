"""Map common English art terms to the existing symptom rules without a second route table."""
import re
import unicodedata

# Keep artist terms in one place. Task ownership, priorities and exclusions stay in library-routes.json.
_TERMS = {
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
    '道具': r'props?|objects?', '椅子': r'chairs?|stools?', '家具': r'furniture|cabinets?|tables?|desks?|bookshelves|bookshelf|shelves|shelf|bookcases?',
    '硬表面': r'hard[ -]surface', '机械': r'mechanical|gears?', '场景道具': r'environment assets?|buildings?',
    '通用建模': r'general modell?ing', '角色建模': r'character modell?ing|(?:build|model|create) (?:a |the )?character(?! (?:reference|design|sheet|turnaround))',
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
    '评估': r'assess(?:ment)?|evaluate', '修复成本': r'repair cost',
    '素体': r'base[ -]?(?:mesh|body)|body template',
    '拟合': r'fit(?:ting)?|adapt|match', '复用': r'reuse', '身高': r'height|stature',
    '登记': r'register', '头模': r'head (?:model|mesh)|existing head', '脸型': r'face shape|facial features',
    '脸': r'face', '脸部阴影': r'facial shadows?', '嘴巴': r'mouth', '眼睑': r'eyelids?', '眨眼': r'blink(?:s|ing)?',
    '眉毛': r'brows?|eyebrows?', '表情': r'expressions?', '嘴型': r'visemes?|lip[ -]?sync',
    '形态键': r'shape[ -]?keys?|blend[ -]?shapes?', '点序': r'vertex order',
    '灰模': r'clay (?:model|render)|block[ -]?out', '剪影': r'silhouettes?',
    '发束': r'(?:hair )?(?:strands?|locks?(?: of hair)?|clumps?)', '发片': r'hair cards?',
    '发型': r'hair[ -]?style', '头发': r'hair', '耳后': r'behind (?:the |an? )?ears?',
    '耳前': r'in front of (?:the |an? )?ears?', '马尾': r'ponytails?', '刘海': r'bangs|fringe',
    '改错': r'(?:the )?wrong|incorrectly|edited by mistake', '共用': r'shared|sharing',
    '挤出': r'extru(?:de|ding|sion)', '桥接': r'bridg(?:e|ing)', '滑边': r'edge slide',
    '拓扑': r'topology', '重拓扑': r'retopolog(?:y|ize|ise)', '布线': r'edge flow|edge loops?',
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
    '对比': r'compar(?:e|ison)', '权重': r'(?:skin )?weights?|weight painting',
    '骨架预设': r'rig presets?', '骨架': r'skeletons?|rigs?|rigging', '蒙皮': r'skinning',
    '关键帧': r'key[ -]?fram(?:e|es|ing)', '动作': r'animation|motion|action',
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
_PROTECTED = re.compile(r"^(?:please )?(?:do not|don['’]t|never|avoid) (?:edit|touch|change|alter|modify)\b"
                        r"|^(?:please )?(?:protect|preserve)\b|^(?:please )?keep .* (?:intact|unchanged)$")


def symptom(text):
    """Translate for matching only. Preserve original input for IDs, literal searches and user files."""
    text = unicodedata.normalize('NFKC', text).casefold()
    parts = re.split(r'[,，。!！?？;\n]|\bbut\b|(?<!\w)\.|\.(?!\w)', text)
    return ','.join(_WORDS.sub(lambda m: _KEYS[m.lastindex - 1], part)
                    for part in parts if not _PROTECTED.search(part.strip()))
