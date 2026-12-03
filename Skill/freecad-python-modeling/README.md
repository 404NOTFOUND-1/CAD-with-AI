# FreeCAD Python 建模与 PicToCAD Skill 使用及迁移指南

本目录是一个遵循通用 **Agent Skills 规范**（`SKILL.md` + 配套参考/脚本/模板）的 AI Agent Skill，无平台专属依赖，可用于 Antigravity、Claude Code、Codex CLI、Cursor、Gemini CLI 等多种 AI 编程助手。

---

## 一、目录结构说明

```text
freecad-python-modeling/
├── README.md                              # 本文件：跨平台/跨助手部署与迁移说明
├── SKILL.md                               # Skill 主入口规范（含 PicToCAD 三步工作流）
├── references/
│   ├── freecad-1.1-api.md                 # FreeCAD 1.1.4 Python API 速查
│   ├── pic-to-cad-workflow.md             # CAD 三视图转三维模型三步详则
│   ├── preview-rendering.md               # 设计预览图（等轴测/剖面/A-B 对比）使用说明
│   └── pitfalls-and-best-practices.md     # 避坑指南与工程规范
├── resources/
│   └── spec_template.json                 # 图纸解析结构化参数 JSON 模板
├── scripts/
│   ├── common_export.py                   # 公共导出助手（.step / .stl / 带视图 .FCStd）
│   ├── render_preview.py                  # 设计预览图渲染（着色视图 / 真实剖面 / A-B 对比）
│   └── run_and_validate.py                # 无头运行与几何/导出自动校验脚本
└── examples/
    ├── part_parametric_bracket.py         # Part B-Rep 参数化支架示例
    ├── partdesign_flange.py               # PartDesign + Sketcher 法兰盘示例
    └── section_slicing_cylinders.py       # 圆柱与多平面剖切轮廓示例
```

---

## 二、在各主流 AI Agent 编程助手中安装与启用

将整个 `freecad-python-modeling` 文件夹复制到目标助手对应的 `skills` 目录即可生效：

| Agent 编程助手                      | 项目级路径（推荐，随仓库共享）                                                               | 全局路径（本机所有项目生效）                         |
| :---------------------------------- | :------------------------------------------------------------------------------------------- | :--------------------------------------------------- |
| **Antigravity**               | `.agents/skills/freecad-python-modeling/`                                                  | `~/.gemini/config/skills/freecad-python-modeling/` |
| **Claude Code**               | `.claude/skills/freecad-python-modeling/`                                                  | `~/.claude/skills/freecad-python-modeling/`        |
| **Codex CLI**                 | `.agents/skills/freecad-python-modeling/`                                                  | `~/.codex/skills/freecad-python-modeling/`         |
| **Cursor**                    | `.cursor/skills/freecad-python-modeling/`（兼容 `.agents/skills/`）                      | `~/.cursor/skills/freecad-python-modeling/`        |
| **Gemini CLI**                | `.gemini/skills/freecad-python-modeling/`                                                  | `~/.gemini/skills/freecad-python-modeling/`        |
| **GitHub Copilot / Windsurf** | `.github/skills/freecad-python-modeling/` 或 `.windsurf/skills/freecad-python-modeling/` | 参考各自工具文档                                     |

> **不支持 `SKILL.md` 的助手回退方案**：可直接将 [SKILL.md](./SKILL.md) 正文复制到该工具的 `AGENTS.md`、`CLAUDE.md` 或系统提示词/自定义规则中，并保留 `scripts/` 与 `references/` 供其读取和调用。

---

## 三、换电脑 / 换环境时需要修改与检查的内容

### 1. FreeCAD 安装路径适配（推荐通过环境变量免改代码）

本 Skill 默认使用 `D:\SOFTWARE\FreeCAD\bin`。更换电脑或操作系统后，优先设置环境变量 **`FREECAD_BIN`** 指向新机器的 FreeCAD `bin`（或 `lib`）目录，即可让校验与导出脚本自动识别：

- **Windows PowerShell**：
  ```powershell
  $env:FREECAD_BIN = "C:\Program Files\FreeCAD 1.1\bin"
  ```
- **Linux / macOS Bash**：
  ```bash
  export FREECAD_BIN="/usr/lib/freecad/lib"
  ```

如果希望彻底修改默认写死路径，请同步替换以下文件中的 `D:\SOFTWARE\FreeCAD`：

- [SKILL.md](./SKILL.md)（环境说明与校验命令示例）
- [scripts/run_and_validate.py](./scripts/run_and_validate.py)（`FREECAD_BIN` 默认值）
- [scripts/common_export.py](./scripts/common_export.py)（`FREECAD_BIN` 默认值）
- [references/freecad-1.1-api.md](./references/freecad-1.1-api.md)（引导示例路径）
- [references/pic-to-cad-workflow.md](./references/pic-to-cad-workflow.md)（校验命令示例）
- 示例脚本：[part_parametric_bracket.py](./examples/part_parametric_bracket.py)、[partdesign_flange.py](./examples/partdesign_flange.py)、[section_slicing_cylinders.py](./examples/section_slicing_cylinders.py)

### 2. FreeCAD 版本差异

- 本 Skill 所有代码与属性名均基于 **FreeCAD `1.1.4`**（Python `3.11.14`）实测验证。
- 若目标环境为旧版 FreeCAD（如 `0.21`），需注意主要兼容性差异：`SketchObject.AttachmentSupport` 在旧版中为 `Support`；自定义 Python Feature 序列化方法 `dumps()`/`loads()` 在旧版中为 `__getstate__`/`__setstate__`。

### 3. 目标 Agent 的模型能力与权限要求

- **视觉多模态能力**：执行 **PicToCAD 第一步**（识别 CAD 三视图图纸并汇总已知/未知参数）时，需为目标 Agent 选用支持图像理解的多模态模型。
- **终端执行权限**：执行 **PicToCAD 第三步**（运行 FreeCAD Python 脚本与 `run_and_validate.py`）需要 Agent 具备执行本地命令/终端工具的权限。

### 4. 无桌面环境的 Linux 服务器说明

- `.step` 与 `.stl` 导出完全无头运行，不依赖显示服务器。
- 预览图渲染（[render_preview.py](./scripts/render_preview.py)）同样纯 CPU、无 OpenGL/Qt 依赖，
  只需 Pillow；无桌面环境可直接运行。
- 生成可在 FreeCAD GUI 中直接显示模型的 `.FCStd` 需要短暂初始化隐藏 Qt 窗口以写入 `GuiDocument.xml`：
  - 在无桌面环境的 Linux 服务器上，可使用 `xvfb-run -a freecadcmd ...` 或 `xvfb-run -a python ...` 运行；
  - 若无显示服务器且未使用 `xvfb-run`，[common_export.py](./scripts/common_export.py) 中的 `init_hidden_gui()` 会自动捕获异常并安全降级保存，不会中断 `.step` / `.stl` 导出。

### 5. 预览图依赖（Pillow / 中文字体）

- [render_preview.py](./scripts/render_preview.py) 需要 **Pillow**：本机 FreeCAD `1.1.4` 自带 `12.0.0`，
  无需额外安装；其他环境 `pip install pillow` 即可（仅 STL/3MF 输入时，用任意带 Pillow 的 Python 也能跑；STEP 输入必须用 FreeCAD 解释器）。
- 中文字体优先取 `msyh.ttc` / `simhei` / `PingFang` / `Noto Sans CJK` / `WenQuanYi`；
  都缺失时脚本自动把内置文案切换为英文并继续出图，不会中断。

---

## 四、快速环境自检

部署到新工具或新机器后，可运行以下命令验证 FreeCAD 环境与 Skill 校验工具是否工作正常（将临时文件输出到系统临时目录）：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" ".\scripts\run_and_validate.py" ".\examples\part_parametric_bracket.py" --out-dir "$env:TEMP\freecad_skill_check" -- --out-dir "$env:TEMP\freecad_skill_check"
```

看到 `[PASS] Script executed cleanly and all geometry/export checks passed.` 且退出码为 `0` 即表示迁移成功。

预览图渲染器的自检（对刚导出的 STL 出一张等轴测图 + 一张剖面图）：

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" ".\scripts\render_preview.py" `
    "$env:TEMP\freecad_skill_check\parametric_bracket.stl" --out-dir "$env:TEMP\freecad_skill_check\preview" `
    --views iso --section y0 --dims
```

看到 `[out] ... section.png` 与 `[out] ..._iso.png`、退出码 `0`，即表示预览图链路可用。
