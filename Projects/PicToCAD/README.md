# PicToCAD

从二维 CAD 工程图纸（图片 / PDF）自动解析几何尺寸与特征参数，并通过 FreeCAD 1.1.4 Python 脚本构建三维模型、校验拓扑有效性及导出工程文件。

## 目录结构

```text
PicToCAD/
├── README.md
├── drawings/               # 存放待识别的 CAD 图纸（.png / .jpg / .pdf）
├── specs/                  # 存放从图纸解析出的结构化参数 JSON
│   └── spec_template.json
├── scripts/                # 存放公共导出工具及各零件 FreeCAD 建模脚本
│   └── common_export.py
└── output/                 # 存放导出的 .step / .stl / .FCStd 成品文件
```

## 标准工作流程（4 步）

1. **导入图纸**
   将 CAD 工程图纸（`.png` / `.jpg` / `.pdf`）放入 `drawings/` 目录，或在对话中直接上传图纸。
2. **解析尺寸与特征参数**
   识别视图关系（主视图 / 俯视图 / 左视图 / 剖视图）、单位（默认 `mm`）、定位基准与所有孔/槽/倒角/阵列尺寸，将结果整理到 `specs/<part_name>.json`（格式参考 `specs/spec_template.json`），并对模糊或缺失尺寸标注假设以便确认。
3. **编写参数化建模脚本**
   依据 `specs/<part_name>.json` 与 `E:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling` 规范，在 `scripts/` 下生成可复用、无头安全的 FreeCAD Python 脚本（优先复用 `scripts/common_export.py`）。
4. **运行校验与导出**
   使用本地 FreeCAD `1.1.4` 解释器及 Skill 自带校验器运行脚本，确认几何有效性并输出 `.step`、`.stl` 与可直接双击查看的 `.FCStd` 至 `output/`：

   ```powershell
   & "D:\SOFTWARE\FreeCAD\bin\python.exe" "E:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" "E:\MyProjects\FreeCAD\AI_Projects\Projects\PicToCAD\scripts\<part_name>.py" --out-dir "E:\MyProjects\FreeCAD\AI_Projects\Projects\PicToCAD\output" -- --out-dir "E:\MyProjects\FreeCAD\AI_Projects\Projects\PicToCAD\output"
   ```
