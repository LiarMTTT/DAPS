# 分层原画打包

这个工具把已经画好的透明 PNG 按清单中的位置和顺序装成 `layers.psd`，同时生成 `composite.png` 供原位核对。PSD 中每个输入项是独立、可见性可编辑的图层；原始 PNG 不被修改。它只负责静态原画打包，不自动补画遮挡部位，也不生成 Live2D 网格、参数或动作。

## 准备清单

清单使用 UTF-8 JSON。`layers` **从最上层排到最底层**；`left`、`top` 是图层左上角在画布上的像素坐标。`file` 相对清单文件所在目录解析。可选的 `sourceRect` 是从原 PNG 裁切的 `[x,y,width,height]`，省略时使用整张 PNG。`visible` 省略时为 `true`。

```json
{
  "canvas": { "width": 2048, "height": 2048 },
  "layers": [
    { "name": "前发", "file": "art/front-hair.png", "left": 312, "top": 105 },
    { "name": "左耳", "file": "art/ears.png", "sourceRect": [0, 0, 480, 620], "left": 210, "top": 280 },
    { "name": "参考底图", "file": "art/reference.png", "left": 0, "top": 0, "visible": false }
  ]
}
```

输入必须是 8 位 RGBA、非交错的透明 PNG。图层裁切范围和放置范围都必须在原图与画布内。图层数量字段限 1～32767 层、单边最多 16384 像素、画布及所有图层面积各最多 2400 万像素；经典 PSD 文件必须小于 2 GiB。需要其他色彩模式时，先在绘画软件里转成 RGBA PNG，并检查转换结果。

## 运行与核对

从本技能目录使用 Node.js 22.15+ 运行。源图放在清单所在目录或其子目录，避免链接和越级路径。输出目录必须是**尚不存在**的新目录，其父目录要先创建。

```powershell
node scripts/pack-layers.mjs "角色/分层清单.json" "角色/分层试作-01"
```

PSD 内部按从底到顶的记录顺序写入，奇数长度的通道末尾补齐。格式参考 [Adobe Photoshop 文件格式](https://www.adobe.com/devnet-apps/photoshop/fileformatashtml/)。

若路径含空格，在 PowerShell 中用引号包起来。输出为 `layers.psd` 和 `composite.png`。先看预览中的画布、遮挡关系、透明边缘与图层定位，再在目标绘画软件中打开 PSD，检查图层名、顺序、可见性、像素与实际重存表现。若需要调整，不覆盖这次结果；修改清单后使用新输出目录再打包。
