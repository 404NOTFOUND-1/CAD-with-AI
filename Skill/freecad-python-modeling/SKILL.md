---
name: freecad-python-modeling
description: >-
  Use this skill when generating, editing, debugging, or validating FreeCAD
  Python 3D modeling scripts (Part, PartDesign, Sketcher), converting 3-view CAD
  drawings into parametric 3D models (PicToCAD), exporting .step, .stl, or
  GUI-ready .FCStd deliverables in FreeCAD 1.1.4, and rendering design preview
  images (shaded isometric views, true cross-sections, before/after A-B sheets).
  当用户需要编写、修改、调试 FreeCAD Python 参数化建模脚本，将 CAD 三视图工程图纸
  转换为三维模型，执行无头运行、几何校验并导出 .step / .stl / .FCStd 模型，或需要
  把模型渲染成等轴测/剖面/改版前后对比的预览图时使用此技能。
---

# FreeCAD Python 参数化建模指南（FreeCAD 1.1.4）

用于编写、运行并校验可复现的 FreeCAD Python 3D 建模脚本，标准输出 `.step` 与 `.stl` 工程文件，
并渲染等轴测/剖面/改版对比预览图。

## 环境与交付要求

- **FreeCAD 版本**：`1.1.4`（内嵌 Python `3.11.14`）
- **安装根目录**：`D:\SOFTWARE\FreeCAD`
- **无头 Python 解释器**：`D:\SOFTWARE\FreeCAD\bin\python.exe`（或 `D:\SOFTWARE\FreeCAD\bin\freecadcmd.exe`）
- **必选交付格式**：每个建模脚本必须同时导出 `.step`（精确 B-Rep 实体，供 CAD 交换）和 `.stl`（三角网格，供切片/3D 打印）
- **推荐交付物**：`preview/` 下的设计预览图（等轴测渲染 + 真实剖面，或改动前后的 A/B 对比图），由 [render_preview.py](./scripts/render_preview.py) 生成，供用户"一眼确认"形状与改动量
- **默认单位**：毫米（`mm`）、角度为度（`deg`，`MeshPart.meshFromShape` 的 `AngularDeflection` 等注明为弧度的 API 除外）
- **预览图依赖**：`Pillow`（本机 FreeCAD `1.1.4` 自带 `12.0.0`；缺失时 `pip install pillow`）。若只用 STL/3MF 输入，任何带 Pillow 的 Python 都能跑；STEP 输入必须用 FreeCAD 的解释器

> [!NOTE]
> 在外部独立脚本中直接用 `D:\SOFTWARE\FreeCAD\bin\python.exe` 执行时，若脚本也可能被复制到其他路径或由系统 Python 尝试加载，请在导入 `FreeCAD` 前注入 `os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")` 到 `sys.path`。

## 标准建模工作流

### 1. 明确需求与建模范式
在动手写代码前先确定关键尺寸、原点与坐标朝向（默认 `Z` 轴向上），并选择合适的建模工作台：
- **`Part` 工作台（CSG / B-Rep）**：适合箱体/圆柱/扫掠/放样、复杂布尔运算、脚本批量生成、截面剖切（`section`）与数学曲面。无拓扑历史依赖，无头执行最稳健。
- **`PartDesign` + `Sketcher`（特征树参数化）**：适合标准机械零件（基体拉伸 `Pad`、挖槽 `Pocket`、打孔 `Hole`、圆周/线性阵列 `PolarPattern` / `LinearPattern`、特征倒角/圆角）。方便后续在 FreeCAD GUI 中双击草图修改参数。

### 2. 编写结构化、无头安全（Headless-Safe）的脚本
遵循以下结构模板：
1. **环境引导**：在脚本顶部将 FreeCAD `bin` 目录加入 `sys.path`（若尚未在 `sys.path` 中）。
2. **集中参数字典 `PARAMS`**：将所有尺寸、倒角半径、导出偏转公差放在文件顶部的 `PARAMS` 中，禁止硬编码分散数字。
3. **CLI 参数与输出目录**：支持 `--out-dir`（如默认 `./output`），并在写入前调用 `os.makedirs(out_dir, exist_ok=True)`。
4. **文档初始化与清理**：使用 `App.activeDocument()` 或 `App.newDocument(name)`；若复用已有文档，先清理旧对象，避免重名冲突。
5. **GUI 守卫**：绝不无条件 `import FreeCADGui` 或调用 `Gui.SendMsgToActiveView("ViewFit")`，必须放在 `if getattr(App, "GuiUp", False):` 保护块内，保证脚本既可在 `freecad.exe` 宏窗口运行，也可在 `python.exe` 无头验证。

### 3. 遵循 FreeCAD 1.1.4 API 规范
- **草图附着**：使用 `sketch.AttachmentSupport = [(plane, "")]` 与 `sketch.MapMode = "FlatFace"`（FreeCAD 1.0+ 已废弃旧版 `Support` 属性）。
- **查找基准面/轴**：通过 `[o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane"][0]` 按 `Role` 查找，不要硬编码 `OriginFeatures[3]` 或 `"XY_Plane001"`。
- **几何特征选择（防拓扑命名脆弱）**：倒圆角/倒角选边时，优先通过边的中点坐标、方向向量、曲线类型或长度等几何谓词筛选，不要盲猜 `"Edge12"`。
- **特征顺序与布尔余量**：圆角（Fillet）与倒角（Chamfer）放在最后执行；用于布尔切除（`cut`）的工具体应在拉伸/穿透方向多留 `0.5~1.0 mm` 余量，避免共面退化。
- **重建文档**：特征修改完成后必须显式调用 `doc.recompute()`，再检查 `Shape.isValid()` 与导出。

### 4. 导出 `.step` 与 `.stl`（及可选 `.FCStd`）
- **导出对象选择**：导出最终成品实体（如 `PartDesign` 场景下导出 `body` 对象，而非中间隐藏特征或草图；`Part` 场景下导出最终布尔结果对象）。
- **`.step` 导出**：`Part.export([final_obj], step_path)`。
- **`.stl` 导出**：推荐使用 `MeshPart.meshFromShape` 控制网格精度（3D 打印推荐 `LinearDeflection=0.05`，`AngularDeflection=0.1` rad，`Relative=False`），再 `mesh.write(stl_path)`。
- **`.FCStd` 导出（可选）**：若同时导出 `.FCStd` 供用户直接在 FreeCAD GUI 中双击查看，必须在 `newDocument()` 前通过 `FreeCADGui.showMainWindow()` + `hide()` 初始化隐藏 GUI，并在 `doc.recompute()` 后调整视角再 `saveAs()`，确保写入 `GuiDocument.xml` 与相机视图（详见 [API 参考](./references/freecad-1.1-api.md) 与 [避坑指南](./references/pitfalls-and-best-practices.md)）。

### 5. 运行脚本并自动校验（必做）
每次生成或修改脚本后，必须调用本地 FreeCAD 1.1.4 解释器运行自带校验脚本，确认无报错、几何有效且 `.step` / `.stl`（及可选 `.FCStd`）均可重新读回：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "<skill-dir>\scripts\run_and_validate.py" "<your_script.py>" --out-dir "<out_dir>" -- --out-dir "<out_dir>"
```

校验通过标准：
- 退出码为 `0`；
- 文档内无 `Invalid` / `Error` 状态对象；
- 目标实体 `Shape.isValid() == True`，`check(True)` 无 B-Rep 拓扑错误，体积与包围盒符合设计预期；
- 生成的 `.step`（经 `Part.read` 验证）与 `.stl`（经 `Mesh.Mesh` 验证，`CountFacets > 0`）文件存在、非空且几何完整；若生成了 `.FCStd`，需同时包含 `Document.xml` 与 `GuiDocument.xml`。

### 6. 生成设计预览图（推荐）

导出文件只能说明"几何有效"，说明不了"长什么样、改了多少"。每次交付（或每次按用户反馈改模型）都用
[render_preview.py](./scripts/render_preview.py) 生成预览图到 `preview/`，用图像向用户确认形状与改动量：

```powershell
# 单件：等轴测渲染 + 真实剖面（y=0），带外形尺寸
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "<skill-dir>\scripts\render_preview.py" `
    "output\part.stl" --out-dir "preview" --views iso --section y0 --dims `
    --title "零件名 Ø24 × 18" --note "剖切面 y=0，单位 mm"

# 改版前后：A/B 对比图（剖面叠加 + 等轴测并排 + 自动标注尺寸差）
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "<skill-dir>\scripts\render_preview.py" `
    "output\part_v2.stl" "output\part_v1.stl" --out-dir "preview" --section y0 --dims `
    --label-a "上一版：总高 23.0" --label-b "本版：总高 18.0" --note "灰细线 = 上一版轮廓"
```

要点：
- 剖面是**真实几何**（三角面与切平面求交 → 焊接成闭环 → 填充/挖孔），不是示意线；
- A/B 模式会自动把两件按"最低点对齐"归一化，并打印高度差（`Δ`），便于核对"只改了哪里"；
- `--dims` 标注的是视图内实测包围尺寸，复杂功能标注（配合间隙、螺纹等）请在建模脚本里用 PIL 二次绘制或直接口头说明；
- 详细参数与取舍见 [设计预览图渲染](./references/preview-rendering.md)。

## 设计预览图（render_preview.py）

脚本化出图，不依赖 GUI。输入 `.stl` / `.3mf` / `.step`，输出 PNG：

| 能力 | 说明 |
| --- | --- |
| `iso` / `front` / `side` / `top` | 正交投影 + 背面剔除 + 画家算法着色（两盏灯、2× 超采样抗锯齿），无 OpenGL 依赖 |
| `--section y0\|x0\|z<值>` | 真实截面图：交点焊接成闭环、外环填色、内环挖白，可 `--dims` 标注实测尺寸 |
| 双输入 A/B | 左剖面叠加（前一版画灰细线）+ 右等轴测并排 + 自动标注高度差 |
| `--dims` / `--title` / `--note` / `--label-a/b` | 尺寸线、标题、脚注、双面板标题；中文缺字时自动回退英文（`--lang en` 可强制） |
| `--ss` / `--size` / `--edges` | 超采样倍数、出图尺寸、是否画三角边（技术线稿风） |

推荐约定的输出命名：单件用 `<part>_iso.png` / `section.png`，改版对比用 `compare_section.png` / `compare_iso.png`，
全部落在项目 `preview/` 下并在 `README.md` 里引用。

## PicToCAD 工作流（CAD 三视图转三维模型）

当任务是根据二维 CAD 工程图构建三维模型时，**必须严格按以下三步顺序执行**（详细操作规范见 [PicToCAD 工作流详则](./references/pic-to-cad-workflow.md)）：

### 第一步：上传三视图 CAD 图纸与参数汇总（必须经用户确认）
1. **检查图纸要求**：输入图纸需为三维模型的**三视图形式**（如主视、俯视、左/右视图，建议附带等轴测图）且包含各项尺寸与几何参数标注；若缺视图或关键标注不清，先请用户补充。
2. **归档与解析**：将图纸保存至项目 `drawings/`，梳理视图投影关系、基准坐标系（默认主轴或底面中心为原点、`+Z` 向上）及加/减料特征。
3. **汇总已知与未知参数（停顿关口）**：第一步结束时**禁止直接建模**，必须分两部分向用户汇报并等待修改或补充：
   - **已知参数**：按特征模块列出已识别的确定尺寸与单位（默认 `mm`）；
   - **未知参数与待确认项**：列出字母变量（如 `A`、`B`、`C`、`D`）、缺失尺寸及几何假设（如对称关系、切缝/通孔贯通范围）。

### 第二步：构建三维模型
1. **写入参数 JSON**：将用户确认/修改后的参数保存为 `specs/<part_name>.json`（结构参考 [spec_template.json](./resources/spec_template.json)），使后续单参数修改只需改 JSON 重跑即可联动更新。
2. **编写参数化建模脚本**：在 `scripts/<part_name>.py` 读取该 JSON 构建模型（建议采用“先加料融合、后统一钻孔/切槽”的布尔顺序，相切轮廓用精确切点闭合拉伸，减料穿透延伸 `0.5~2.0 mm` 防共面退化）。
3. **导出工程文件**：复用 [common_export.py](./scripts/common_export.py) 的 `init_hidden_gui()` 与 `export_deliverables()`，导出 `.step`、`.stl` 与含 `GuiDocument.xml` 的 `.FCStd` 至 `output/`。

### 第三步：校验结果
使用本地 FreeCAD `1.1.4` 运行 [run_and_validate.py](./scripts/run_and_validate.py)，确认全部通过后方可交付：
- 退出码 `0`、无 `Invalid/Error` 对象、`Shape.isValid() == True`、`check(True)` 无错、`solids == 1`；
- 实测包围盒长宽高与图纸理论尺寸一致；
- `.step`（`Part.read` 有效）、`.stl`（`isSolid=True`）、`.FCStd`（`hasDoc=True, hasGuiDoc=True, hasThumbnail=True`）均验证通过；
- 用 [render_preview.py](./scripts/render_preview.py) 出 `preview/` 预览图（等轴测 + 与图纸同方向的剖面），随交付一并给出。

## 参考文档与模板资源

- **PicToCAD 图纸转三维指南**：[PicToCAD 工作流详则](./references/pic-to-cad-workflow.md)
- **API 速查（已针对本机 1.1.4 验证）**：[FreeCAD 1.1.4 Python API 参考](./references/freecad-1.1-api.md)
- **避坑指南与工程规范**：[常见问题与最佳实践](./references/pitfalls-and-best-practices.md)
- **设计预览图使用说明**：[设计预览图渲染](./references/preview-rendering.md)
- **结构化参数 JSON 模板**：[spec_template.json](./resources/spec_template.json)
- **自动运行与几何校验工具**：[run_and_validate.py](./scripts/run_and_validate.py)
- **设计预览图渲染器**：[render_preview.py](./scripts/render_preview.py)
- **公共导出助手（含隐藏 GUI 保存 `.FCStd`）**：[common_export.py](./scripts/common_export.py)
- **可运行示例模板**：
  - [Part B-Rep 参数化支架](./examples/part_parametric_bracket.py)（布尔运算、几何谓词选边倒圆角）
  - [PartDesign + Sketcher 法兰盘](./examples/partdesign_flange.py)（草图约束、通孔挖槽、`PolarPattern` 圆周阵列、倒角）
  - [双圆柱与 X/Z 多平面剖切轮廓](./examples/section_slicing_cylinders.py)（`Part::Cylinder`、`Part::Box` 切割阵列与 `Shape.section()` 轮廓提取）
- **外部参考资料**：
  - 官方 Python 脚本教程：<https://wiki.freecad.org/Python_scripting_tutorial/zh-cn>
  - 基础脚本案例参考：<https://www.cnblogs.com/tuoqi/articles/18844254>
