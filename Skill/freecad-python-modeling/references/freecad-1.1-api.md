# FreeCAD 1.1.4 Python API 参考

本文档所有符号与属性均已在本地 `FreeCAD 1.1.4`（Python `3.11.14`，路径 `D:\SOFTWARE\FreeCAD\bin\python.exe`）实测验证。

---

## 1. 运行环境与模块引导

### 1.1 无头 Python 引导模板
使用 `D:\SOFTWARE\FreeCAD\bin\python.exe` 运行脚本时，建议在脚本最上方加入以下引导代码，确保从任意工作目录或兼容脚本均能找到 FreeCAD 动态库：

```python
import os
import sys

FREECAD_BIN = os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")
if os.path.isdir(FREECAD_BIN) and FREECAD_BIN not in sys.path:
    sys.path.insert(0, FREECAD_BIN)

import FreeCAD as App
import Part
import Mesh
import MeshPart
```

### 1.2 兼容 GUI 宏与无头 CLI
```python
if getattr(App, "GuiUp", False):
    import FreeCADGui as Gui
    Gui.SendMsgToActiveView("ViewFit")
```
- 命令行运行示例脚本：`& "D:\SOFTWARE\FreeCAD\bin\python.exe" my_model.py --out-dir .\output`
- 也可通过 `D:\SOFTWARE\FreeCAD\bin\freecadcmd.exe my_model.py` 执行（注意 `freecadcmd.exe` 会将剩余参数作为待打开文件处理，传参脚本推荐优先使用 `D:\SOFTWARE\FreeCAD\bin\python.exe`）。

---

## 2. 文档与对象生命周期

```python
doc = App.activeDocument()
if doc is None:
    doc = App.newDocument("ModelDoc")

# 若希望重复执行时清空旧对象
for obj in list(doc.Objects):
    doc.removeObject(obj.Name)

# 修改属性后必须重建
doc.recompute()

# 可选：保存工程文件
# doc.saveAs(r"path\to\model.FCStd")

# 脚本结束时在无头模式下可关闭文档释放内存
# App.closeDocument(doc.Name)
```

---

## 3. 向量、旋转与空间位姿 (`Placement`)

- **向量**：`App.Vector(x, y, z)`
- **旋转**：
  - 绕轴旋转：`App.Rotation(App.Vector(0, 0, 1), 90)`（绕 Z 轴逆时针 90°）
  - 欧拉角（Yaw-Z, Pitch-Y, Roll-X）：`App.Rotation(yaw, pitch, roll)`
- **位姿**：
  ```python
  obj.Placement = App.Placement(
      App.Vector(10, 20, 0),
      App.Rotation(App.Vector(0, 0, 1), 45)
  )
  # 或仅修改平移基准点
  obj.Placement.Base = App.Vector(0, 0, 10)
  ```

---

## 4. `Part` 工作台 API（B-Rep / CSG）

### 4.1 两种用法：拓扑形状 (`Part.Shape`) vs 文档参数对象 (`Part::Feature`)
- **直接构造 `TopoShape`**（速度快、无中间树节点，最后挂到单个 `Part::Feature` 上导出）：
  ```python
  box = Part.makeBox(length, width, height, App.Vector(x, y, z))
  cyl = Part.makeCylinder(radius, height, App.Vector(x, y, z), App.Vector(0, 0, 1))
  sphere = Part.makeSphere(radius)
  cone = Part.makeCone(r1, r2, height)
  torus = Part.makeTorus(r_major, r_minor)

  # 布尔运算（返回新的 TopoShape）
  fused = box.fuse(cyl)
  cut_shape = fused.cut(hole_cyl)
  common_shape = box.common(cyl)
  section_wires = cyl.section(plane_shape)  # 返回相交轮廓线框 Compound

  # 挂入文档以便查看与导出
  part_obj = doc.addObject("Part::Feature", "FinalPart")
  part_obj.Shape = cut_shape
  ```
- **创建文档参数对象**（适合在 GUI 中逐个检查各中间特征）：
  ```python
  cyl = doc.addObject("Part::Cylinder", "Cylinder1")
  cyl.Radius = 15.0
  cyl.Height = 70.0
  cyl.Placement.Base = App.Vector(0, 0, 0)

  box = doc.addObject("Part::Box", "CutPlane")
  box.Length = 1.0
  box.Width = 40.0
  box.Height = 70.0
  ```

### 4.2 2D 线框、拉伸、放样、扫掠与抽壳
```python
# 多段线闭合成面再拉伸
pts = [App.Vector(0, 0, 0), App.Vector(40, 0, 0), App.Vector(40, 20, 0), App.Vector(0, 20, 0), App.Vector(0, 0, 0)]
wire = Part.makePolygon(pts)
face = Part.Face(wire)
solid = face.extrude(App.Vector(0, 0, 10))

# 圆弧/线段组合
seg = Part.LineSegment(App.Vector(0, 0, 0), App.Vector(20, 0, 0))
arc = Part.Arc(App.Vector(20, 0, 0), App.Vector(25, 5, 0), App.Vector(20, 10, 0))
shape_wire = Part.Wire([seg.toShape(), arc.toShape()])

# 旋转成体：face.revolve(base_point, axis_dir, angle_deg)
rev = face.revolve(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 360)

# 放样（Loft）：Part.makeLoft(profiles, solid=True, ruled=False, closed=False)
loft = Part.makeLoft([wire1, wire2], True)

# 沿路径扫掠：Part.Wire(spine).makePipeShell([profile_wire], True, True)
```

### 4.3 倒圆角与倒角（B-Rep）
```python
# 筛选目标边后再倒圆角（避免硬编码 Edge 序号）
target_edges = [
    e for e in shape.Edges
    if abs(e.BoundBox.Center.z - 5.0) < 1e-4 and abs(e.Length - 20.0) < 1e-4
]
if target_edges:
    shape = shape.makeFillet(2.0, target_edges)

# 倒角：shape.makeChamfer(distance, target_edges)
```

### 4.4 几何属性与有效性校验
```python
doc.recompute()
s = part_obj.Shape
assert not s.isNull()
assert s.isValid()
s.check(True)  # 严格 B-Rep 拓扑检查，失败时抛出 ValueError
print("Solids:", len(s.Solids), "Volume:", s.Volume, "Area:", s.Area)
bb = s.BoundBox
print("Size:", bb.XLength, bb.YLength, bb.ZLength)
```

---

## 5. `PartDesign` + `Sketcher` API（FreeCAD 1.1.4 已验证）

### 5.1 创建 Body 与定位基准面
```python
import PartDesign
import Sketcher

body = doc.addObject("PartDesign::Body", "Body")

def get_origin_plane(body, role):
    # role 可选: "XY_Plane", "XZ_Plane", "YZ_Plane", "X_Axis", "Y_Axis", "Z_Axis"
    return [o for o in body.Origin.OriginFeatures if o.Role == role][0]

xy_plane = get_origin_plane(body, "XY_Plane")
z_axis = get_origin_plane(body, "Z_Axis")
```

### 5.2 创建草图并附着（FreeCAD 1.0/1.1 规范）
```python
sk = body.newObject("Sketcher::SketchObject", "BaseSketch")
sk.AttachmentSupport = [(xy_plane, "")]  # 1.0+ 新属性，勿用旧版 Support
sk.MapMode = "FlatFace"
# 可选偏移：sk.AttachmentOffset = App.Placement(App.Vector(0, 0, 10), App.Rotation())

# 添加几何：第 2 个参数 False 表示实体轮廓线，True 表示构造线
g_outer = sk.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 30.0), False)
g_inner = sk.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 10.0), False)

# 添加约束
sk.addConstraint(Sketcher.Constraint("Coincident", g_outer, 3, -1, 1))  # 圆心(索引3)重合原点(-1, 点1)
sk.addConstraint(Sketcher.Constraint("Radius", g_outer, 30.0))
sk.addConstraint(Sketcher.Constraint("Coincident", g_inner, 3, -1, 1))
sk.addConstraint(Sketcher.Constraint("Radius", g_inner, 10.0))
```

常用 `Sketcher.Constraint` 类型：
- `"Coincident", g1, p1, g2, p2`（圆心点索引为 `3`，线段起点 `1`/终点 `2`；外部原点 `-1` 的点 `1`，`-1` 为 X 轴、`-2` 为 Y 轴）
- `"Horizontal", g` / `"Vertical", g`
- `"DistanceX", g1, p1, g2, p2, val` / `"DistanceY", g1, p1, g2, p2, val`
- `"Radius", g, val` / `"Diameter", g, val`
- `"Equal", g1, g2`

### 5.3 常用 PartDesign 特征（已验证属性名）
- **凸台拉伸 (`PartDesign::Pad`)**：
  ```python
  pad = body.newObject("PartDesign::Pad", "FlangePad")
  pad.Profile = sk
  pad.Length = 12.0
  # 可选属性: pad.Type = "Length", pad.Reversed = False, pad.Midplane = False
  ```
- **挖槽切除 (`PartDesign::Pocket`)**：
  ```python
  pocket = body.newObject("PartDesign::Pocket", "BoltHole")
  pocket.Profile = hole_sk
  pocket.Type = "ThroughAll"  # 或 "Length" 并配合 pocket.Length = 10.0
  # 可选属性: pocket.Reversed, pocket.Midplane
  ```
- **旋转特征 (`PartDesign::Revolution`)**：
  `rev.Profile`, `rev.ReferenceAxis`, `rev.Angle`, `rev.Reversed`, `rev.Midplane`
- **圆周阵列 (`PartDesign::PolarPattern`)**：
  ```python
  polar = body.newObject("PartDesign::PolarPattern", "HolePattern")
  polar.Originals = [pocket]
  polar.Axis = (z_axis, [""])
  polar.Angle = 360.0
  polar.Occurrences = 6
  ```
- **线性阵列 (`PartDesign::LinearPattern`)**：
  `Originals`, `Direction`, `Length`, `Occurrences`, `Reversed`
- **特征圆角/倒角 (`PartDesign::Fillet` / `PartDesign::Chamfer`)**：
  ```python
  chamfer = body.newObject("PartDesign::Chamfer", "EdgeChamfer")
  chamfer.Base = (prev_feature, ["Edge1", "Edge2"])  # 边名由几何筛选得出
  chamfer.ChamferType = "Equal distance"
  chamfer.Size = 1.0
  ```
- **获取与指定最终成品**：脚本中添加多步特征（尤其在中间穿插 `Chamfer` / `Fillet` 后再加特征）时，建议显式指定 `body.Tip = last_feature` 再执行 `doc.recompute()`；`body.Shape` 即整体成品 B-Rep 形状。

---

## 6. `.step` 与 `.stl` 导出 API

```python
import os
import Part
import MeshPart

os.makedirs(out_dir, exist_ok=True)
step_path = os.path.join(out_dir, "model.step")
stl_path = os.path.join(out_dir, "model.stl")

# 1. 导出 STEP（支持单对象或多对象列表）
Part.export([final_obj], step_path)
# 或针对纯 TopoShape：final_shape.exportStep(step_path)

# 2. 导出 STL（通过 MeshPart 精确控制三角化偏转公差）
mesh = MeshPart.meshFromShape(
    Shape=final_obj.Shape,
    LinearDeflection=0.05,   # 弦高偏差 (mm)：打印推荐 0.02~0.05，预览 0.1~0.2
    AngularDeflection=0.1,   # 角度偏差 (rad)：约 5.7°
    Relative=False,
)
mesh.write(stl_path)
```

导出后可重新读取自检：
- STEP 校验：`s_check = Part.read(step_path)` -> `not s_check.isNull() and s_check.isValid()`
- STL 校验：`m_check = Mesh.Mesh(stl_path)` -> `m_check.CountFacets > 0`

### 6.1 保存可在 GUI 中直接显示的 `.FCStd` 工程文件
无头模式下默认 `doc.saveAs` 不写入 `GuiDocument.xml`。若需导出供双击打开即见模型的 `.FCStd`，需在创建文档前启动隐藏 GUI，并在 `doc.recompute()` 后重置等轴测自适应视角再保存：

```python
def init_hidden_gui() -> None:
    if not getattr(App, "GuiUp", False):
        try:
            import FreeCADGui as Gui
            Gui.showMainWindow()
            Gui.getMainWindow().hide()
        except Exception:
            pass

def fit_and_save_fcstd(doc, fcstd_path: str) -> None:
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui
        Gui.updateGui()
        gdoc = Gui.getDocument(doc.Name)
        if gdoc and gdoc.activeView():
            view = gdoc.activeView()
            view.viewIsometric()
            view.fitAll()
            Gui.updateGui()
    doc.saveAs(fcstd_path)
```
