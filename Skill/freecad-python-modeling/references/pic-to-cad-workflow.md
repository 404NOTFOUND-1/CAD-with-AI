# PicToCAD 工作流详则（CAD 三视图转 FreeCAD 三维模型）

本指南规范从**二维 CAD 三视图图纸**到**可复现 FreeCAD 1.1.4 三维模型**的三步标准流程，适用于机械零件、连接支架、法兰及带参数变量的工程图复现。

---

## 第一步：上传 CAD 三视图图纸并汇总参数（停顿关口）

### 1.1 图纸输入要求
- 必须提供三维模型的**三视图形式**（如主视图、俯视图、左/右视图，建议附等轴测立体图用于消除遮挡歧义），且图面包含清晰的尺寸与几何参数标注（如直径 `Ø`、半径 `R`、中心距、孔深、槽宽、切线关系等）。
- 若用户上传的是单视图、无尺寸草图或关键截面缺失，需先明确指出缺失信息并请用户补充后再建模。

### 1.2 图纸解析检查清单
1. **归档图纸**：将图纸保存至项目 `drawings/<part_name>.<ext>`（如 `png` / `jpg` / `pdf`）。
2. **视图对齐与投影关系**：确认主视（X-Z）、俯视（X-Y）、左/右视（Y-Z）投影对应关系与对称轴线。
3. **建立统一基准坐标系**：通常以主回转轴线或主基体底面中心作为 `(0, 0, 0)`，`+Z` 向上。
4. **拆分实体与特征**：梳理基础主体（圆筒、底板等）、加料特征（耳板、叉臂、加强筋）与减料特征（中心孔、安装孔、切缝、U 型槽、倒角/圆角）。

### 1.3 第一步结束输出规范（必须由用户确认）
第一步结束时**严禁直接开始写建模脚本**，必须向用户输出结构清晰的汇总报告，分为以下两栏并等待用户修改或补充：
- **已知参数**：按特征模块（主体、耳板、槽/孔、加强筋等）列出已读出的确定数值与单位（默认 `mm`）。
- **未知参数与待确认项**：
  1. 图面中的字母变量或缺失尺寸（例如 `A`、`B`、`C`、`D`）；
  2. 需要确认的几何假设（如：特征是否关于中心面上下/左右对称、切缝/通孔是否全高贯通、未注圆角是否保留直角等）。

---

## 第二步：构建三维模型

拿到用户确认与补充的参数后，按以下顺序构建参数化模型：

1. **固化结构化参数 JSON**
   - 参考 [spec_template.json](../resources/spec_template.json) 将确认后的所有参数写入 `specs/<part_name>.json`（包含 `parameters`、`bounding_box_mm`、`base_geometry`、`features`、`assumptions_or_ambiguities` 与 `export` 配置）。
   - 后续用户微调单个参数（如修改 `A` 外径）时，只需更新该 JSON 并重跑脚本即可联动重建。
2. **编写 JSON 驱动的参数化脚本**
   - 在 `scripts/<part_name>.py` 中读取 `specs/<part_name>.json`（支持 `--spec` 与 `--out-dir` 命令行参数）。
   - **稳健布尔顺序**：**先加料融合、后统一钻孔/切槽**。
     - 相切外轮廓（如圆筒外圆与端头圆弧之间的公切线）应精确解析切点坐标后构造单一闭合 `Part.Wire` -> `Part.Face` -> `extrude()`，避免多体相切边退化。
     - 插入圆柱/弧面的肋板、耳板应向内多延伸 `1~2 mm` 进入母体内部，再由最终的中心通孔/切槽布尔切除（`cut`），避免共面或悬空缝隙。
     - 所有通孔与切缝工具体在穿透方向两端各延长 `0.5~2.0 mm`，杜绝共面残留薄片。
3. **复用标准导出工具**
   - 在创建文档前调用 [common_export.py](../scripts/common_export.py) 的 `init_hidden_gui()`，建模完成后调用 `export_deliverables()`，将 `.step`、`.stl` 及包含 `GuiDocument.xml` 与缩略图的 `.FCStd` 输出至 `output/`。

---

## 第三步：校验结果

每次生成或修改参数重跑后，必须执行 [run_and_validate.py](../scripts/run_and_validate.py) 进行无头自动化校验：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "<skill-dir>\scripts\run_and_validate.py" "<project>\scripts\<part_name>.py" --out-dir "<project>\output" -- --out-dir "<project>\output"
```

核对以下 4 项均通过后，方可向用户交付结果：
1. **文档与拓扑**：退出码 `0`，无 `Invalid` / `Error` 状态对象，`Shape.isValid() == True`，`check(True)` 无 B-Rep 报错，且 `solids == 1`（单个完整实体，无碎裂多实体）。
2. **包围盒与尺寸复核**：实测 `BoundBox`（`XLength × YLength × ZLength`）与图纸理论计算总长、总宽、总高完全一致（允许三角化网格微米级偏差）。
3. **交换格式校验**：`.step` 可被 `Part.read()` 正常读回且 `isValid() == True`；`.stl` 可被 `Mesh.Mesh()` 读回、`CountFacets > 0` 且 `isSolid() == True`。
4. **GUI 工程文件校验**：若输出了 `.FCStd`，需通过 `[FCSTD]` 检查，确认同时包含 `Document.xml`、`GuiDocument.xml` 与 `thumbnails/Thumbnail.png`，确保用户双击即可居中看到模型。
