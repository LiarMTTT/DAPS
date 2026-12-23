# Live2D 动作曲线与试播

本工具把当前角色**实际参数表**和动作关键点编成 Cubism `motion3.json`，另输出逐帧数值对照表。它不带角色预设；不要把别的角色的角度、眨眼值或时间节奏直接套进来。输入参数的 `id` 必须与目标模型导出的参数 ID 完全一致，`min`、`max`、`neutral` 取该模型自己的量程和中性值。

## 输入与运行

从本技能目录运行，两个输出均使用新文件名。将下例保存为 `motion-spec.json`。示例参数只用于展示结构，不是推荐表情或通用量程。

```json
{
  "name": "gaze-trial",
  "duration": 2,
  "fps": 30,
  "loop": false,
  "fadeInTime": 0,
  "fadeOutTime": 0,
  "requireNeutralEnds": true,
  "parameters": [
    {
      "id": "ParamTrialX",
      "min": -2,
      "max": 2,
      "neutral": 0,
      "keys": [
        {"time": 0, "value": 0, "curve": "bezier"},
        {"time": 0.5, "value": -1, "curve": "bezier"},
        {"time": 1.2, "value": 1, "curve": "bezier"},
        {"time": 2, "value": 0}
      ]
    }
  ],
  "sampleTimes": [0.25, 0.75, 1.5]
}
```

```powershell
node scripts/motion.mjs --spec motion-spec.json --out gaze-trial.motion3.json --samples gaze-trial.samples.json
```

使用 Node 22，不需要第三方依赖。`keys` 按秒严格递增，首尾分别在 `0` 和 `duration`；每个关键点的 `curve` 控制**到下一点**的片段，可为 `linear`、`bezier` 或 `step`，省略时为 `linear`，末点不可指定。贝塞尔使用官方限制的等分时间控制点，数值切线由相邻关键点计算，在转折和停顿处收为零以免越过端点。`step` 在下一关键点跳变。多个参数的关键点不必同一时刻，但应按动作分工布置视线、眨眼、头、身体及跟随件的先后。

默认要求每条参数曲线的起止值等于 `neutral`。如要保留非中性末态，显式设 `requireNeutralEnds: false`，并在宿主编排中处理转场；循环动作即使关闭这个检查，也要求数值接点一致。工具检查非有限数、参数量程、重复 ID、时间顺序、动作边界、插值后数值范围和循环接点。不把无效值自动夹回量程，避免掩盖制作错误。输出只包含输入声明的参数曲线，不会默默驱动其余参数或物理件。

`samples.json` 收录逐帧与关键点、指定时刻的参数值，供曲线对照与最差帧定位。`motion3.json` 的 `Meta` 曲线数、片段数与点数按实际编码计算。正式播放前，把动作文件接到**同版本**模型的 `model3.json` 动作引用，核对参数 ID 和真实时长。

## 验收边界

数值通过只说明生成数据的边界和回中性条件成立。还要在 Cubism Editor 与实际运行宿主中，以原速连续播放，再用半速、四分之一速看起动、峰值、换向、停顿、回稳和循环接点；对照头肩与发饰的遮挡、物理跟随和最差帧。保存模型/导出包版本、宿主、实测帧率、失败时刻、修前后同姿画面。静态采样或文件可读不能代替软件实播、编辑器往返和人工美术验收。

格式依据：[Live2D 官方 motion3.json 规格](https://github.com/Live2D/CubismSpecs/blob/master/FileFormats/motion3.json.md)；[Live2D SDK 的一致性计数检查](https://github.com/Live2D/CubismUnityComponents/blob/develop/Assets/Live2D/Cubism/Framework/Json/CubismMotion3Json.cs)。
