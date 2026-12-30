"""Autosave cleanup, recovery on open, untitled autosave and failure reporting."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from cmo_studio.ui import document as D  # noqa: E402


def _age(path, seconds):
    t = time.time() + seconds
    os.utime(path, (t, t))


def test_newer_autosave_decision(tmp_path):
    f = tmp_path / "a.cmoproj"
    f.write_text("{}")
    assert D.newer_autosave(f) is None
    a = D.autosave_path(f)
    assert a.name == "a.cmoproj.autosave"
    a.write_text("{}")
    _age(a, 10)
    assert D.newer_autosave(f) == a
    _age(a, -100)
    assert D.newer_autosave(f) is None


def test_untitled_recovery_uses_clean_exit_marker(tmp_path):
    assert D.recoverable_untitled(tmp_path) is None
    a = D.untitled_autosave_path(tmp_path)
    a.parent.mkdir(parents=True)
    a.write_text("{}")
    assert D.recoverable_untitled(tmp_path) == a
    D.mark_clean_exit(tmp_path)
    assert not a.exists() and D.recoverable_untitled(tmp_path) is None
    a.write_text("{}")
    _age(a, 50)
    assert D.recoverable_untitled(tmp_path) == a


def test_remove_file_tolerates_missing(tmp_path):
    D.remove_file(tmp_path / "nope")
    D.remove_file(None)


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
    s.autosave_root = tmp_path / "appdata"
    w = MainWindow(s)
    yield w
    w.doc.set_dirty(False)
    w.close()


def test_save_deletes_autosave(window, tmp_path, sample):
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    window.open_project(str(f))
    window.doc.set_dirty(True)
    window._autosave()
    assert D.autosave_path(f).is_file()
    assert window.save_project()
    assert not D.autosave_path(f).exists()


def test_clean_close_deletes_autosave(window, tmp_path, sample):
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    window.open_project(str(f))
    window.doc.set_dirty(True)
    window._autosave()
    window.doc.set_dirty(False)
    window.close()
    assert not D.autosave_path(f).exists()


def _stale_autosave(tmp_path, sample):
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    sample.meta.title = "Autosaved title"
    a = D.autosave_path(f)
    sample.save(a)
    _age(a, 30)
    return f, a


def test_open_recover(window, tmp_path, sample, monkeypatch):
    f, a = _stale_autosave(tmp_path, sample)
    monkeypatch.setattr(window, "_ask_recover", lambda what: True)
    window.open_project(str(f))
    assert window.doc.project.meta.title == "Autosaved title"
    assert window.doc.dirty
    assert window.doc.path == f
    assert a.exists()   # kept until the user saves
    assert "Autosaved" not in f.read_text(encoding="utf-8")


def test_open_discard_deletes_autosave(window, tmp_path, sample, monkeypatch):
    f, a = _stale_autosave(tmp_path, sample)
    monkeypatch.setattr(window, "_ask_recover", lambda what: False)
    window.open_project(str(f))
    assert window.doc.project.meta.title != "Autosaved title"
    assert not window.doc.dirty
    assert not a.exists()


def test_older_autosave_does_not_prompt(window, tmp_path, sample, monkeypatch):
    f, a = _stale_autosave(tmp_path, sample)
    _age(a, -200)
    monkeypatch.setattr(window, "_ask_recover", lambda what: pytest.fail("should not prompt"))
    window.open_project(str(f))


def test_untitled_autosave_and_recovery(window, monkeypatch):
    base = window.autosave_base()
    assert window.doc.path is None
    with window.doc.modify("edit"):
        window.doc.project.meta.title = "Untitled work"
    window._autosave()
    assert D.untitled_autosave_path(base).is_file()
    window.doc.set_dirty(False)
    window.doc.project.meta.title = "Fresh"
    monkeypatch.setattr(window, "_ask_recover", lambda what: True)
    assert window.offer_untitled_recovery()
    assert window.doc.project.meta.title == "Untitled work"
    assert window.doc.dirty


def test_untitled_discard(window, monkeypatch):
    with window.doc.modify("edit"):
        pass
    window._autosave()
    monkeypatch.setattr(window, "_ask_recover", lambda what: False)
    assert not window.offer_untitled_recovery()
    assert not D.untitled_autosave_path(window.autosave_base()).exists()


def test_autosave_failure_reported_once(window, tmp_path, sample, monkeypatch):
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    window.open_project(str(f))
    window.doc.set_dirty(True)
    from cmo_studio.model.project import Project

    def boom(self, path):
        raise OSError(28, "No space left")
    monkeypatch.setattr(Project, "save", boom)
    window._autosave()
    assert "Autosave failed" in window.statusBar().currentMessage()
    window.statusBar().clearMessage()
    window._autosave()
    assert window.statusBar().currentMessage() == ""   # no spam


# ---- regressions found while verifying 1.11.2 -------------------------------------------------------------

def _leftover_untitled(window):
    """A crash leftover: an untitled autosave newer than any clean exit, as a previous session would leave."""
    a = D.untitled_autosave_path(window.autosave_base())
    a.parent.mkdir(parents=True, exist_ok=True)
    window.doc.project.save(a)
    _age(a, 30)
    return a


def test_titled_window_keeps_untitled_crash_leftover(window, tmp_path, sample):
    """Starting the app with a project argument (or saving/closing a titled window) must not delete the
    unrecovered autosave of a previous crashed never-saved project."""
    a = _leftover_untitled(window)
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    window.open_project(str(f))
    window.doc.set_dirty(True)
    assert window.save_project()
    assert a.is_file(), "saving a titled project deleted another session's untitled autosave"
    window.doc.set_dirty(False)
    window.close()
    assert a.is_file(), "closing a titled window deleted another session's untitled autosave"
    assert D.recoverable_untitled(window.autosave_base()) == a


def test_save_as_from_untitled_removes_its_own_autosave(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    with window.doc.modify("edit"):
        window.doc.project.meta.title = "Brand new"
    window._autosave()
    a = D.untitled_autosave_path(window.autosave_base())
    assert a.is_file()
    target = tmp_path / "brand_new.cmoproj"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kw: (str(target), ""))
    assert window.save_project_as()
    assert target.is_file()
    assert not a.exists()


def test_confirm_discard_drops_autosave(window, tmp_path, sample, monkeypatch):
    """Discarding unsaved changes in the Save/Discard/Cancel box must not leave an autosave to 'recover'."""
    from PySide6.QtWidgets import QMessageBox
    f = tmp_path / "p.cmoproj"
    sample.save(f)
    window.open_project(str(f))
    window.doc.set_dirty(True)
    window._autosave()
    assert D.autosave_path(f).is_file()
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard)
    assert window._confirm_discard()
    assert not D.autosave_path(f).exists()


def test_confirm_discard_drops_untitled_autosave(window, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    with window.doc.modify("edit"):
        pass
    window._autosave()
    a = D.untitled_autosave_path(window.autosave_base())
    assert a.is_file()
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard)
    assert window._confirm_discard()
    assert not a.exists()
