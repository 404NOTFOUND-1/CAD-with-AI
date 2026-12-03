# SlottedStorageBox 插槽式收纳盒（右侧滑块 · 挖空减重 + M3 沉头孔版）

> FreeCAD 1.1.4 · 参数化 Python 建模 · PicToCAD 工作流

基于参考图纸 [slider_reference.jpg](drawings/slider_reference.jpg) 构建的右侧可拆卸滑块（`slotted_slider`）参数化三维模型，用于与左侧已有滑槽嵌合。本版在保持外部滑轨配合尺寸完全不变的前提下，对中间区域进行**凹槽 + 贯通窗挖空减重（节省材料 28.7%）**，并在上下安装区增加 **2 处 M3 90° 沉头螺丝孔**，方便后续加装配件。

| 等轴测视图（本版） | 改版前后等轴测对比 |
| :---: | :---: |
| <img src="preview/slotted_slider_iso.png" width="400" alt="滑块等轴测视图"> | <img src="preview/compare_iso.png" width="460" alt="实心版与挖空版等轴测对比"> |

| 纵向中心剖面（x = 0，可见 M3 沉头锥面） | 改版前后剖面对比（实心 → 挖空 + 沉头孔） |
| :---: | :---: |
| <img src="preview/section.png" width="420" alt="纵向真实剖面"> | <img src="preview/compare_section.png" width="460" alt="改版前后剖面对比"> |

| 端面（T 形截面轮廓） | 正面侧视 |
| :---: | :---: |
| <img src="preview/slotted_slider_side.png" width="320" alt="滑块端面 T 形轮廓"> | <img src="preview/slotted_slider_front.png" width="360" alt="滑块侧视"> |

## 参数明细（单位：`mm`）

所有参数集中保存在 [`specs/slotted_slider.json`](specs/slotted_slider.json)，修改后重跑脚本即可联动重建。

### 1. 图纸明确标注尺寸（保持不变）

| 参数名 | 数值 | 说明 |
| --- | ---: | --- |
| `plate_width` | `40.0` | 基板宽度（`4 cm`） |
| `plate_length` | `105.0` | 基板长度（`10.5 cm`） |
| `neck_width` | `19.5` | T 形颈部外宽 |
| `neck_height` | `1.5` | T 形颈部高度（基板顶面至翼片底面间隙） |
| `wing_width` | `25.0` | T 形翼片总宽（单侧耳翼伸出 `(25.0 - 19.5) / 2 = 2.75`） |
| `wing_thickness` | `1.0` | 顶部翼片厚度（T 形凸起总高 `2.5`） |

### 2. 挖空减重与 M3 沉头孔参数

| 参数组 / 参数名 | 数值 | 说明 |
| --- | ---: | --- |
| `hollow.enabled` | `true` | 开启中间减重挖空 |
| `hollow.pocket_wall_thickness` | `2.5` | T 形滑轨周壁保留厚度（中间形成 `14.5 × 84.0 × 2.5` 减重沉槽） |
| `hollow.pocket_corner_radius` | `2.0` | 减重沉槽四角圆角半径 |
| `hollow.through_window_enabled` | `true` | 开启中央镂空通窗 |
| `hollow.through_window_width` | `12.5` | 中央通窗宽度（比沉槽窄 `2.0`，保留内圈加强筋台阶） |
| `hollow.through_window_length` | `40.0` | 中央通窗长度（位于两处 M3 安装区之间） |
| `hollow.through_window_corner_radius` | `3.0` | 中央通窗圆角半径 |
| `m3_countersunk_holes.enabled` | `true` | 开启 M3 沉头安装孔 |
| `m3_countersunk_holes.hole_diameter` | `3.4` | M3 螺栓通孔直径 |
| `m3_countersunk_holes.countersink_diameter` | `6.4` | M3 沉头座孔径（适配 DIN 965 / ISO 10642 沉头螺钉） |
| `m3_countersunk_holes.countersink_angle_deg` | `90.0` | 沉头锥角（锥深 `1.50`，底层保留 `1.00` 直孔壁） |
| `m3_countersunk_holes.positions_xy` | `(0, ±30.0)` | 中心线上对称 2 孔，**孔距 `60.0 mm`**；沉头朝向 `+Z`（沉槽内） |

### 3. 基础结构参数

| 参数名 | 默认值 | 说明 |
| --- | ---: | --- |
| `base_thickness` | `2.5` | 基板厚度（整件总高 `2.5 + 1.5 + 1.0 = 5.0`） |
| `plate_corner_radius` | `1.5` | 基板四角圆角半径 |
| `segmented_wings` | `true` | 两段式翼片（`false` 可切换为全长贯通 T 形导轨） |
| `rail_top_margin` | `6.5` | 导轨顶缘距基板顶边距 |
| `upper_wing_length` / `wing_gap_length` / `lower_wing_length` | `29.0 / 31.0 / 29.0` | 上翼片 / 中段缺口 / 下翼片长度 |
| `wing_corner_radius` | `2.0` | 翼片外角圆角半径（需 `< 2.75`） |
| `include_screw_slots` | `false` | 可选老式腰形孔开关（默认关闭，改用 M3 沉头孔） |

> 坐标与装配说明：基板底面位于 `Z = 0`，`X ∈ [-20.0, +20.0]`，`Y ∈ [-52.5, +52.5]`（`+Y` 朝上），T 形滑块朝 `+Z` 方向伸出。M3 沉头螺钉从 `+Z` 沉槽内穿过基板拧入 `Z < 0` 侧的配件（或配合背面螺母），螺钉头完全沉入 `2.5 mm` 深的沉槽内部，不会突出到 `Z = 5.0 mm` 滑动面上干涉滑槽。

## 轻量化对比

| 版本 | 体积（`mm³`） | 体积（`cm³`） | 变化 |
| --- | ---: | ---: | --- |
| 上一版（实心滑块） | `15146.054` | `15.15` | — |
| 本版（挖空 + 2×M3 沉头孔） | **`10802.455`** | **`10.80`** | **−28.7%**（节省 `4.34 cm³`） |

## 目录结构

```text
SlottedStorageBox/
├─ README.md
├─ drawings/
│  └─ slider_reference.jpg       # 用户提供的二维参考图纸
├─ specs/
│  └─ slotted_slider.json        # 参数化尺寸配置文件
├─ scripts/
│  └─ slotted_slider.py          # FreeCAD 1.1.4 参数化建模脚本
├─ preview/
│  ├─ slotted_slider_iso.png     # 本版等轴测预览图
│  ├─ slotted_slider_front.png   # 正面侧视图
│  ├─ slotted_slider_side.png    # 端面 T 形轮廓视图
│  ├─ slotted_slider_top.png     # 顶视图
│  ├─ section.png                # 纵向中心（x = 0）真实剖面图
│  ├─ compare_iso.png            # 改版前后等轴测对比
│  └─ compare_section.png        # 改版前后剖面叠加对比
└─ output/
   ├─ slotted_slider.step        # 精确 B-Rep 实体
   ├─ slotted_slider.stl         # 3D 打印三角网格
   └─ slotted_slider.FCStd       # 含 GuiDocument.xml 与缩略图的工程文件
```

## 重新生成、校验与预览命令

```powershell
# 1. 运行建模并执行自动几何校验
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "e:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" `
    "e:\MyProjects\FreeCAD\AI_Projects\SlottedStorageBox\scripts\slotted_slider.py" `
    --out-dir "e:\MyProjects\FreeCAD\AI_Projects\SlottedStorageBox\output" `
    -- --out-dir "e:\MyProjects\FreeCAD\AI_Projects\SlottedStorageBox\output"

# 2. 渲染预览图与真实剖面
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "e:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\render_preview.py" `
    "e:\MyProjects\FreeCAD\AI_Projects\SlottedStorageBox\output\slotted_slider.stl" `
    --out-dir "e:\MyProjects\FreeCAD\AI_Projects\SlottedStorageBox\preview" `
    --views iso,top,front,side --section x0 --dims `
    --title "挖空减重 + M3沉头孔滑块 40×105×5 mm" `
    --note "中心槽14.5×84 + 通窗12.5×40 | 2×M3沉头孔(间距60, Ø3.4/Ø6.4×90°)"
```

## 校验结果

```text
[DOC] SlottedSliderDoc (1 objects)
  - SlottedSlider (Part::Feature): valid=True, solids=1, vol=10802.455, area=10049.763, bbox=(-20.00..20.00, -52.50..52.50, 0.00..5.00) [40.00 x 105.00 x 5.00]
[STEP] slotted_slider.step: valid=True, solids=1, faces=56, edges=158, vol=10802.455
[STL]  slotted_slider.stl:  facets=4948, points=2470, isSolid=True, vol=10802.497
[FCSTD] slotted_slider.FCStd: hasDoc=True, hasGuiDoc=True, hasThumbnail=True
[PASS] Script executed cleanly and all geometry/export checks passed.
```

## 3D 打印与装配建议

- **配合公差提醒**：当前 `neck_width = 19.5`、`wing_width = 25.0` 按图面标注公称尺寸直接建模；如果这两个数值是**左侧滑槽内腔实测净宽**而非滑块目标成品尺寸，建议在 `specs/slotted_slider.json` 中将 `neck_width` 与 `wing_width` 各缩小 `0.3–0.4 mm`（如改为 `19.1` 和 `24.6`），并重跑脚本再打印。
- **M3 配件安装**：配件只需按中心距 **`60.0 mm`** 设计 M3 螺纹孔或热熔铜螺母孔，使用 **M3 沉头机丝螺钉**从滑块正面凹槽内拧入即可，螺钉头完全埋在沉槽内，不刮擦滑槽。
- **打印参数建议**：0.4 mm 喷嘴、0.16–0.2 mm 层高、3–4 圈外墙、25%–40% 填充（推荐 PETG 或 PLA+）；平放打印仅需在 `2.75 mm` 翼片悬挑下方加极少量支撑，竖立打印（加 `5 mm` brim）可完全免支撑且层间抗拉强度更佳。
