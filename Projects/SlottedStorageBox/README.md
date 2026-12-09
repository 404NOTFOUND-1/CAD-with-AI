# SlottedStorageBox 插槽式收纳盒（滑块 + 双挂钩收纳盒 + 双层游戏手柄挂架）

> FreeCAD 1.1.4 · 参数化 Python 建模 · PicToCAD 工作流 · 免支撑 3D 打印

基于参考图纸 [slider_reference.jpg](drawings/slider_reference.jpg) 构建的右侧可拆卸滑块（`slotted_slider`）参数化三维模型，用于与左侧已有滑槽嵌合。本版将 T 形颈部高度调整为 **`1.8 mm`**（总高 `5.3 mm`），同时保留中间**凹槽 + 贯通窗挖空减重（较实心版节省材料 27.6%）**，并在上下安装区配备 **2 处 M3 90° 沉头螺丝孔**，方便后续加装配件。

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
| `neck_height` | `1.8` | T 形颈部高度（由 `1.5` 调整为 `1.8`，基板顶面至翼片底面间隙） |
| `wing_width` | `25.0` | T 形翼片总宽（单侧耳翼伸出 `(25.0 - 19.5) / 2 = 2.75`） |
| `wing_thickness` | `1.0` | 顶部翼片厚度（T 形凸起总高 `2.8`） |

### 2. 挖空减重与 M3 沉头孔参数

| 参数组 / 参数名 | 数值 | 说明 |
| --- | ---: | --- |
| `hollow.enabled` | `true` | 开启中间减重挖空 |
| `hollow.pocket_wall_thickness` | `2.5` | T 形滑轨周壁保留厚度（中间形成 `14.5 × 84.0 × 2.8` 减重沉槽） |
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
| `base_thickness` | `2.5` | 基板厚度（整件总高 `2.5 + 1.8 + 1.0 = 5.3`） |
| `plate_corner_radius` | `1.5` | 基板四角圆角半径 |
| `segmented_wings` | `true` | 两段式翼片（`false` 可切换为全长贯通 T 形导轨） |
| `rail_top_margin` | `6.5` | 导轨顶缘距基板顶边距 |
| `upper_wing_length` / `wing_gap_length` / `lower_wing_length` | `29.0 / 31.0 / 29.0` | 上翼片 / 中段缺口 / 下翼片长度 |
| `wing_corner_radius` | `2.0` | 翼片外角圆角半径（需 `< 2.75`） |
| `include_screw_slots` | `false` | 可选老式腰形孔开关（默认关闭，改用 M3 沉头孔） |

> 坐标与装配说明：基板底面位于 `Z = 0`，`X ∈ [-20.0, +20.0]`，`Y ∈ [-52.5, +52.5]`（`+Y` 朝上），T 形滑块朝 `+Z` 方向伸出。M3 沉头螺钉从 `+Z` 沉槽内穿过基板拧入 `Z < 0` 侧的配件（或配合背面螺母），螺钉头完全沉入 `2.8 mm` 深的沉槽内部，不会突出到 `Z = 5.3 mm` 滑动面上干涉滑槽。

## 轻量化对比

| 版本 | 体积（`mm³`） | 体积（`cm³`） | 变化 |
| --- | ---: | ---: | --- |
| 初版（实心滑块，颈高 `1.5`） | `15146.054` | `15.15` | — |
| 上一版（挖空 + 沉头孔，颈高 `1.5`） | `10802.455` | `10.80` | `−28.7%` |
| 本版（挖空 + 沉头孔，颈高 `1.8`） | **`10958.735`** | **`10.96`** | **−27.6%**（较实心版节省 `4.19 cm³`） |

## 目录结构

```text
SlottedStorageBox/
├─ README.md
├─ drawings/
│  └─ slider_reference.jpg       # 用户提供的二维参考图纸
├─ specs/
│  ├─ slotted_slider.json        # 滑块参数化尺寸配置文件
│  ├─ storage_box.json           # 收纳盒主体参数化尺寸配置文件
│  └─ controller_holder.json     # 双层游戏手柄挂架参数化配置文件
├─ scripts/
│  ├─ slotted_slider.py          # 滑块 FreeCAD 1.1.4 参数化建模脚本
│  ├─ storage_box.py             # 收纳盒主体建模、零干涉检查与装配脚本
│  └─ controller_holder.py       # 双层游戏手柄挂架建模与装配脚本
├─ preview/
│  ├─ slotted_slider_*.png / section.png / compare_*.png
│  ├─ storage_box_*.png / storage_box_assembly_*.png
│  ├─ controller_holder_iso.png              # 手柄挂架等轴测视图
│  ├─ controller_holder_front.png            # 手柄挂架侧面轮廓（可见层距与上翘防滑唇）
│  ├─ controller_holder_side.png             # 手柄挂架正/背面轮廓
│  ├─ controller_holder_top.png              # 手柄挂架俯视图
│  ├─ controller_holder_assembly_iso.png     # 手柄挂架 + 滑块装配等轴测视图
│  └─ controller_holder_assembly_section.png # 装配中心（x = 0）剖面图（M3 沉头孔与螺母槽同轴）
└─ output/
   ├─ slotted_slider.step / .stl / .FCStd
   ├─ storage_box.step / .stl / .FCStd       # .FCStd 内含 StorageBox + SlottedSlider_Mated
   └─ controller_holder.step / .stl / .FCStd # .FCStd 内含 ControllerHolder + SlottedSlider_Mated
```

---

## 配套收纳盒主体（`storage_box`）

基于滑块 `slotted_slider` 的 **`60.0 mm` 孔距 M3 沉头螺丝孔**设计的壁挂收纳盒主体：盒体外形 `100.0 × 75.0 × 115.0 mm`（含左侧双挂钩总包络 `118.0 × 75.0 × 115.0 mm`），背板可完全遮盖 `40 × 105 mm` 滑块，左侧外沿上下分布两个 45° 免支撑挂钩。

| 左侧双挂钩视图 | 滑块 + 收纳盒装配视图 | 装配中心剖面（x = 0，M3 同轴对准） |
| :---: | :---: | :---: |
| <img src="preview/storage_box_side.png" width="280" alt="收纳盒左侧双挂钩"> | <img src="preview/storage_box_assembly_iso.png" width="280" alt="收纳盒与滑块装配等轴测"> | <img src="preview/storage_box_assembly_section.png" width="320" alt="装配中心剖面"> |

### 收纳盒主要尺寸（单位：`mm`，[`specs/storage_box.json`](specs/storage_box.json)）

| 参数组 / 参数名 | 数值 | 说明 |
| --- | ---: | --- |
| 盒体外形（`outer_width × outer_depth × back_height`） | `100.0 × 75.0 × 115.0` | 前缘低口 `front_height = 75.0`，顶缘斜角约 `28.1°`，方便取放 |
| 总包络尺寸（含左侧挂钩） | **`118.0 × 75.0 × 115.0`** | 左侧挂钩伸出 `18.0 mm` |
| 壁厚 / 底厚 / 外圆角 | `2.8 / 3.0 / R10.0` | 内腔圆角 `R7.2`，四角恒定壁厚 `2.8` |
| 滑块安装中心高 / 孔距 | `57.5 / 60.0` | 滑块跨度 `Z ∈ [5.0, 110.0]`；两 M3 孔位于 `Z = 27.5`、`87.5` |
| 背板内部安装加强筋 | 宽 `24.0` × 厚 `3.2`（总厚 `6.0`） | 从盒底延伸至 `Z = 100.0`，无悬垂且直接将载荷传至盒底 |
| 紧固接口（`hex_nut`） | `Ø3.4` 通孔 + `5.75` 对边 × `2.6` 深六角槽 | 适配标准 DIN 934 M3 六角螺母（`5.5` 对边 × `2.4` 厚）；可切换 `heat_set_insert` |
| 左侧双挂钩（2 个） | `z0 = 24.0`、`70.0`（宽 `10.0` × 伸出 `18.0`） | 中心位于 `Y = 37.5`；内鞍弧 `R6.5`、钩尖圆角 `R2.5`、底肋 **45° 斜撑** |

### 配套五金与打印建议

- **推荐紧固件**：**2 × `M3 × 8 mm` 或 `M3 × 10 mm` 沉头机丝螺钉 + 2 × `M3` 六角螺母**（螺钉从滑块凹槽正面穿入，螺母嵌入盒内背板六角槽防转锁紧，螺钉头完全沉在滑槽下方、不干涉滑槽）。
- **免支撑打印**：盒底朝下竖立打印时，所有侧壁垂直、背板加强筋直通盒底、左侧双挂钩底部为 **45° 斜肋**、六角螺母槽顶部跨距仅 `3.3 mm`，整件 **100% 免支撑**；建议 0.4 mm 喷嘴、0.2 mm 层高、3–4 圈外墙、20%–30% gyroid 填充（PETG 或 PLA+）。

### 收纳盒生成与校验命令

```powershell
# 运行收纳盒建模、零干涉检查及几何校验
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "e:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" `
    "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\scripts\storage_box.py" `
    --out-dir "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\output" `
    -- --out-dir "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\output"

# 校验结果摘要
# [CHECK] Assembly interference volume = 0.000000 mm^3 (0 interference)
# [DOC] StorageBoxDoc (2 objects):
#   - StorageBox:          valid=True, solids=1, vol=118045.044, bbox=118.00 x 75.00 x 115.00
#   - SlottedSlider_Mated: valid=True, solids=1, vol=10958.735,  bbox=40.00 x 5.30 x 105.00
# [STEP] storage_box.step: valid=True, solids=1, faces=57, edges=150
# [STL]  storage_box.stl:  facets=3676, isSolid=True
# [FCSTD] storage_box.FCStd: hasDoc=True, hasGuiDoc=True, hasThumbnail=True
# [PASS] Script executed cleanly and all geometry/export checks passed.
```

---

## 配套双层游戏手柄挂架（`controller_holder`）

基于滑块 `slotted_slider` 的 **`60.0 mm` 孔距 M3 沉头螺丝孔**设计的壁挂双层游戏手柄挂架：总外形 `70.00 × 67.97 × 208.00 mm`，上下两层托臂中心距 **`138.0 mm`**（臂间净空 **`127.0 mm`**），挂放两只标准尺寸手柄（Xbox Series / PS5 DualSense / Switch Pro / 8BitDo）时之间仍留有约 `30 mm` 空气间隙，绝不碰撞紧贴；背躺打印 **100% 免支撑**。

| 手柄挂架等轴测视图 | 侧面轮廓（层距 `138 mm` / 净空 `127 mm`） | 装配中心剖面（x = 0，M3 同轴对准） |
| :---: | :---: | :---: |
| <img src="preview/controller_holder_iso.png" width="280" alt="双层手柄挂架等轴测"> | <img src="preview/controller_holder_front.png" width="280" alt="双层手柄挂架侧面轮廓"> | <img src="preview/controller_holder_assembly_section.png" width="320" alt="手柄挂架与滑块装配剖面"> |

### 手柄挂架主要尺寸与兼容性（单位：`mm`，[`specs/controller_holder.json`](specs/controller_holder.json)）

| 参数组 / 参数名 | 数值 | 说明 |
| --- | ---: | --- |
| 总包络尺寸（`W × D × H`） | **`70.00 × 67.97 × 208.00`** | 可平躺放入标准 `220 × 220 mm` 打印平台 |
| 中央立柱（`spine_width × height × thickness`） | `44.0 × 208.0 × 8.0` | 遮盖 `40.0 mm` 滑块，且窄于常见手柄扳机间距，避免误压 LT/RT / L2/R2 |
| 上下层托面高度（`tier_z_saddles`） | `30.0`、`168.0` | **层间中心距 `138.0 mm`**，臂底至上层臂底净高 **`127.0 mm`**（适配手柄 `102–106 mm` 高度后仍余 `~30 mm` 间隙） |
| 双臂间距与单臂尺寸 | 臂宽 `12.0` × 厚 `11.0`，内距 `46.0`，外跨 `70.0` | 避开手柄底部 3.5mm/USB 接口，稳固承托左右握把 |
| 托槽深度与前唇防滑 | 平托 `40.0` + `45°` 上翘唇（水平/竖直 `14.0`、`R3.5` 圆头） | 可用承托深度约 `48 mm`，防滑落且平躺打印无陡峭悬垂 |
| 滑块安装中心 / M3 孔位 | `slider_center_z = 104.0`，两孔位于 `Z = 74.0`、`134.0` | 滑块居中于立柱，与两手柄联合重心对齐 |
| 紧固接口（`hex_nut`） | `Ø3.4` 通孔 + `3.4` 背壁 + `5.75` 对边六角螺母槽（深 `4.6`） | **与收纳盒完全通用同一规格五金**：`2 × M3×8` 或 `M3×10` 沉头螺钉 + `2 × M3` 六角螺母（均完全埋入立柱内不刮手柄） |

### 手柄挂架打印与生成校验

- **打印摆放**：**背面朝下（`Y = 0` 面贴热床）平躺打印**，托臂竖直向上生长、45° 上翘防滑唇与背面六角螺母槽均 **100% 免支撑**，且层纹方向沿臂长方向受力抗弯最强；建议 `0.4 mm` 喷嘴、`0.2 mm` 层高、4 圈外墙、25%–35% gyroid 填充（PETG 或 PLA+）。

```powershell
# 运行双层手柄挂架建模、零干涉检查及几何校验
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "e:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" `
    "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\scripts\controller_holder.py" `
    --out-dir "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\output" `
    -- --out-dir "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\output"

# 校验结果摘要
# [CHECK] Assembly interference volume = 0.000000 mm^3 (0 interference)
# [DOC] ControllerHolderDoc (2 objects):
#   - ControllerHolder:    valid=True, solids=1, vol=106664.683, bbox=70.00 x 67.97 x 208.00
#   - SlottedSlider_Mated: valid=True, solids=1, vol=10958.735,  bbox=40.00 x 5.30 x 105.00
# [STEP] controller_holder.step: valid=True, solids=1, faces=78, edges=214
# [STL]  controller_holder.stl:  facets=3512, isSolid=True
# [FCSTD] controller_holder.FCStd: hasDoc=True, hasGuiDoc=True, hasThumbnail=True
# [PASS] Script executed cleanly and all geometry/export checks passed.
```

---

## 滑块重新生成、校验与预览命令

```powershell
# 1. 运行建模并执行自动几何校验
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "e:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" `
    "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\scripts\slotted_slider.py" `
    --out-dir "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\output" `
    -- --out-dir "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\output"

# 2. 渲染预览图与真实剖面
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "e:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\render_preview.py" `
    "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\output\slotted_slider.stl" `
    --out-dir "e:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedStorageBox\preview" `
    --views iso,top,front,side --section x0 --dims `
    --title "挖空减重 + M3沉头孔滑块 40×105×5.3 mm" `
    --note "T形颈宽19.5×高1.8 | 翼宽25×厚1.0 | 中心槽14.5×84×2.8 + 通窗12.5×40"
```

## 校验结果

```text
[DOC] SlottedSliderDoc (1 objects)
  - SlottedSlider (Part::Feature): valid=True, solids=1, vol=10958.735, area=10172.933, bbox=(-20.00..20.00, -52.50..52.50, 0.00..5.30) [40.00 x 105.00 x 5.30]
[STEP] slotted_slider.step: valid=True, solids=1, faces=56, edges=158, vol=10958.735
[STL]  slotted_slider.stl:  facets=4948, points=2470, isSolid=True, vol=10958.763
[FCSTD] slotted_slider.FCStd: hasDoc=True, hasGuiDoc=True, hasThumbnail=True
[PASS] Script executed cleanly and all geometry/export checks passed.
```

## 3D 打印与装配建议

- **配合公差提醒**：当前 `neck_width = 19.5`、`wing_width = 25.0` 按图面标注公称尺寸直接建模；如果这两个数值是**左侧滑槽内腔实测净宽**而非滑块目标成品尺寸，建议在 `specs/slotted_slider.json` 中将 `neck_width` 与 `wing_width` 各缩小 `0.3–0.4 mm`（如改为 `19.1` 和 `24.6`），并重跑脚本再打印。
- **M3 配件安装**：配件只需按中心距 **`60.0 mm`** 设计 M3 螺纹孔或热熔铜螺母孔，使用 **M3 沉头机丝螺钉**从滑块正面凹槽内拧入即可，螺钉头完全埋在沉槽内，不刮擦滑槽。
- **打印参数建议**：0.4 mm 喷嘴、0.16–0.2 mm 层高、3–4 圈外墙、25%–40% 填充（推荐 PETG 或 PLA+）；平放打印仅需在 `2.75 mm` 翼片悬挑下方加极少量支撑，竖立打印（加 `5 mm` brim）可完全免支撑且层间抗拉强度更佳。
