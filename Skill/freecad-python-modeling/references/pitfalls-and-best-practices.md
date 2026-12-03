# FreeCAD 1.1.4 脚本编程避坑指南与最佳实践

## 1. FreeCAD 1.0 / 1.1 版本迁移避坑

1. **`Sketch.AttachmentSupport` 替代 `Sketch.Support`**
   - 旧版（0.21 及之前）写法 `sk.Support = [(plane, "")]` 在 1.0/1.1 中已迁移为 `sk.AttachmentSupport = [(plane, "")]`。
2. **自定义 Python Feature 序列化方法改名**
   - 因底层升级至 Python 3.11+，自定义 `FeaturePython` 代理类必须使用 `def dumps(self):` 与 `def loads(self, state):`，不再使用 `__getstate__` / `__setstate__`。
3. **Origin 平面不要按数组下标或硬编码名称查找**
   - 在多 Body 或新建文档中，内部平面名称可能带有 `001` 后缀（实测中如 `Origin001`）。务必通过 `o.Role` 属性查找：
     ```python
     xy_plane = [o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane"][0]
     ```

---

## 2. 无头（Headless）与 GUI 双兼容避坑

1. **禁止裸写 `import FreeCADGui` 或 `Gui.SendMsgToActiveView(...)`**
   - 在 `D:\SOFTWARE\FreeCAD\bin\python.exe` 或 `freecadcmd.exe` 无头环境下，`FreeCADGui` 未初始化，`Gui.SendMsgToActiveView("ViewFit")` 会直接抛异常中断导出。
   - **正确写法**：
     ```python
     if getattr(App, "GuiUp", False):
         import FreeCADGui as Gui
         Gui.SendMsgToActiveView("ViewFit")
     ```
2. **避免使用系统 Python 直接运行**
   - 系统全局 Python 缺少与 FreeCAD 匹配的 OpenCASCADE / PySide6 / Qt 动态库，必须使用 `D:\SOFTWARE\FreeCAD\bin\python.exe`（或 `freecadcmd.exe`）。

---

## 3. 布尔运算与几何健壮性避坑

1. **共面（Coplanar）与相切导致的布尔失效**
   - 当切割圆柱与基体底面/顶面完全齐平时，OpenCASCADE 布尔差集（`cut`）可能产生零厚度残片或拓扑失效（`isValid() == False`）。
   - **最佳实践**：将切割工具向两侧各多延伸 `0.5 ~ 1.0 mm`（例如板厚 `10 mm`，通孔切割圆柱高度设为 `12 mm` 且起始于 `z = -1.0`）。
2. **拓扑命名脆弱性与边/面筛选**
   - 尽量避免在脚本中写死 `"Edge14"`、`"Face6"`。先根据几何特征（包围盒中心、法向量/切线方向、边长、曲线类型 `isinstance(e.Curve, Part.Circle)`）动态匹配，再转换为 `"Edge{i}"` 传给 `PartDesign::Fillet`/`Chamfer`，或直接把 `Edge` 对象列表传给 `shape.makeFillet(...)`。
3. **圆角/倒角顺序与半径上限**
   - `Part` B-Rep 建模中，圆角/倒角应放在所有拉伸、挖槽、布尔运算**之后**。
   - 在 FreeCAD 1.1.4 `PartDesign` 中，若对基体固有边倒角/倒圆（例如中心孔口倒角），尽量在 `PolarPattern` 之前对 `Pad` / `Pocket` 特征执行 `Chamfer` / `Fillet`，避免在 `PolarPattern` 之后引用边名时触发拓扑元素映射失效（`?EdgeN`）。
   - 半径必须严格小于相邻面的最小宽度或壁厚（例如 `5 mm` 厚的边最多倒 `R < 2.5` 的双侧圆角，否则相邻面坍塌报错）。
4. **`Part.makePlane` 法向坐标系注意**
   - 当指定自定义法向（如 `Part.makePlane(120, 120, pnt, App.Vector(1, 0, 0))`）时，局部平面会沿负 Y 方向延展（`Y` 落在 `[pnt.y - 120, pnt.y]`）。构造剖切面时务必打印 `plane.BoundBox` 确认覆盖目标实体。
5. **草图闭合与求解检查**
   - 用于 `Pad` / `Pocket` 的草图外轮廓必须首尾相连闭合且无自交。可在 `doc.recompute()` 后检查 `sk.solve()` 返回值或确认 `feature.State` 不含 `'Invalid'` / `'Error'`。

---

## 4. `.step` 与 `.stl` 导出避坑

1. **导出目标对象不要选错**
   - 使用 `PartDesign::Body` 时，必须导出 **`body`**（即 `[body]`）或 `body.Tip`，不要把整个 `doc.Objects` 全部传给 `Part.export` / `MeshPart.meshFromShape`——否则会把中间特征、草图或 Origin 轴一起导出导致重叠实体或报错。
2. **STL 网格精度不能依赖默认粗糙值**
   - 若直接调用无参数的 `Mesh.export`，默认偏转可能偏粗或受用户本地 GUI 首选项影响。脚本中应显式使用 `MeshPart.meshFromShape(Shape=..., LinearDeflection=0.05, AngularDeflection=0.1, Relative=False)` 来保证结果在不同机器上完全一致。
3. **确保 `doc.recompute()` 先于导出**
   - 刚改完参数或添加特征而未调用 `doc.recompute()` 时，`obj.Shape` 可能为空（`isNull() == True`）或仍是旧几何。
4. **Windows 中文路径兼容性**
   - 个别版本的 OpenCASCADE STEP/IGES 底层 C++ 读写器在极少数非 ASCII 路径下可能出现编码异常；推荐工程输出目录优先使用英文路径，并在导出后通过 `Part.read()` 与 `Mesh.Mesh()` 自动回读校验（参见 `scripts/run_and_validate.py`）。
5. **无头保存 `.FCStd` 导致双击打开不显示模型（缺少 `GuiDocument.xml`）**
   - 直接在无头脚本（`App.GuiUp == False`）中调用 `doc.saveAs("model.FCStd")`，或仅调用 `FreeCADGui.setupWithoutGUI()`，生成的 `.FCStd` 压缩包中只有 `Document.xml` 和 `.brp` 几何文件，**没有 `GuiDocument.xml`**（视口相机、ViewProvider、外观与缩略图），导致双击打开后画面空白。
   - **正确做法**：在调用 `App.newDocument(...)` **之前**初始化隐藏主窗口（若当前已在 GUI 中则跳过隐藏），在 `doc.recompute()` 后对齐等轴测视角并刷新 GUI，再调用 `doc.saveAs(...)`：
     ```python
     if not getattr(App, "GuiUp", False):
         import FreeCADGui as Gui
         Gui.showMainWindow()
         Gui.getMainWindow().hide()
     # ... 建模并 doc.recompute() ...
     if getattr(App, "GuiUp", False):
         import FreeCADGui as Gui
         Gui.updateGui()
         gdoc = Gui.getDocument(doc.Name)
         if gdoc and gdoc.activeView():
             v = gdoc.activeView()
             v.viewIsometric()
             v.fitAll()
             Gui.updateGui()
     doc.saveAs(fcstd_path)
     ```
