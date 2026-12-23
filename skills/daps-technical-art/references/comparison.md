# 同机位单项对照

[ta_check.py](../scripts/ta_check.py) 只读核对同一工程中两张 PNG 的记录。原端与重建工程、不同模型、总开关同时改变多层的画面可并排展示，不能由此归因于单项变化。没有同版证据时，直接写明可见差异和缺失项，不补造参数。

## 从出图记录生成清单

由制作方在出图时从工程状态填入清单，复核时用原记录比对现有文件。无需创作者手抄参数。两个状态都应从实际设置读取，不能把一个状态复制到另一个状态后只改预期字段。文件摘要用原版 SHA-256 小写十六进制。以下缩写仅说明字段，实际运行需填入完整值。

```json
{
  "schema": "daps.ta.pair.1",
  "option": "TA04",
  "factor": "shader",
  "project": {"file": "候选.blend", "sha256": "工程摘要"},
  "inputs": [{"file": "贴图/布料.png", "sha256": "外部依赖摘要"}],
  "before": {
    "image": {"file": "对照/原着色.png", "sha256": "原图摘要"},
    "settings": {
      "geometry": "网格摘要", "pose": {"frame": 1, "expression": "neutral"},
      "camera": "机位与裁切摘要", "render": "引擎与采样设置摘要",
      "color": {"view": "Standard", "exposure": 0, "gamma": 1},
      "material": "纹理与绑定摘要", "shader": "标准",
      "light": "灯位与环境摘要", "tracing": false, "backdrop": "灰", "composite": false
    }
  },
  "after": {
    "image": {"file": "对照/特调着色.png", "sha256": "候选图摘要"},
    "settings": {
      "geometry": "网格摘要", "pose": {"frame": 1, "expression": "neutral"},
      "camera": "机位与裁切摘要", "render": "引擎与采样设置摘要",
      "color": {"view": "Standard", "exposure": 0, "gamma": 1},
      "material": "纹理与绑定摘要", "shader": "特调",
      "light": "灯位与环境摘要", "tracing": false, "backdrop": "灰", "composite": false
    }
  }
}
```

- `option` 取 TA01、TA02、TA03、TA04 之一。每条记录只允许 `factor` 指出的那一项变化。可选 `material` 材质输入含贴图和遮罩、`shader` 着色逻辑、`light` 布光含世界环境、`tracing` 追踪、`backdrop` 背板或 `composite` 合成。
- `geometry`、`pose`、`camera`、`render`、`color` 固定。每项记录实际参数，或可追溯到具体记录的稳定标识。数值格式与单位前后一致。多个节点被同一个着色开关改变时，结论限于这组节点。
- `inputs` 列出两侧用到的外部依赖的并集，包含引用的贴图和参数记录。确认全内嵌时用空数组。清单内不允许绝对路径、反斜线、上级跳转或链接重定向。共用贴图放在工程目录外时，用 `--root` 指定共同父目录，所有文件路径相对此目录填写。

## 运行与判读

从本 Skill 目录运行，默认以清单所在目录为文件根目录。命令只向终端输出，失败退出码为 1。

```powershell
python -I -B -X utf8 scripts/ta_check.py "批次/对照.json"
python -I -B -X utf8 scripts/ta_check.py "记录/对照.json" --root "批次"
```

`records_consistent` 只说明清单所列文件摘要和 PNG 头尺寸相符，且记录中仅有指定项不同。`identical_bytes` 提示两个独立文件的字节完全相同，先检查开关、缓存与遮罩覆盖。`invalid` 时先按错误定位原记录、依赖或受控条件，不为消除报错刷新旧摘要。

工具不解析工程内部状态，不发现漏列的外部依赖，不解码图片或评价效果。画面仍需打开原图和副本复查，`visual` 与 `signoff` 保持空值。[合成测试](../scripts/test_ta_check.py)使用已存在的独立临时目录，由 `DAPS_TEST_ROOT` 指定。
