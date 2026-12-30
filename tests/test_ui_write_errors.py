"""1.11.3: library/export write errors in the area, callsign, course and template dialogs show a box, never raise."""
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

QtWidgets = pytest.importorskip("PySide6.QtWidgets")


def _boom(*a, **k):
    raise OSError("read-only")


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def shown(monkeypatch):
    """Capture every QMessageBox.critical call."""
    calls = []
    monkeypatch.setattr(QtWidgets.QMessageBox, "critical", staticmethod(lambda *a, **k: calls.append(a)))
    return calls


def _save_dialog(monkeypatch, module, target="x.json"):
    monkeypatch.setattr(module.QFileDialog, "getSaveFileName", lambda *a, **k: (target, ""))


def test_area_library_export_write_error(app, monkeypatch, shown):
    from cmo_studio.model.area_library import AreaLibrary
    from cmo_studio.ui import areas_library_ui as A

    _save_dialog(monkeypatch, A)
    monkeypatch.setattr(AreaLibrary, "save", _boom)
    A.AreaLibraryDialog._export(SimpleNamespace(lib=AreaLibrary([])))
    assert shown


def test_save_zone_to_area_library_write_error(app, tmp_path, sample, monkeypatch, shown):
    from cmo_studio.model.area_library import AreaLibrary
    from cmo_studio.ui import areas_library_ui as A

    zone = next((z for z in sample.zones if len(z.points) >= 3), None)
    assert zone is not None
    ctx = SimpleNamespace(settings=SimpleNamespace(data_dir=lambda: tmp_path), project=sample,
                          status=lambda *a: None)
    monkeypatch.setattr(A.QInputDialog, "getText", lambda *a, **k: ("Area", True))
    monkeypatch.setattr(A.QInputDialog, "getItem", lambda *a, **k: (a[3][0], True))
    monkeypatch.setattr(AreaLibrary, "save", _boom)
    assert A.save_zone_to_library(ctx, zone.id) is None
    assert shown


def test_callsign_library_export_write_error(app, monkeypatch, shown):
    from cmo_studio.model.callsigns import Library as CallsignLibrary
    from cmo_studio.ui import callsigns_ui as C

    _save_dialog(monkeypatch, C)
    monkeypatch.setattr(CallsignLibrary, "save", _boom)
    status = []
    C.CallsignLibraryDialog._export(SimpleNamespace(lib=CallsignLibrary({}, {}, []), ctx=SimpleNamespace(status=status.append)))
    assert shown and not status


def _course_self(tmp_path):
    from cmo_studio.model.project import Course, Waypoint
    from cmo_studio.ui import course_dialog as CD

    texts = []
    me = SimpleNamespace(course=Course(waypoints=[Waypoint(lat=1.0, lon=2.0)]), plan=None,
                         unit=SimpleNamespace(display_name=lambda: "U"),
                         status=SimpleNamespace(setText=texts.append), texts=texts)
    me._library_path = lambda: tmp_path / "routes.json"
    me._save_library = lambda lib: CD.CourseDialog._save_library(me, lib)
    return me


def test_course_save_to_library_write_error(app, tmp_path, monkeypatch, shown):
    from cmo_studio.model.route_library import RouteLibrary
    from cmo_studio.ui import course_dialog as CD

    monkeypatch.setattr(CD.QInputDialog, "getText", lambda *a, **k: ("Route", True))
    monkeypatch.setattr(RouteLibrary, "save", _boom)
    me = _course_self(tmp_path)
    CD.CourseDialog.save_to_library(me)
    assert shown and not me.texts


@pytest.mark.parametrize("accepted", [False, True])
def test_course_library_changes_write_error(app, tmp_path, monkeypatch, shown, accepted):
    from cmo_studio.model.route_library import RouteLibrary
    from cmo_studio.ui import course_dialog as CD

    seed = RouteLibrary()
    me = _course_self(tmp_path)
    seed.add("Route", me.course)

    class Pick:
        chosen = None
        changed = True
        append = False

        def __init__(self, lib, parent=None):
            pass

        def exec(self):
            return accepted

    monkeypatch.setattr(RouteLibrary, "load", classmethod(lambda cls, p: seed))
    monkeypatch.setattr(RouteLibrary, "save", _boom)
    monkeypatch.setattr(CD, "RoutePickDialog", Pick)
    CD.CourseDialog.load_from_library(me)   # accepted with nothing chosen also takes the early-return branch
    assert shown


def test_template_library_export_write_error(app, monkeypatch, shown):
    from cmo_studio.model.templates import TemplateLibrary
    from cmo_studio.ui import templates_ui as T

    _save_dialog(monkeypatch, T)
    monkeypatch.setattr(TemplateLibrary, "save", _boom)
    T.TemplateLibraryDialog._export(SimpleNamespace(lib=TemplateLibrary([])))
    assert shown
