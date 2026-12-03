# FreeCAD AI 参数化建模项目集

基于 **FreeCAD 1.1.4** 的参数化 Python 建模、二维工程图转三维模型（PicToCAD）、网格反求重建与 3D 打印零件仓库，配套可复用的 [`Skill/freecad-python-modeling`](Skill/freecad-python-modeling/README.md) Agent Skill（规范文档、API 速查、无头几何校验与预览渲染工具）。

## 项目一览

| 项目 | 说明 | 主要尺寸 / 参数（mm） | 交付物 |
| --- | --- | --- | --- |
| [`ControlKnob`](ControlKnob/README.md) | EC11 / D 形轴参数化控制旋钮，反求自 [`control_knob.3mf`](control_knob.3mf)（含杯口 Ø20 与 D 孔全周入口倒角） | 外径 Ø24.0、总高 18.0、杯口内径 Ø20.0、D 孔 Ø6.2 / 对边 4.7 | `.step` / `.stl` / `.FCStd` / `.3mf` / 剖面对比图 |
| [`StorageBox/WallStorageBox`](StorageBox/WallStorageBox/README.md) | 六边形镂空壁挂收纳盒 + 2 块可拆卸隔板，双 M4 钥匙孔挂装、免支撑 3D 打印 | 160.0 × 90.0 × 75.0（前缘高 45.0、壁厚 2.4、底厚 3.0） | 盒体与隔板 `.step` / `.stl` / `.FCStd` / 预览图 |
| [`StorageBox/WallHookBracket`](StorageBox/WallHookBracket/README.md) | 配套贴墙挂板（六边形镂空、4 × M4 沉头孔、双蘑菇挂钩，与收纳盒 0 干涉） | 130.0 × 56.0 × 8.0（挂钩中心距 110.0、总凸出 7.6） | `.step` / `.stl` / `.FCStd` / 装配半剖图 |
| [`PicToCAD`](PicToCAD/README.md) | 二维工程图纸转三维模型标准工作区与参数模板，含示例零件 `clamp_fork_bracket` | 示例零件包围盒 150.0 × 56.0 × 80.0 | `.step` / `.stl` / `.FCStd` / 模板 JSON |
| [`SlottedBossBracket`](SlottedBossBracket/README.md) | 由工程三视图（含 B-B 阶梯剖视）构建的带圆柱凸台腰形槽支架 | 130.0 × 85.0 × 35.0（基板厚 15.0、凸台高 20.0） | `.step` / `.stl` / `.FCStd` |
| [`projectTEST`](projectTEST/hollow_cylinder.py) | 早期参数化脚本验证用例：交叉菱形镂空圆筒（`hollow_cylinder.py`） | 外径 Ø50.0、内径 Ø30.0、高 25.0 | `.step` / `.stl` / `.FCStd` |
| [`Skill/freecad-python-modeling`](Skill/freecad-python-modeling/README.md) | 通用 Agent Skill：建模规范、PicToCAD 工作流、自动校验器与预览渲染器 | 适配 FreeCAD 1.1.4（Python 3.11） | `SKILL.md` / `scripts/` / `references/` / `examples/` |

## 部分模型预览

| 控制旋钮剖面对比（`ControlKnob`） | 壁挂收纳盒（`WallStorageBox`） | 挂板与收纳盒装配半剖（`WallHookBracket`） |
| :---: | :---: | :---: |
| <img src="ControlKnob/preview/section_compare.png" width="320" alt="控制旋钮剖面对比"> | <img src="StorageBox/WallStorageBox/output/wall_storage_box_preview.png" width="280" alt="壁挂收纳盒预览"> | <img src="StorageBox/WallHookBracket/output/wall_hook_bracket_assembly.png" width="280" alt="挂板与收纳盒装配半剖"> |

## 目录结构

```text
AI_Projects/
├─ .gitignore
├─ README.md
├─ control_knob.3mf                       # ControlKnob 反求工程参考原文件
├─ ControlKnob/                           # EC11 / D 形轴参数化控制旋钮
├─ StorageBox/                            # 壁挂收纳盒与配套挂板（含参考工程 StorageBox.3mf）
│  ├─ WallStorageBox/
│  └─ WallHookBracket/
├─ PicToCAD/                              # 二维图纸转三维参数化工作区（含 clamp_fork_bracket）
├─ SlottedBossBracket/                    # 带圆柱凸台腰形槽支架
├─ projectTEST/                           # 早期参数化验证脚本（hollow_cylinder.py）
└─ Skill/
   ├─ 说明.md                             # 本地环境说明与参考资料
   └─ freecad-python-modeling/            # 跨平台 FreeCAD Python 建模 Agent Skill
```

各独立零件子目录通常遵循统一约定：
- `drawings/`：原始 CAD 工程图纸（`.png` / `.jpg` / `.pdf`）
- `specs/`：结构化尺寸参数（`*.json`）
- `scripts/`：无头安全 FreeCAD Python 建模脚本（`*.py`）
- `preview/`：设计对比图与装配示意图（`.png`）
- `output/`：最终交付物（`.step` / `.stl` / `.FCStd` / `.3mf`）

## 环境要求与快速开始

- **FreeCAD 版本**：`1.1.4`（内置 Python `3.11` 与 `Pillow`）
- **默认解释器路径**：`D:\SOFTWARE\FreeCAD\bin\python.exe`（更换机器或路径时，可设置环境变量 `FREECAD_BIN` 指向 FreeCAD 的 `bin` 或 `lib` 目录）

```powershell
# 1. 运行单个零件的参数化建模与导出（以 ControlKnob 为例）
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "ControlKnob\scripts\control_knob.py" --out-dir "ControlKnob\output"

# 2. 使用 Skill 自动校验器执行几何有效性、B-Rep 与 STEP/STL/FCStd 回读检查
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "Skill\freecad-python-modeling\scripts\run_and_validate.py" `
    "ControlKnob\scripts\control_knob.py" --out-dir "ControlKnob\output" -- --out-dir "ControlKnob\output"

# 3. 为任意导出模型生成等轴测图与真实剖面预览图
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "Skill\freecad-python-modeling\scripts\render_preview.py" `
    "SlottedBossBracket\output\slotted_boss_bracket.stl" --out-dir "SlottedBossBracket\preview" --views iso --section y0 --dims
```

## 标准建模工作流与交付物约定

1. **参数整理（`specs/*.json`）**：从工程图纸或参考网格提取尺寸与基准约定，写入 JSON 参数表，方便无改代码复现与调参。
2. **脚本建模（`scripts/*.py`）**：使用 FreeCAD `Part` / `PartDesign` 编写参数化建模脚本，并在无头模式下导出高精度 B-Rep（`.step`）、打印网格（`.stl`）与带视图的工程文件（`.FCStd`）。
3. **自动校验（`run_and_validate.py`）**：验证实体数量、`isValid()`、`check(True)`、STEP 回读与 STL 闭合性。
4. **预览与文档（`render_preview.py` + `README.md`）**：渲染等轴测/剖面图并记录打印与装配参数。仓库默认在 `.gitignore` 中保留 `output/` 交付物和 `preview/` 示意图，仅忽略 Python 字节码与 FreeCAD 自动备份文件（`*.FCBak`、`*.FCStd1` 等）。
