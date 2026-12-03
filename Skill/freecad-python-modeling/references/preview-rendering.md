# 设计预览图渲染（render_preview.py）

`render_preview.py` 把导出好的 `.stl` / `.3mf` / `.step` 变成可以直接放进对话、README 或评审
记录的 PNG：**等轴测着色图**、**真实剖面图**、**改版前后 A/B 对比图**。

本文说明适用场景、用法、参数取舍与已知限制。脚本头部 docstring 是最新的参数列表来源。

---

## 1. 为什么要在交付里加预览图

`.step` / `.stl` 只能证明"几何有效"，不能回答用户真正关心的两个问题：

1. **它长什么样**（形状是否是他想要的）——尤其当需求是"加长侧壁""做成杯口"这类形态描述时；
2. **这一版到底改了什么**（改动量、是否需要再调）——参数化改模通常一轮改一个尺寸，
   一张 A/B 剖面图比一段文字更快达成一致。

因此约定：**每次交付、每次按反馈改模，都出图**。图落在项目 `preview/`，并在 `README.md` 引用。

---

## 2. 三种出图模式

### 2.1 单件：着色视图

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "<skill-dir>\scripts\render_preview.py" `
    "output\part.stl" --out-dir "preview" --views iso,front --section off
```

输出 `<part>_iso.png`、`<part>_front.png`（视 `--views`）。

- 正交投影；`iso` 为 34° 方位 / 24° 仰角，`front` / `side` / `top` 为正交三视图；
- 画家算法逐面排序 + 背面剔除，两盏灯（主光 + 补光）着色，`--ss 2` 超采样后降采样抗锯齿；
- 默认不画三角边（平滑外观，读起来像实物照）；`--edges` 可切换成技术线稿风。

### 2.2 单件：真实剖面

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "<skill-dir>\scripts\render_preview.py" `
    "output\part.stl" --out-dir "preview" --section y0 --dims `
    --title "旋钮 Ø24 × 18" --note "剖切面 y=0，单位 mm"
```

输出 `section.png`。剖面不是示意图，而是：

1. 三角面与切平面求交，得到线段集合；
2. 端点按 `1e-6` 网格焊接，走成闭环；
3. 面积最大的环填色（材料），其余环挖白（孔/腔），最后描边。

`--section` 支持 `y0`（默认，适合回转体看直径沿高度变化）、`x0`、`z<数值>`（如 `z12`）。
`--dims` 标注的是**该视图内实测**的包围尺寸（不是 CAD 图纸标称值）——正好可以用来反查模型。

### 2.3 改版：A/B 对比

```powershell
& "D:\SOFTWARE\FreeCAD\bin\python.exe" "<skill-dir>\scripts\render_preview.py" `
    "output\part_v2.stl" "output\part_v1.stl" --out-dir "preview" --section y0 --dims `
    --label-a "上一版：总高 23.0" --label-b "本版：总高 18.0（侧壁 −5）" `
    --note "灰细线 = 上一版轮廓；两件的孔与凸台完全一致"
```

输出：

- `compare_section.png`：左（A）右（B）两个剖面并排，B 面板上叠加 A 的灰色细线轮廓，
  两件都带 `--dims` 尺寸，右上角自动标注高度差 `高度 23.00 → 18.00（Δ -5.00 mm）`；
- `compare_iso.png`：两件等轴测并排。

两个模型都会先做**归一化**（X/Y 居中、最低点归零）后再比对，所以"只改了上面"还是"整体变高"
一眼能看出来。要给不同基准面的零件对比，可用 `--no-normalize` 保留原始坐标。

---

## 3. 参数速查

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `input` | 必填 | `.stl`（ASCII/二进制）/ `.3mf` / `.step`（STEP 需 FreeCAD 解释器） |
| `compare` | — | 第二个位置参数 = 旧版模型，触发 A/B 模式 |
| `--out-dir` | `preview` | 输出目录（自动创建） |
| `--views` | `iso` | 逗号分隔：`iso,front,side,top` |
| `--section` | `y0` | `y0` / `x0` / `z<值>` / `off` |
| `--dims` | 关 | 画实测包围尺寸线 |
| `--title` / `--subtitle` | 自动 | 单件剖面图的标题与副标题 |
| `--label-a` / `--label-b` | 模型 A/B | A/B 两个面板的标题 |
| `--note` | — | 底部脚注，可重复多次 |
| `--size` | `720` | 着色视图边长（px）；A/B 模式下面板按 `0.78×` 取 |
| `--ss` | `2` | 超采样倍数；`1` 最快、`3` 最细腻 |
| `--edges` | 关 | 画三角边（技术线稿风） |
| `--lang` | `zh` | 内置文案语言；无中文字体时自动回退 `en` |
| `--no-normalize` | 关 | 保留原始坐标（默认居中 + 最低点归零） |
| `--prefix` | 输入文件名 | 单件视图的输出前缀 |

退出码：`0` 成功；`1` 输入缺失/读不出/缺 Pillow。

---

## 4. 字体与语言

- 中文优先使用 `C:\Windows\Fonts\msyh.ttc`，其次 `simhei` / `simsun` / macOS `PingFang` /
  Linux `Noto Sans CJK`、`WenQuanYi`；
- 都找不到时自动把**内置文案**切到英文（`--lang en` 可强制），用户自己写的 `--title` / `--note`
  原样输出（不会因为缺字体而报错，只是中文可能显示成方框）；
- 纵向尺寸标签是把文字栅格旋转 90° 后贴回画布，不需要额外的旋转字体支持。

---

## 5. 已知限制与取舍

1. **不是 CAD 渲染器**：没有阴影、透明、环境光遮蔽，也不做精确隐藏线；细小特征（如 16 条滚花槽）
   在 700 px 下会有点"糊"，但在 `--size 900 --ss 2` 下足够看图。
2. **剖面只看三角网格**：`.step` 输入会先按 `LinearDeflection=0.05` 三角化，所以剖面轮廓有
   ~0.05 mm 的多边形化误差；要毫米级标注请以 `Shape` 实测值（建模脚本打印值）为准。
3. **只做单一平面剖面**：没有阶梯剖、旋转剖、局部放大。需要更复杂的图，直接在建模脚本里用
   PIL 二次绘制（`Sheet`/`hdim`/`vdim` 都是可复用的小工具，但它们是脚本内部类，不保证 API 稳定）。
4. **`--section` 落空时会告警**：如果切平面没穿过模型（比如归一化后 z 值全在正半轴），
   会打印 `[warn] section ... misses the model`，换个平面或加 `--no-normalize`。
5. **A/B 对齐假设"同一朝向"**：两件都按最低点 + X/Y 居中归一化，适合"同一个建模脚本改参数"
   的场景；旋转了 90° 或换了坐标系的两件不能直接这样比。
6. **Pillow 依赖**：仅渲染需要；不装 Pillow 也能正常导出 STEP/STL（建模与校验链路不受影响）。

---

## 6. 与建模脚本的分工

| 谁 | 负责 |
| --- | --- |
| 建模脚本 `scripts/<part>.py` | 参数化几何、导出 `.step`/`.stl`/`.FCStd`、打印关键尺寸（供人核对） |
| [run_and_validate.py](./run_and_validate.py) | 几何有效性 / B-Rep 检查 / 导出文件回读 |
| [render_preview.py](../scripts/render_preview.py) | 形状与改动的可视化（等轴测、剖面、A/B） |

需要"配合间隙、螺纹、装配关系"这类**带引线的功能标注**时，最省事的做法是：先用
`render_preview.py` 出底图确认形状，再在建模脚本里用 PIL 在底图上补少量文字与箭头
（本项目 EC11 配合图即如此），而不是把通用渲染器做成半吊子 CAD 标注器。
