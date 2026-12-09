# SlottedBossBracket

由工程三视图（含 B-B 阶梯剖视图）构建的带圆柱凸台腰形槽支架参数化 FreeCAD 1.1.4 项目。

## 主要尺寸参数（单位：`mm`）
- **基板厚度**：`15.0`，**凸台伸出高度**：`20.0`（总高 `35.0`）
- **左下主凸台与孔**：外径 `Ø40`，中心通孔 `Ø20`，基板外圆 `R30`
- **左上耳端与孔**：圆心 `(-5, 40)`，外圆 `R15`，通孔 `Ø15`
- **右上腰形槽与右端**：左圆心 `(45, 40)`，右圆心 `(85, 40)`，槽宽 `12`（`Ø12`），右端外圆 `Ø30`（`R15`）
- **右下过渡圆弧**：`R50`（外切左下 `R30`，平切右端下缘 `Y = 25`）
- **总包围盒**：`130.00 × 85.00 × 35.00 mm`

## 运行与校验命令

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "E:\MyProjects\FreeCAD\AI_Projects\Skill\freecad-python-modeling\scripts\run_and_validate.py" "E:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedBossBracket\scripts\slotted_boss_bracket.py" --out-dir "E:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedBossBracket\output" -- --out-dir "E:\MyProjects\FreeCAD\AI_Projects\Projects\SlottedBossBracket\output"
```
