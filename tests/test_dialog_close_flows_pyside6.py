"""Library dialogs override reject()/closeEvent(): closing must really close, ask once, and honour Cancel."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtWidgets import QMessageBox  # noqa: E402


@pytest.fixture
def window(tmp_path, sample, monkeypatch):
    from cmo_studio.settings import AppSettings
    from cmo_studio.ui.main_window import MainWindow
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr(AppSettings, "data_dir", staticmethod(lambda: tmp_path))
    s = AppSettings()
    s.q = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    s.tile_source = "None (offline grid)"
    s.autosave_root = tmp_path / "auto"
    w = MainWindow(s)
    w.show()
    w.doc.load(sample)
    yield w, app
    w.doc.set_dirty(False)
    w.close()


def _dialogs(w):
    from cmo_studio.ui.areas_library_ui import AreaLibraryDialog
    from cmo_studio.ui.callsigns_ui import CallsignLibraryDialog
    from cmo_studio.ui.templates_ui import TemplateLibraryDialog
    return [CallsignLibraryDialog, AreaLibraryDialog, TemplateLibraryDialog]


@pytest.mark.parametrize("which", [0, 1, 2])
@pytest.mark.parametrize("answer", ["clean", "cancel", "discard"])
def test_reject_closes_once(window, monkeypatch, which, answer):
    w, app = window
    dlg = _dialogs(w)[which](w.ctx, w)
    dlg.show()
    app.processEvents()
    asked = []

    def q(*a, **k):
        asked.append(1)
        return QMessageBox.StandardButton.Cancel if answer == "cancel" else QMessageBox.StandardButton.Discard
    monkeypatch.setattr(QMessageBox, "question", staticmethod(q))
    if answer != "clean":
        dlg.dirty = True
    dlg.reject()
    app.processEvents()
    if answer == "cancel":
        assert dlg.isVisible() and len(asked) == 1
        dlg.dirty = False
        dlg.reject()
    assert not dlg.isVisible()
    assert len(asked) == (0 if answer == "clean" else 1)


@pytest.mark.parametrize("which", [0, 1, 2])
def test_window_x_closes_and_honours_cancel(window, monkeypatch, which):
    w, app = window
    dlg = _dialogs(w)[which](w.ctx, w)
    dlg.show()
    app.processEvents()
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Cancel))
    dlg.dirty = True
    dlg.close()
    assert dlg.isVisible()
    dlg.dirty = False
    dlg.close()
    assert not dlg.isVisible()
