"""Shared FreeCAD 1.1.4 bootstrap and STEP/STL/FCStd export helpers for PicToCAD."""

from __future__ import annotations

import os
import sys


def bootstrap_freecad(freecad_bin: str | None = None) -> str:
    """Ensure FreeCAD's bin directory is on sys.path before importing FreeCAD modules."""
    bin_dir = freecad_bin or os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")
    if os.path.isdir(bin_dir) and bin_dir not in sys.path:
        sys.path.insert(0, bin_dir)
    return bin_dir


def init_hidden_gui() -> bool:
    """Initialize hidden FreeCAD GUI before creating a document so .FCStd saves GuiDocument.xml."""
    bootstrap_freecad()
    import FreeCAD as App

    if getattr(App, "GuiUp", False):
        return True
    try:
        import FreeCADGui as Gui

        Gui.showMainWindow()
        mw = Gui.getMainWindow()
        if mw is not None:
            mw.hide()
        return bool(getattr(App, "GuiUp", False))
    except Exception:
        return False


def export_deliverables(
    doc,
    target_obj,
    out_dir: str,
    basename: str,
    linear_deflection: float = 0.05,
    angular_deflection: float = 0.1,
    save_fcstd: bool = True,
) -> dict[str, str]:
    """Recompute document and export .step, .stl, and GUI-ready .FCStd deliverables."""
    bootstrap_freecad()
    import FreeCAD as App
    import MeshPart
    import Part

    doc.recompute()
    os.makedirs(out_dir, exist_ok=True)

    step_path = os.path.join(out_dir, f"{basename}.step")
    stl_path = os.path.join(out_dir, f"{basename}.stl")
    outputs = {"step": step_path, "stl": stl_path}

    Part.export([target_obj], step_path)
    mesh = MeshPart.meshFromShape(
        Shape=target_obj.Shape,
        LinearDeflection=linear_deflection,
        AngularDeflection=angular_deflection,
        Relative=False,
    )
    mesh.write(stl_path)

    if save_fcstd:
        fcstd_path = os.path.join(out_dir, f"{basename}.FCStd")
        if getattr(App, "GuiUp", False):
            import FreeCADGui as Gui

            gdoc = Gui.getDocument(doc.Name)
            if gdoc and gdoc.activeView():
                view = gdoc.activeView()
                view.viewIsometric()
                view.fitAll()
                Gui.updateGui()
        doc.saveAs(fcstd_path)
        outputs["fcstd"] = fcstd_path

    return outputs
