"""1.11.3 UI fixes: failed Save As, database-switch warning, keyboard zoom, library/zip write errors, recovery."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from cmo_studio.model.project import FORMAT_VERSION, Project  # noqa: E402

QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def window(app, tmp_path):
    from PySide6.QtCore import QSettings

    from cmo_studio.settings import AppSettings
    from cmo_studio.ui.main_window import MainWindow

    s = AppSettings()
    s.q = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    s.q.setValue("cmo_dir", "")
    s.tile_source = "None (offline grid)"
    s.autosave_root = tmp_path / "appdata"
    w = MainWindow(s)
    w._notify = lambda *a: None
    yield w
    w.doc.set_dirty(False)
    w.close()


def _newer_file(tmp_path, sample):
    d = sample.to_dict()
    d["version"] = FORMAT_VERSION + 1
    d["future_field"] = {"x": 1}
    f = tmp_path / "future.cmoproj"
    f.write_text(json.dumps(d), encoding="utf-8")
    return f


# ---------------------------------------------------------------- UI-3
def test_failed_save_as_restores_path_and_newer_guard(window, tmp_path, sample, monkeypatch):
    f = _newer_file(tmp_path, sample)
    before = f.read_bytes()
    window.open_project(str(f))
    window.doc.set_dirty(True)
    target = tmp_path / "copy.cmoproj"
    monkeypatch.setattr("cmo_studio.ui.main_window.QFileDialog.getSaveFileName", lambda *a, **k: (str(target), ""))
    monkeypatch.setattr("cmo_studio.ui.main_window.QMessageBox.critical", lambda *a, **k: None)
    real_save = Project.save
    monkeypatch.setattr(Project, "save", lambda self, p: (_ for _ in ()).throw(OSError("disk full")))
    assert window.save_project_as() is False
    assert window.doc.path == f
    assert window.doc.project.loaded_from_newer_version == FORMAT_VERSION + 1
    assert window.doc.project.version == FORMAT_VERSION + 1
    assert window.doc.dirty
    # Ctrl+S must still redirect to Save As, never overwrite the original
    monkeypatch.setattr(Project, "save", real_save)
    assert window.save_project()
    assert f.read_bytes() == before
    assert target.is_file()


def test_permission_error_in_save_as_does_not_open_hole_to_original(window, tmp_path, sample, monkeypatch):
    """Save As of a newer-format file to an unwritable place re-enters Save As; picking the original there must
    still ask before overwriting it (the flag was cleared for the first attempt)."""
    f = _newer_file(tmp_path, sample)
    before = f.read_bytes()
    window.open_project(str(f))
    window.doc.set_dirty(True)
    picks = iter([str(tmp_path / "locked.cmoproj"), str(f)])
    monkeypatch.setattr("cmo_studio.ui.main_window.QFileDialog.getSaveFileName", lambda *a, **k: (next(picks), ""))
    monkeypatch.setattr("cmo_studio.ui.main_window.QMessageBox.information", lambda *a, **k: None)
    monkeypatch.setattr("cmo_studio.ui.main_window.QMessageBox.critical", lambda *a, **k: None)
    asked = []
    monkeypatch.setattr(window, "_ask_overwrite_newer", lambda p: asked.append(p) or False)

    def locked(self, path):
        if Path(path).name == "locked.cmoproj":
            raise PermissionError("locked")
    real = Project.save
    monkeypatch.setattr(Project, "save", lambda self, p: locked(self, p) or real(self, p))
    assert window.save_project_as() is False
    assert asked, "the overwrite-newer question was skipped"
    assert f.read_bytes() == before
    assert window.doc.path == f
    assert window.doc.project.loaded_from_newer_version == FORMAT_VERSION + 1


def test_failed_save_as_of_untitled_keeps_untitled(window, tmp_path, monkeypatch):
    window.doc.set_dirty(True)
    assert window.doc.path is None
    target = tmp_path / "x.cmoproj"
    monkeypatch.setattr("cmo_studio.ui.main_window.QFileDialog.getSaveFileName", lambda *a, **k: (str(target), ""))
    monkeypatch.setattr("cmo_studio.ui.main_window.QMessageBox.critical", lambda *a, **k: None)
    monkeypatch.setattr(Project, "save", lambda self, p: (_ for _ in ()).throw(OSError("nope")))
    assert window.save_project_as() is False
    assert window.doc.path is None


# ---------------------------------------------------------------- UI-9
def _cmo_dir(monkeypatch, value):
    from cmo_studio.settings import AppSettings
    monkeypatch.setattr(AppSettings, "cmo_dir", property(lambda self: value))   # no auto-detection of a real CMO


def _msgs(window, monkeypatch):
    out = []
    monkeypatch.setattr(window.statusBar(), "showMessage", lambda t, *a: out.append(t))
    return out


def test_db_mismatch_without_cmo_dir_is_reported(window, monkeypatch):
    out = _msgs(window, monkeypatch)
    _cmo_dir(monkeypatch, "")
    window.dbm.db = SimpleNamespace(path=Path("DB3000_496.db3"), close=lambda: None)
    p = Project()
    p.meta.db_file = "DB3000_497.db3"
    window._maybe_switch_db(p)
    assert out and "DB3000_497.db3" in out[-1] and "DB3000_496.db3 is open" in out[-1]
    window.dbm.db = None


def test_db_not_found_and_open_failure_reported(window, tmp_path, monkeypatch):
    out = _msgs(window, monkeypatch)
    _cmo_dir(monkeypatch, str(tmp_path))
    window.dbm.db = None
    p = Project()
    p.meta.db_file = "DB3000_497.db3"
    window._maybe_switch_db(p)
    assert "not found" in out[-1]
    (tmp_path / "DB").mkdir()
    (tmp_path / "DB" / "DB3000_497.db3").write_bytes(b"not a database")
    monkeypatch.setattr(window.dbm, "open", lambda path: setattr(window.dbm, "error", "boom") or False)
    window._maybe_switch_db(p)
    assert "could not be opened (boom)" in out[-1]


def test_db_match_is_silent(window, monkeypatch):
    out = _msgs(window, monkeypatch)
    window.dbm.db = SimpleNamespace(path=Path("DB3000_497.DB3"), close=lambda: None)
    p = Project()
    p.meta.db_file = "db3000_497.db3"
    window._maybe_switch_db(p)
    assert not out
    window.dbm.db = None


# ---------------------------------------------------------------- UI-1
@pytest.mark.parametrize("key,start,limit", [("Key_Plus", None, "max"), ("Key_Minus", 1, "min")])
def test_keyboard_zoom_at_limits(window, key, start, limit):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    m = window.map_page.map
    m.zoom = m.tiles.max_zoom if limit == "max" else 1
    cx, cy = m.cx, m.cy
    fired = []
    m.viewChanged.connect(lambda: fired.append(1))
    m.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, getattr(Qt.Key, key), Qt.KeyboardModifier.NoModifier))
    assert not fired, "viewChanged must not fire when the zoom is already at the limit"
    assert (m.cx, m.cy) == (cx, cy)
    assert m.zoom == (m.tiles.max_zoom if limit == "max" else 1)


def test_keyboard_zoom_keeps_centre_and_emits(window):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    m = window.map_page.map
    m.zoom = 5
    lat, lon = m.center()
    fired = []
    m.viewChanged.connect(lambda: fired.append(1))
    m.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Plus, Qt.KeyboardModifier.NoModifier))
    assert m.zoom == 6 and len(fired) == 1
    lat2, lon2 = m.center()
    assert abs(lat - lat2) < 1e-6 and abs(lon - lon2) < 1e-6
    m.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Minus, Qt.KeyboardModifier.NoModifier))
    assert m.zoom == 5 and len(fired) == 2


# ---------------------------------------------------------------- UI-8
def test_save_units_as_template_write_error(app, tmp_path, sample, monkeypatch):
    from cmo_studio.model.templates import TemplateLibrary
    from cmo_studio.ui import templates_ui as T

    ctx = SimpleNamespace(settings=SimpleNamespace(data_dir=lambda: tmp_path), project=sample,
                          status=lambda *a: None)
    monkeypatch.setattr(T.QInputDialog, "getText", lambda *a, **k: ("Tpl", True))
    monkeypatch.setattr(T.QInputDialog, "getItem", lambda *a, **k: ("Custom", True))
    shown = []
    monkeypatch.setattr(T.QMessageBox, "critical", lambda *a, **k: shown.append(a))
    monkeypatch.setattr(TemplateLibrary, "save", lambda self, p: (_ for _ in ()).throw(OSError("read-only")))
    assert T.save_units_as_template(ctx, [sample.units[0].id]) is None
    assert shown


def test_export_zip_write_error(app, sample, monkeypatch):
    from cmo_studio.export import Exporter
    from cmo_studio.ui.pages import export_page as E

    monkeypatch.setattr(E.QMessageBox, "question", lambda *a, **k: E.QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(E.QFileDialog, "getSaveFileName", lambda *a, **k: ("C:/nope/x.zip", ""))
    shown = []
    monkeypatch.setattr(E.QMessageBox, "critical", lambda *a, **k: shown.append(a))
    monkeypatch.setattr(Exporter, "write_zip", lambda self, p: (_ for _ in ()).throw(OSError("full")))
    page = SimpleNamespace(project=sample, ctx=SimpleNamespace(db=None, status=lambda *a: None),
                           r_zip=SimpleNamespace(isChecked=lambda: True),
                           dir_edit=SimpleNamespace(text=lambda: ""), log=SimpleNamespace(appendPlainText=lambda t: None))
    E.ExportPage._export(page)
    assert shown


# ---------------------------------------------------------------- optional recovery
def test_new_project_offers_leftover_untitled_autosave(window, sample, monkeypatch):
    from cmo_studio.ui import document as D

    a = D.untitled_autosave_path(window.autosave_base())
    a.parent.mkdir(parents=True, exist_ok=True)
    sample.save(a)
    asked = []
    monkeypatch.setattr(window, "_ask_recover", lambda what: asked.append(what) or True)
    # if the fix regresses, new_project reaches the modal NewProjectDialog: fail fast instead of hanging
    monkeypatch.setattr("cmo_studio.ui.main_window.NewProjectDialog.exec", lambda self: 0)
    window.new_project()
    assert asked
    assert window.doc.project.meta.title == sample.meta.title   # recovered, not replaced by a blank project
    assert window._recovery_offered
