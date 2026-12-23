"""Bilingual Skill names for a single set of installed folders and task owners."""
import re
import unicodedata

# Folder, English name, Chinese name, default task, optional aliases.
SKILLS = (
    ('daps', 'DAPS', '数字艺术生产管线', 'project-scope', 'DAPS 总技能', '总技能', 'Digital Art Production Pipelines'),
    ('character-reference', 'Character Reference Sheets', '角色设定集', 'reference', '角色设定图', 'Character Reference', 'Character Reference Set'),
    ('character-modeling', 'Character Modeling', '角色建模', 'model', '角色特化建模', 'Character Modelling'),
    ('daps-mesh-assessment', 'Mesh Assessment', '网格体评估', 'assess', '模型评估', '网格评估', 'Model Assessment'),
    ('daps-base-mesh-fitting', 'Base Mesh Fitting', '素体拟合', 'base-fit', '标准素体拟合'),
    ('daps-general-modeling', 'General Modeling', '通用建模', 'mesh', '手工建模', '通用建模兜底', 'General Modelling', 'Manual Modeling'),
    ('daps-topology-optimization', 'Retopology', '拓扑优化', 'topology-plan', '重拓扑', '拓扑', 'Topology', 'Topology Optimization'),
    ('daps-mesh-repair', 'Mesh Repair', '网格纠错', 'mesh-check', '网格修复', '网格纠错与高亮'),
    ('daps-uv-texture', 'UV & Textures', 'UV 与纹理', 'unwrap', 'UV与贴图', 'UV 拆分与纹理补全', 'UV and Textures', 'UVs and Textures', 'UV', '纹理贴图'),
    ('daps-technical-art', 'Technical Art', '技术美术', 'ta', 'TA', 'TA 技术美术'),
    ('daps-rigging', 'Rigging & Skinning', '骨骼与蒙皮', 'rig', '绑定', 'Rigging', 'Rigging and Skinning', '骨骼绑定'),
    ('daps-animation', '3D Animation', '三维动作', 'animate', '三维角色动作', '三维动画', '3D 动作'),
    ('daps-physics-tuning', 'Physics Tuning', '物理调试', 'physics', '动骨调试', '物理调校', 'Physics Debugging', 'Physics'),
    ('daps-live2d', 'Live2D', '二维角色制作', 'live2d', 'Live2D 角色制作', '二维角色', '二维皮套', '二维角色制作与返修'),
)
# Preserve saved project identifiers and old command lines without registering extra Skills.
FORMER = {
    "daps-model-assessment": "daps-mesh-assessment",
    "daps-manual-modeling": "daps-general-modeling",
    "daps-secondary-motion": "daps-physics-tuning"
}
TASK_ALIASES = {'secondary': 'physics', 'secondary-check': 'physics-check'}


def key(name):
    return re.sub(r'[\s·]+', '', unicodedata.normalize('NFKC', name).strip().casefold().removeprefix('$'))


LABELS = {sid: en+' · '+zh for sid, en, zh, *_ in SKILLS}
DEFAULT = {sid: task for sid, en, zh, task, *_ in SKILLS}
_ALIASES = dict(FORMER)
for sid, en, zh, task, *others in SKILLS:
    for label in (sid, en, zh, LABELS[sid], *others):
        if _ALIASES.setdefault(key(label), sid) != sid:
            raise ValueError('Duplicate Skill name '+label)


def owner(name):
    return _ALIASES.get(key(name), name)


def task_name(value):
    return TASK_ALIASES.get(value, DEFAULT.get(owner(value), value))


def call(text):
    """Match explicit names only. Mentions inside a free-form question stay contextual."""
    raw = unicodedata.normalize('NFKC', text).strip()
    text = re.sub(r'^\$daps(?:\s+|[:,]\s*)', '', raw, flags=re.I)
    request = re.sub(r'^(?:请)?(?:使用|调用|用|切换到|use\s+)\s*', '', text, flags=re.I)
    explicit = raw != request or request.startswith('$')
    if key(request) in _ALIASES:
        return owner(request), ''
    for hit in reversed(list(re.finditer(r'\s+|[:,]+\s*', request))):
        head = request[:hit.start()]
        if key(head) in _ALIASES and (explicit or hit.group().strip() or re.search(r'[\u4e00-\u9fff]',head)):
            return owner(head), request[hit.end():].strip()
    if explicit:
        clean = request.removeprefix('$')
        for sid, _, zh, *_ in sorted(SKILLS, key=lambda row: -len(row[2])):
            if clean.startswith(zh):
                return sid, clean[len(zh):].strip(' ,:。')
    return None, text
