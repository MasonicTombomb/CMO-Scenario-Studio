"""1.11.3: failed save keeps the newer-format guard; two windows never delete each other's autosave."""
import json
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from cmo_studio.model.project import FORMAT_VERSION, Project  # noqa: E402
from cmo_studio.ui import document as D  # noqa: E402

QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _make_window(app, tmp_path, name):
    from PySide6.QtCore import QSettings

    from cmo_studio.settings import AppSettings
    from cmo_studio.ui.main_window import MainWindow

    s = AppSettings()
    s.q = QSettings(str(tmp_path / f"{name}.ini"), QSettings.Format.IniFormat)
    s.q.setValue("cmo_dir", "")
    s.tile_source = "None (offline grid)"
    s.autosave_root = tmp_path / f"appdata_{name}"
    w = MainWindow(s)
    w._notify = lambda *a: None
    return w


@pytest.fixture
def two_windows(app, tmp_path):
    a, b = _make_window(app, tmp_path, "a"), _make_window(app, tmp_path, "b")
    yield a, b
    for w in (a, b):
        w.doc.set_dirty(False)
        w.close()


def _newer_doc(tmp_path, sample):
    d = sample.to_dict()
    d["version"] = FORMAT_VERSION + 1
    d["future_field"] = {"x": 1}
    f = tmp_path / "future.cmoproj"
    f.write_text(json.dumps(d), encoding="utf-8")
    doc = D.ProjectDocument(Project.load(f))
    doc.path = f
    return doc, f


# ------------------------------------------------------------------ item C
def test_failed_save_keeps_newer_guard(app, tmp_path, sample, monkeypatch):
    doc, f = _newer_doc(tmp_path, sample)
    assert doc.project.loaded_from_newer_version
    ver = doc.project.version
    doc.set_dirty(True)
    monkeypatch.setattr(Project, "save", lambda self, p: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError):
        doc.save(tmp_path / "other.cmoproj")
    assert doc.project.loaded_from_newer_version == FORMAT_VERSION + 1
    assert doc.project.version == ver
    assert doc.path == f
    assert doc.dirty


def test_successful_save_elsewhere_clears_guard(app, tmp_path, sample):
    doc, f = _newer_doc(tmp_path, sample)
    other = tmp_path / "other.cmoproj"
    doc.save(other)
    assert not doc.project.loaded_from_newer_version
    assert doc.project.version == FORMAT_VERSION
    assert json.loads(other.read_text(encoding="utf-8"))["version"] == FORMAT_VERSION
    assert doc.path == other


# ------------------------------------------------------------------ item D
def _open_dirty(w, f):
    w.open_project(str(f))
    w.doc.set_dirty(True)


def test_other_window_close_keeps_live_autosave(two_windows, tmp_path, sample):
    a, b = two_windows
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    _open_dirty(a, f)
    _open_dirty(b, f)
    a._autosave()
    auto = D.autosave_path(f)
    assert auto.is_file()
    b.doc.set_dirty(False)
    b.close()
    assert auto.is_file(), "window B deleted window A's live autosave"
    a.doc.set_dirty(False)
    a.close()
    assert not auto.exists()


def test_other_window_discard_and_save_keep_autosave(two_windows, tmp_path, sample, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    a, b = two_windows
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    _open_dirty(a, f)
    _open_dirty(b, f)
    a._autosave()
    auto = D.autosave_path(f)
    monkeypatch.setattr(QMessageBox, "question", lambda *x, **k: QMessageBox.StandardButton.Discard)
    assert b._confirm_discard()
    assert auto.is_file()
    assert b.save_project()
    assert auto.is_file()


def test_autosave_rewritten_by_other_window_not_deleted_by_first(two_windows, tmp_path, sample):
    a, b = two_windows
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    _open_dirty(a, f)
    _open_dirty(b, f)
    a._autosave()
    time.sleep(0.02)
    with b.doc.modify("edit"):
        b.doc.project.meta.title = "from B"
    b._autosave()
    a.doc.set_dirty(False)
    a.close()
    assert D.autosave_path(f).is_file()
    assert "from B" in D.autosave_path(f).read_text(encoding="utf-8")


def test_recovered_autosave_removed_by_recovering_window(two_windows, tmp_path, sample, monkeypatch):
    a, _b = two_windows
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    sample.meta.title = "Autosaved"
    auto = D.autosave_path(f)
    sample.save(auto)
    t = time.time() + 30
    os.utime(auto, (t, t))
    monkeypatch.setattr(a, "_ask_recover", lambda what: True)
    a.open_project(str(f))
    assert a.save_project()
    assert not auto.exists()


def test_recovered_untitled_autosave_is_removed_by_save_as(tmp_path, monkeypatch):
    """Recover an untitled crash leftover, then Save As: the leftover must go, or it is offered again next start."""
    import os
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication, QFileDialog
    from cmo_studio.model.project import Project
    from cmo_studio.settings import AppSettings
    from cmo_studio.ui import document as D
    from cmo_studio.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    s = AppSettings()
    s.q = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    s.q.setValue("cmo_dir", "")
    s.tile_source = "None (offline grid)"
    s.autosave_root = tmp_path / "appdata"
    w = MainWindow(s)
    w._notify = lambda *a: None
    leftover = D.untitled_autosave_path(w.autosave_base())
    leftover.parent.mkdir(parents=True, exist_ok=True)
    w.doc.project.save(leftover)
    t = __import__("time").time() + 30
    os.utime(leftover, (t, t))
    monkeypatch.setattr(w, "_ask_recover", lambda what: True)
    assert w.offer_untitled_recovery()
    target = tmp_path / "saved.cmoproj"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    assert w.save_project_as()
    assert target.is_file()
    assert not leftover.exists(), "the recovered untitled autosave was left behind"
    w.doc.set_dirty(False)
    w.close()
