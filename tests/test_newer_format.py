"""Files made by a newer Studio load, but are never silently overwritten."""
import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from cmo_studio.model.project import FORMAT_VERSION, Project  # noqa: E402


def _newer_file(tmp_path, sample, version=FORMAT_VERSION + 1):
    d = sample.to_dict()
    d["version"] = version
    d["future_field"] = {"x": 1}
    f = tmp_path / "future.cmoproj"
    f.write_text(json.dumps(d), encoding="utf-8")
    return f


def test_newer_version_is_remembered_not_restamped(tmp_path, sample):
    p = Project.load(_newer_file(tmp_path, sample))
    assert p.loaded_from_newer_version == FORMAT_VERSION + 1
    assert p.version == FORMAT_VERSION + 1
    assert "loaded_from_newer_version" not in p.to_dict()


def test_current_and_missing_version_behave_as_before(sample):
    assert Project.from_dict(sample.to_dict()).loaded_from_newer_version == 0
    d = sample.to_dict()
    del d["version"]
    p = Project.from_dict(d)
    assert p.loaded_from_newer_version == 0 and p.version == FORMAT_VERSION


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
    s.q.setValue("cmo_dir", os.environ.get("CMO_DIR", ""))
    s.tile_source = "None (offline grid)"
    w = MainWindow(s)
    w._notify = lambda *a: None
    yield w
    w.doc.set_dirty(False)
    w.close()


def test_save_on_newer_file_becomes_save_as_and_keeps_original(window, tmp_path, sample, monkeypatch):
    f = _newer_file(tmp_path, sample)
    before = f.read_bytes()
    window.open_project(str(f))
    assert window.doc.project.loaded_from_newer_version
    window.doc.set_dirty(True)
    target = tmp_path / "copy.cmoproj"
    monkeypatch.setattr("cmo_studio.ui.main_window.QFileDialog.getSaveFileName", lambda *a, **k: (str(target), ""))
    assert window.save_project()
    assert f.read_bytes() == before
    assert target.is_file()
    assert Project.load(target).version == FORMAT_VERSION
    assert window.doc.project.loaded_from_newer_version == 0
    assert not window.doc.dirty


def test_autosave_writes_sibling_only(window, tmp_path, sample):
    f = _newer_file(tmp_path, sample)
    before = f.read_bytes()
    window.open_project(str(f))
    window.doc.set_dirty(True)
    window._autosave()
    assert f.read_bytes() == before
    assert (tmp_path / "future.cmoproj.autosave").is_file()


def test_undo_keeps_newer_flag(window, tmp_path, sample):
    f = _newer_file(tmp_path, sample)
    window.open_project(str(f))
    with window.doc.modify("rename"):
        window.doc.project.meta.title = "Changed"
    window.doc.undo()
    assert window.doc.project.loaded_from_newer_version == FORMAT_VERSION + 1


def test_current_version_saves_normally(window, tmp_path, sample):
    f = tmp_path / "ok.cmoproj"
    sample.save(f)
    window.open_project(str(f))
    window.doc.set_dirty(True)
    assert window.save_project()
