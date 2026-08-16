# macos-glass-icon

把任意 **1:1** 方形图，烘焙成 macOS Dock 可用的 **苹果风格毛玻璃 / Liquid Glass squircle** 图标，并可选导出 `.icns`。

这套流程来自 [agent-quota-control](https://github.com/Zhaohan-Wang/agent-quota-control) 做 App Icon 时踩过的完整路径：不是简单圆角裁切，而是按系统图标的真实尺寸、连续圆角和边缘光照来做。

## 这套思路在做什么

```text
1:1 原图
  → 居中缩进（留出面板外边距，主体别顶边）
  → 苹果连续圆角（G2 continuous corner）蒙版
  → 仅边缘的对角高光（左上冷光 + 右下弱反光，不洗亮面板脸）
  → 轻微外阴影
  → 1024 PNG + iconutil → .icns
```

关键原则：

1. **面板只占画布约 80%**  
   系统图标实体色块大约是这个比例。原图直接铺满 1024，Dock 里会显得又大又硬。

2. **圆角不是普通 rounded rect**  
   使用 Liam Rosenfeld 逆向的 UIKit continuous corner（G2），不是超椭圆也不是简单圆角矩形。

3. **主体还要再缩一档**  
   如果原图本身是大圆形玻璃球，直接套蒙版会让球几乎顶到面板边。需要先 `--art-scale`（默认 `0.84`）把内容收回去。

4. **高光只在边缘**  
   对照 Notes / Stocks / App Store 等暗色系统图标：亮度集中在上沿/左上，右下最多极弱环境反光；禁止四边同亮的白色描边，也禁止把面板脸整体洗亮。

5. **Tauri / 原生 App 仍要静态 `.icns`**  
   Apple Icon Composer 的动态 `.icon` 不能直接喂给 Tauri。本工具输出静态烘焙结果。

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

依赖：`Pillow`、`numpy`、`opencv-python-headless`。生成 `.icns` 需要 macOS 自带的 `iconutil`。

## 用法

```bash
# 最简：输入一张 1:1 图，输出 out/app-icon.png + out/app-icon.icns
macos-glass-icon ./artwork.png -o ./out

# 只要 PNG
macos-glass-icon ./artwork.png -o ./out --no-icns

# 主体偏大时再往回收一点
macos-glass-icon ./artwork.png -o ./out --art-scale 0.80

# 调边缘高光强弱
macos-glass-icon ./artwork.png -o ./out --rim-strength 1.15
```

Python API：

```python
from pathlib import Path
from macos_glass_icon import bake_icon, bake_to_files

icon = bake_icon("artwork.png", art_scale=0.84)
icon.save("app-icon.png")

bake_to_files("artwork.png", Path("out"), write_icns_file=True)
```

## 参数速查

| 参数 | 默认 | 含义 |
|---|---|---|
| `--art-scale` | `0.84` | 原图在面板内的缩放 |
| `--plate-fill` | `0.796875` | 不透明面板相对画布的占比 |
| `--corner-pct` | `0.45` | 连续圆角半径 / 半边长 |
| `--rim-strength` | `1.0` | 边缘高光强度 |
| `--no-shadow` | off | 关闭外阴影 |
| `--no-icns` | off | 不生成 `.icns` |

## 和 agent-quota-control 的关系

`agent-quota-control` 里最终落盘的是：

- `src-tauri/icons/app-icon.png`
- `src-tauri/icons/app.icns`

当时是在对话里反复迭代脚本完成的，仓库内没有独立工具。本仓库把那套最终稳定流程抽成可复用 CLI，之后任何项目给一张 1:1 图都能直接出苹果风 Dock 图标。

## 示例

仓库 `examples/` 里有：

- `source.png`：1:1 原图
- `demo-app-icon.png`：本工具默认参数输出的 1024 主图
- `preview-dock.png`：叠在深色底上的 Dock 尺寸预览

复现：

```bash
macos-glass-icon examples/source.png -o /tmp/glass-out
```

## License

MIT
