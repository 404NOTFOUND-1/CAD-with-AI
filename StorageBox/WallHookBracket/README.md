# WallHookBracket 壁挂挂钩

为 [WallStorageBox](../WallStorageBox/README.md)（**160 × 90 × 75 mm**，长度已由 200 缩短）设计的贴墙挂板。**不改变盒背的钥匙孔接口**，直接利用原有的两个 M4 钥匙孔挂装；挂板同步缩短为 **130 mm**，并加入六边形镂空，体积由 70.6 cm³ 降到 52.3 cm³。

挂板用 4 颗 M4 沉头螺钉固定在墙上，正面两个蘑菇形挂钩与盒背钥匙孔对位；把盒子抬起、推入、下移约 **14 mm** 即可挂住。挂板 130 mm 宽，左右各留约 15 mm，仍完全藏在 160 mm 盒背后。

<img src="output/wall_hook_bracket_assembly.png" width="720" alt="挂板与收纳盒装配半剖示意">

<img src="output/wall_hook_bracket_preview.png" width="720" alt="壁挂挂钩零件预览">

> 装配图是沿深度方向切开一半的**半剖示意**，便于看到挂钩与钥匙孔的咬合；两块隔板也随剖切显示。实际挂板藏在盒背后，正面看不到。

装配预览和 `.FCStd` 都已包含原收纳盒的两块隔板：`Divider_1`、`Divider_2`，位置与 WallStorageBox 项目一致。

## 工作原理

收纳盒背面的钥匙孔参数（来自 WallStorageBox 项目）：

| 盒背接口 | 数值 |
| --- | --- |
| 两钥匙孔中心距 | 110 mm |
| 钥匙孔 x 位置（160 mm 盒） | 25.0 / 135.0 |
| 入口圆孔 | Ø9.0 |
| 窄槽宽 | 4.6 mm |
| 槽顶到盒底 | 61.0 mm |
| 背板 + 加强台总厚（钥匙孔隧道） | 5.4 mm |
| 加强台高度范围 | z = 37.0…68.0 |

挂板的对位逻辑：

1. 挂钩杆 Ø4.0 穿过 4.6 mm 窄槽，单边约 0.3 mm 间隙；
2. 挂钩头 Ø8.0 小于 Ø9 入口，可穿入盒内；但大于 4.6 窄槽，所以盒子外拉时会被挡住；
3. 挂钩头肩部到挂板正面 5.6 mm = 5.4 mm 隧道 + 0.2 mm 间隙，盒子挂上后几乎贴住挂板；
4. 挂钩中心在槽顶下方一个杆半径：61 − 2 = **59 mm**，所以盒子从对位位置下移 **14 mm** 后，槽顶正好压在 Ø4 杆上。

## 主要尺寸（mm）

| 项目 | 数值 |
| --- | --- |
| 挂板外形 | **130.0 × 56.0 × 8.0** |
| 挂板圆角 | R10 |
| 挂钩数量 / 中心距 | 2 / **110.0** |
| 挂钩中心位置 | 距板底 45.0，距板顶 11.0，距左右边缘各 10.0 |
| 挂钩杆 / 头 | Ø4.0 / Ø8.0 × 2.0 |
| 头部导入倒角 | 0.8 × 45° |
| 挂钩总凸出挂板正面 | **7.6** |
| 头肩到挂板正面 | **5.6** |
| 挂板固定 | 4 × M4 沉头螺钉，沉孔 Ø9.5，孔 Ø4.5；横向中心距 80，纵向 28 |
| 挂板镂空 | 10.0 六边形，4.0 筋，10.0 边框（中下 + 上部两区） |
| 盒子下滑量 | **14.0** |
| 挂板体积 | **≈ 52.3 cm³**（160 mm 版原 70.6，缩短 + 镂空后 −25.9%） |

挂板尺寸 130 × 56 mm，藏在 160 × 75 mm 的盒背后；挂板顶边（装配后）在盒顶下方约 5 mm，正面和侧面都看不到。

## 文件结构

```text
WallHookBracket/
├─ README.md
├─ specs/
│  └─ wall_hook_bracket.json      # 盒背接口 + 挂板尺寸
├─ scripts/
│  ├─ wall_hook_bracket.py        # 参数化建模、装配、导出与预览
│  └─ common_export.py            # FreeCAD 隐藏 GUI/导出公共助手
└─ output/
   ├─ wall_hook_bracket.step      # 挂板精确 B-Rep（打印方向）
   ├─ wall_hook_bracket.stl       # 挂板打印网格
   ├─ wall_hook_bracket.FCStd     # 挂板 + 收纳盒 + 两块隔板装配视图
   ├─ wall_hook_bracket_preview.png
   └─ wall_hook_bracket_assembly.png
```

## 生成与校验

生成挂板、装配视图和预览图：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "E:\MyProjects\FreeCAD\AI_Projects\WallHookBracket\scripts\wall_hook_bracket.py" --out-dir "E:\MyProjects\FreeCAD\AI_Projects\WallHookBracket\output"
```

运行 Skill 校验器：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "E:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" "E:\MyProjects\FreeCAD\AI_Projects\WallHookBracket\scripts\wall_hook_bracket.py" --out-dir "E:\MyProjects\FreeCAD\AI_Projects\WallHookBracket\output" -- --out-dir "E:\MyProjects\FreeCAD\AI_Projects\WallHookBracket\output"
```

> 校验器进程没有活动的 3D 视图时，脚本会跳过预览渲染并保留已有 `.FCStd`，不会覆盖带颜色/视角的装配文件；先执行生成命令，再执行校验命令。

## 打印建议

- **方向**：挂板背面（无挂钩的一面）贴打印平台，两个挂钩朝上；**不需要支撑**。
- **参数**：0.4 mm 喷嘴、0.2 mm 层高、4 圈外墙、40% gyroid 填充；挂钩头部下方是 2 mm 环形悬垂，正常桥接即可。
- **材料**：推荐 PETG（韧性好、抗蠕变）；PLA 可用于轻载。
- **加强**：如果装载较重（> 3 kg），把外墙加到 5 圈、填充 50%，或改用金属挂板；打印后先挂空盒试滑，确认不紧不晃再加载。
- 挂板体积约 52.3 cm³，按上述参数材料用量约 30–38 g（以切片软件为准）。

## 安装说明

1. **定高度**：挂板底边 = 盒子最终底边 + **14 mm**。例如想让盒底离地 1200 mm，就把挂板底边定在 1214 mm。
2. **固定挂板**：用 4 颗 M4 × 40–50 mm 沉头木螺钉 + 墙塞，按 130 × 56 mm 板上的四孔固定（横向 80 mm、纵向 28 mm）；确保水平、挂板背面贴实墙面。
3. **挂盒**：把盒子抬起，直到盒底与挂板底边齐平（此时盒背两个 Ø9 入口正好对准两个 Ø8 挂钩头），向墙侧推入，然后**下移约 14 mm**，直到槽顶落到 Ø4 杆上。
4. **检查**：轻拉盒子确认挂钩头已经进到盒内、挂板不晃；再放物品。
5. **取下**：上推约 14 mm，向外拉即可。

## 设计要点

- 挂钩杆做成**直杆 Ø4.0**，没有做根部扩大：盒背钥匙槽只有 4.6 mm 宽，任何大于 4.6 mm 的根部台阶都会在槽内与盒壁干涉（初版 Ø6 根部做过干涉检查，已修正为直杆）。
- 挂钩头 Ø8.0 与入口 Ø9.0 留 0.5 mm 单边间隙；杆 Ø4.0 与槽 4.6 留 0.3 mm 单边间隙，适合 FDM 打印。
- 挂板厚度 8 mm，4 颗 M4 沉头螺钉；M4 沉头头部约 Ø8.4，Ø9.5 沉孔可完全沉入，不会顶住盒背。
- 挂板四角 R10，避免尖角；挂板顶边比盒顶低约 5 mm，正常视角完全隐藏。
- 镂空只在中下部与上部两个低应力区：四周留 10 mm 实体边框，挂钩根部和 4 个沉孔周围留约 15 mm 实体；10 mm 六边形孔配 4 mm 筋，8 mm 板厚，不切断“挂钩 → 上/下墙螺钉”的主要传力带。
- 装配图中盒子沿深度切掉一半，两块隔板也同步剖切，仅用于展示挂钩、钥匙孔和隔板的位置关系；实际使用不需要切盒，FCStd 中的盒体和隔板是完整件。

## 轻量化与强度

| 项目 | 原体积 | 现体积 | 变化 |
| --- | ---: | ---: | ---: |
| 挂板（160 → 130 + 镂空） | 70.6 cm³ | **52.3 cm³** | −25.9%（含缩短） |
| 130 mm 挂板（无镂空 → 镂空） | 57.1 cm³ | **52.3 cm³** | −8.5%（纯镂空） |
| 盒体（200 → 160 + 镂空） | 132.0 cm³ | **103.7 cm³** | −21.4%（含缩短） |
| 160 mm 盒体（无镂空 → 镂空） | 110.2 cm³ | **103.7 cm³** | −5.9%（纯镂空） |
| 单块隔板 | 10.7 cm³ | **9.47 cm³** | −11.5% |
| 合计（盒体 + 2 隔板 + 挂板） | 224.0 cm³ | **174.9 cm³** | −21.9% |

- 挂板保留完整的 10 mm 周边框、挂钩根部和螺钉沉孔实体区；孔只开在两个低应力区，筋宽 4 mm。
- 盒体镂空集中在前后/侧壁和隔板，背板、底板承力带、顶部翻边和四角保持实体；底板浅蜂巢只做 1.2 mm 深，留 1.8 mm。
- 长度缩短是主要减重来源；在各自长度上，镂空再减 5.9–11.5%。未做定量 FEA，首次使用建议先空载/轻载试挂。

## 校验结果（2026-11-27）

```text
[DOC] WallHookBracket (4 objects)
  WallHookBracket: valid=True, solids=1, vol=52279.222 mm³, bbox=130 × 56 × 15.6
  StorageBox     : valid=True, solids=1, vol=103723.259 mm³, bbox=160 × 90 × 75（装配参考）
  Divider_1/2    : valid=True, solids=1, vol=9470.066 mm³ each, bbox=2.20 × 87.20 × 70.33
[STEP] wall_hook_bracket.step: valid=True, solids=1, 70 faces / 194 edges, B-Rep check OK
[STL]  wall_hook_bracket.stl: 8800 facets, isSolid=True
[FCSTD] Document.xml + GuiDocument.xml + thumbnails/Thumbnail.png
[PASS] Script executed cleanly and all geometry/export checks passed.
```

另外做了**实体干涉检查**：把挂板放到装配位置、盒子放到挂装位置，两者 `common()` 体积为 **0.0 mm³**，说明 Ø4 杆、Ø8 头和钥匙槽/加强台之间没有过盈。隔板位于盒内，不与挂板接触。

## 适用前提

- 目标盒是当前 [WallStorageBox](../WallStorageBox/README.md) 的 **160 × 90 × 75** 版本，钥匙孔参数为 110 / Ø9 / 4.6 / 5.4；
- 墙面平整、垂直，墙塞和螺钉按实际墙体承载选择；
- 建议载荷：PETG 约 ≤ 5 kg、PLA 约 ≤ 3 kg（含盒内物品），并确保墙塞可靠；超过此范围建议使用金属挂板或增加安全绳。

如果以后修改盒子的钥匙孔间距、入口直径、槽宽或背板厚度，只需同步修改 [`specs/wall_hook_bracket.json`](specs/wall_hook_bracket.json) 的 `interface` 字段，脚本会重新校验配合并自动调整挂钩高度。
