# WallStorageBox 壁挂式收纳盒

> FreeCAD 1.1.4 · 参数化 Python 建模 · 免支撑 3D 打印

敞口壁挂收纳盒：后壁高、前缘低，方便从正面取放；背面两个 M4 钥匙孔挂装，内置两条可拆卸隔板，形成三格分区。长度由 200 mm 缩短为 **160 mm**，深度 90、高度 75 保持不变；前壁、侧壁、隔板和底板加入六边形镂空/浅蜂巢。最终外形 **160 × 90 × 75 mm**，盒体体积约 **103.7 cm³**，仍可在常见 220 × 220 mm 平台上竖立打印。

<img src="output/wall_storage_box_preview.png" width="760" alt="壁挂收纳盒等轴测预览">

| 整体布局（轴测） | 侧视轮廓 |
| :---: | :---: |
| <img src="output/wall_storage_box_top.png" width="470" alt="整体布局"> | <img src="output/wall_storage_box_side.png" width="300" alt="侧视图"> |

## 设计特点

- **斜口前缘**：后壁 75 mm、前缘 45 mm，顶缘沿深度方向 18.4° 下斜，正面取放不挡手。
- **圆角外壁**：平面轮廓 R12 圆角，内腔 R9.6 偏置，四角壁厚始终为 2.4 mm；没有薄角，打印和受力都更均匀。
- **双 M4 钥匙孔挂装**：背板内侧有 26 × 31 × 3 mm 加强台，钥匙孔入口 Ø9、槽宽 4.6 mm、中心距 110 mm；盒背可直接贴墙，螺钉头藏在盒内。
- **六边形镂空**：前壁和两侧壁开 9 mm 六边形通孔（4 mm 筋、10 mm 边框）；底板做 1.2 mm 深的 12 mm 六边形浅蜂巢（留 1.8 mm）；两块隔板开 9 mm 六边形减重孔。
- **两块可拆卸隔板**：前、后壁各开两条 2.6 × 1.2 mm 竖槽，隔板 2.2 mm 厚，插入后形成约 1/3、2/3 的三格分区；不用隔板时就是完整通槽。
- **免支撑打印**：竖立打印时所有外壁垂直，斜顶朝上；钥匙孔与六边形孔顶部为跨桥，底板浅蜂巢开口朝上，无需支撑。

## 主要尺寸（mm）

| 项目 | 数值 |
| --- | --- |
| 外形（宽 × 深 × 高） | **160.0 × 90.0 × 75.0** |
| 前缘高 / 后壁高 | 45.0 / 75.0 |
| 壁厚 / 底厚 | 2.4 / 3.0 |
| 外圆角 / 内圆角 | R12.0 / R9.6 |
| 顶缘坡度 | `atan(30 / 90) = 18.43°` |
| 隔板数量 / 厚度 / 位置 | 2 / 2.2 / x = 53.33、106.67 |
| 隔板槽（宽 × 深） | 2.6 × 1.2 |
| 隔板侧隙 / 顶隙 | 0.2 / 1.2 |
| 钥匙孔数量 / 中心距 | 2 / 110.0（x = 25.0、135.0） |
| 钥匙孔入口 / 槽宽 | Ø9.0 / 4.6 |
| 入口中心高 / 下滑行程 | 45.0 / 16.0 |
| 加强台（宽 × 高 × 厚） | 26.0 × 31.0 × 3.0（z = 37.0…68.0） |
| 前/侧壁镂空 | 9.0 六边形，4.0 筋，10.0 边框 |
| 底板浅蜂巢 | 12.0 六边形，4.0 筋，深 1.2（留 1.8 mm） |
| 隔板镂空 | 9.0 六边形，4.0 筋，10.0 边框 |
| 盒体材料体积 | **≈ 103.7 cm³**（200 mm 版 132.0，缩短 + 镂空后 −21.4%） |
| 单块隔板体积 | **≈ 9.47 cm³**（原 10.7，减重 11.5%） |

坐标约定：原点在前左底角，`+X` 向右，`+Y` 由前开口指向墙侧（背板在 `y = 90`），`+Z` 向上。

## 文件结构

```text
WallStorageBox/
├─ README.md
├─ specs/
│  └─ wall_storage_box.json      # 全部尺寸参数（改这里即可重建）
├─ scripts/
│  ├─ wall_storage_box.py        # 参数化建模、导出与预览渲染
│  └─ common_export.py           # FreeCAD 引导/隐藏 GUI 公共助手
└─ output/
   ├─ wall_storage_box.step      # 盒体精确 B-Rep
   ├─ wall_storage_box.stl       # 盒体打印网格
   ├─ wall_storage_box.FCStd     # 盒体 + 两块隔板的装配视图（带颜色与视角）
   ├─ divider.step               # 隔板精确 B-Rep（原点在打印方向）
   ├─ divider.stl                # 隔板打印网格（需打印 2 块）
   ├─ wall_storage_box_preview.png
   ├─ wall_storage_box_top.png
   └─ wall_storage_box_side.png
```

## 重新生成与校验

生成全部交付物（需要本机 FreeCAD 1.1.4 图形环境；脚本会短暂启动隐藏窗口以写入 `GuiDocument.xml` 和预览图）：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "E:\MyProjects\FreeCAD\AI_Projects\Projects\StorageBox\WallStorageBox\scripts\wall_storage_box.py" --out-dir "E:\MyProjects\FreeCAD\AI_Projects\Projects\StorageBox\WallStorageBox\output"
```

运行本地 Skill 校验器（几何有效性、B-Rep 检查、STEP/STL 回读、FCStd 结构）：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "E:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" "E:\MyProjects\FreeCAD\AI_Projects\Projects\StorageBox\WallStorageBox\scripts\wall_storage_box.py" --out-dir "E:\MyProjects\FreeCAD\AI_Projects\Projects\StorageBox\WallStorageBox\output" -- --out-dir "E:\MyProjects\FreeCAD\AI_Projects\Projects\StorageBox\WallStorageBox\output"
```

> 校验器进程没有活动的 3D 视图时，脚本会跳过预览渲染，并拒绝覆盖已有 `.FCStd`（避免把带颜色/视角的装配文件写成默认视图）。因此请先执行生成命令，再执行校验命令。

## 参数化定制

所有尺寸集中在 [`specs/wall_storage_box.json`](specs/wall_storage_box.json) 的 `parameters` 中，单位为 mm。修改后直接重跑生成命令即可；脚本会在建模前检查参数组合是否自洽。

| 参数组 | 关键字段 | 说明 |
| --- | --- | --- |
| 外形 | `outer_width`、`outer_depth`、`back_height`、`front_height` | 调整整体尺寸与斜口坡度 |
| 壁厚 | `wall_thickness`、`bottom_thickness`、`corner_radius` | 圆角必须大于壁厚（默认 12 > 2.4） |
| 隔板 | `divider_positions_ratio`、`divider_thickness`、`groove_width`、`groove_depth` | 当前固定 2 块；比例为宽度方向位置 |
| 钥匙孔 | `keyhole_spacing`、`keyhole_entry_diameter`、`keyhole_slot_width`、`keyhole_entry_z`、`keyhole_travel` | M4 五金；入口必须大于螺钉头 |
| 加强台 | `keyhole_pad_width`、`keyhole_pad_height`、`keyhole_pad_thickness` | 必须避开隔板槽 |
| 镂空 | `lattice.hex_across_flats`、`web`、`border`、`front_z_*`、`side_*`、`divider_*` | 六边形大小/筋宽/边框；孔越大越轻，但强度下降 |
| 底板浅蜂巢 | `lattice.floor.*`（`hex_across_flats`、`web`、`border`、`depth`） | 盲孔，不穿透；`depth` 必须小于底厚减 0.8 mm |

长度改为 160 mm 后，钥匙孔中心自动变为 x = 25 / 135，隔板位置变为 53.33 / 106.67。若以后再改宽度，钥匙孔 x 和隔板位置会随之变化；配套 [WallHookBracket](../WallHookBracket/README.md) 的 `assembly.bracket_left_x` 与 `assembly.divider_x` 也要同步更新，否则装配视图会对不上。

## 打印建议

- **盒体**：底面朝下竖立打印；0.4 mm 喷嘴、0.2 mm 层高、3 圈外墙、4 层顶/底、15% gyroid 填充；无需支撑。建议加 5 mm brim 防止 160 mm 长边翘曲。
- **隔板**：大面朝下平放打印，3 圈外墙、20% 填充，打印 **2 块**；2.2 mm 厚度以 3 圈外墙打印即可获得足够强度。
- **材料**：PETG（推荐，韧性和耐潮更好）或 PLA（室内干燥环境足够）。镂空后含两块隔板的材料用量约 75–95 g，具体以切片软件估算为准。
- 前/侧壁六边形孔顶部为 9 mm 跨桥，钥匙孔顶部为 9 mm 圆孔跨桥；底板浅蜂巢开口朝上，均免支撑。若桥接质量不佳，可单独降低桥接速度。

## 轻量化与强度

| 项目 | 原体积 | 现体积 | 变化 |
| --- | ---: | ---: | ---: |
| 盒体（200 mm 原版 → 160 mm 镂空） | 132.0 cm³ | **103.7 cm³** | −21.4%（含缩短） |
| 160 mm 盒体（无镂空 → 镂空） | 110.2 cm³ | **103.7 cm³** | −5.9%（纯镂空） |
| 单块隔板 | 10.7 cm³ | **9.47 cm³** | −11.5% |
| 盒体 + 两块隔板（160 mm） | 153.4 cm³ | **122.7 cm³** | −20.0% |
| 配套挂板（160 → 130 + 镂空） | 70.6 cm³ | **52.3 cm³** | −25.9%（含缩短） |
| 130 mm 挂板（无镂空 → 镂空） | 57.1 cm³ | **52.3 cm³** | −8.4%（纯镂空） |
| 合计（盒体 + 2 隔板 + 挂板） | 224.0 cm³ | **174.9 cm³** | −21.9% |

长度缩短是主要减重来源；在各自长度上，镂空再减 5.9–11.5%。

保留的承力结构：

- **背板完整**：钥匙孔加强台、挂装受力区不镂空；
- **底板留 1.8 mm**：只在内部做 1.2 mm 深浅蜂巢，蜂窝筋仍是全厚 3 mm，不穿透；
- **顶部翻边、四角、隔板槽两侧**保持实体；
- 前/侧壁六边形孔留 **10 mm 边框、4 mm 筋**；隔板孔留 **10 mm 边框、4 mm 筋**，隔板两端和底部保持实体；
- 六边形孔为 9 mm，小于常见笔杆/工具手柄；但螺丝、回形针等小件可能从侧壁孔掉出，小件建议放在底板或靠背板一侧。

> 以上是按“文具/小工具”载荷做的保守减重，未做定量 FEA。首次使用建议先空载/轻载试挂，确认无变形后再逐步加载。

## 安装说明

1. 在墙上按 **110 mm** 中心距打两个孔，装入墙塞，拧入 2 颗 **M4 盘头/圆头螺钉**（螺钉头直径 ≤ 8.5 mm，不要用沉头螺钉）。
2. 让螺钉露出墙面约 **5.5–6.5 mm**（至少 5.4 mm）：盒体背板 + 加强台总厚 5.4 mm，露出的螺杆需要让螺钉头完全进入盒内，才能让钉头压住加强台内表面。
3. 将两个 Ø9 入口对准螺钉头，向墙侧推入，然后向下滑约 **14 mm**（槽长 16 mm，考虑 Ø4 螺杆半径 2 mm），直到螺杆落进 4.6 mm 窄槽；轻拉确认挂稳。
4. 隔板从上方沿槽插入，轻敲到底即可；需要通槽时直接取出。
5. 建议均匀装载；PLA 约 ≤ 3 kg、PETG 约 ≤ 5 kg（以墙塞和墙体承重为准）。

## 实现要点与假设

- 本需求未提供工程图，默认尺寸按“桌面文具/小工具/遥控器”的通用壁挂盒选取；如需匹配特定物品，请改 JSON 参数。
- 外壳用“圆角平面轮廓拉伸 + 斜顶楔形切除 + 内轮廓 R−t 偏置切除”构建，保证四角壁厚恒定，也避免“外圆角切穿薄壁”的常见问题。
- 内腔是开放顶面，前、后壁的隔板槽从顶缘开口，隔板可整体取出。
- 钥匙孔加强台在背板内侧，盒背贴墙；螺钉头位于盒内，不占墙面间隙。
- STEP 导出前显式设置 `Part.setStaticValue("write.surfacecurve.mode", 1)`：FreeCAD 默认不写 pcurves，斜切圆柱面在 STEP 回读时会触发 `BOPAlgo_InvalidCurveOnSurface`；写入 pcurves 后 STEP 能通过严格 B-Rep 检查。
- 主体是一个 `Part::Feature`；FCStd 中另有 `Divider_1` / `Divider_2` 两个放置到位的隔板对象，方便直接查看装配关系。

## 校验结果（2026-11-27）

```text
[DOC] WallStorageBox (3 objects)
  WallStorageBox: valid=True, solids=1, vol=103723.259 mm³, bbox=160 × 90 × 75
  Divider_1/2  : valid=True, solids=1, vol=9470.066 mm³, bbox=2.20 × 87.20 × 70.33
[STEP] wall_storage_box.step: valid=True, solids=1, 328 faces / 900 edges, B-Rep check OK
[STEP] divider.step:         valid=True, solids=1, 54 faces / 156 edges, B-Rep check OK
[STL]  wall_storage_box.stl: 3160 facets, isSolid=True
[STL]  divider.stl:          236 facets, isSolid=True
[FCSTD] Document.xml + GuiDocument.xml + thumbnails/Thumbnail.png
[PASS] Script executed cleanly and all geometry/export checks passed.
```

## 可继续扩展

- 将隔板改成不同高度的笔筒/工具插架；
- 增加盖子或防尘前挡；
- 把钥匙孔换成 French cleat（法式挂条）或洞洞板挂钩；
- 在正面增加姓名/用途标签的凹槽或浮雕。

---

本项目按 [`Skill/freecad-python-modeling`](../Skill/freecad-python-modeling/SKILL.md) 的 FreeCAD 1.1.4 规范构建，并使用其 `run_and_validate.py` 完成自动校验。
