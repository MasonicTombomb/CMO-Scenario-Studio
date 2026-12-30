"""Settings written by the PyQt6 build must read back identically under PySide6.

Qt's registry/ini backends are C++ and shared, so the risk is only in the Python value conversion: single-item
lists, 'true' strings, ints stored as strings, QByteArray window state.
"""
import os
import sys
import uuid

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QByteArray, QSettings  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _settings_on(q):
    from cmo_studio.settings import AppSettings
    s = AppSettings()
    s.q = q
    return s


def _ini(tmp_path, text):
    p = tmp_path / "s.ini"
    p.write_text("[General]\n" + text, encoding="utf-8")
    return _settings_on(QSettings(str(p), QSettings.Format.IniFormat))


def test_ini_as_written_by_qt(app, tmp_path):
    a, b = tmp_path / "a.cmoproj", tmp_path / "b.cmoproj"
    a.write_text("x"), b.write_text("x")
    s = _ini(tmp_path, f'recent_files={a.as_posix()}, {b.as_posix()}\ncheck_updates=true\nautosave_minutes=7\n'
                       'skipped_version=1.12.0\naccepted_terms=2026-12-30\nsymbology=nato\n'
                       'tile_source=Esri World Imagery\n')
    assert len(s.recent_files) == 2
    assert s.check_updates is True and s.autosave_minutes == 7
    assert s.skipped_version == "1.12.0" and s.accepted_terms == "2026-12-30"
    assert s.symbology == "nato" and s.tile_source == "Esri World Imagery"


def test_single_item_recent_list(app, tmp_path):
    a = tmp_path / "a.cmoproj"
    a.write_text("x")
    s = _ini(tmp_path, f"recent_files={a.as_posix()}\ncheck_updates=false\nautosave_minutes=oops\n")
    assert s.recent_files == [a.as_posix()]
    assert s.check_updates is False
    assert s.autosave_minutes == 5      # unparseable -> default


def test_empty_and_missing(app, tmp_path):
    s = _ini(tmp_path, "recent_files=@Invalid()\n")
    assert s.recent_files == [] and s.check_updates is True and s.accepted_terms == ""
    assert s.skipped_version == "" and s.symbology == "studio"


def test_recent_roundtrip_one_and_many(app, tmp_path):
    files = []
    for n in "abc":
        p = tmp_path / f"{n}.cmoproj"
        p.write_text("x")
        files.append(str(p))
    s = _ini(tmp_path, "")
    s.add_recent(files[0])
    s2 = _settings_on(QSettings(s.q.fileName(), QSettings.Format.IniFormat))
    assert s2.recent_files == [files[0]]
    s2.add_recent(files[1]), s2.add_recent(files[2])
    s3 = _settings_on(QSettings(s.q.fileName(), QSettings.Format.IniFormat))
    assert s3.recent_files == [files[2], files[1], files[0]]


def test_window_state_restores_across_windows(app, tmp_path):
    from cmo_studio.ui.main_window import MainWindow
    ini = str(tmp_path / "w.ini")

    def make():
        s = _settings_on(QSettings(ini, QSettings.Format.IniFormat))
        s.q.setValue("cmo_dir", "")
        s.tile_source = "None (offline grid)"
        s.autosave_root = tmp_path / "appdata"
        w = MainWindow(s)
        w._notify = lambda *a: None
        return w

    w = make()
    w.show()
    app.processEvents()
    w.db_dock.setFloating(False)
    w.resizeDocks([w.db_dock], [333], __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.Orientation.Horizontal)
    app.processEvents()
    want = bytes(w.saveState())
    width = w.db_dock.width()
    w.doc.set_dirty(False)
    w.close()
    raw = QSettings(ini, QSettings.Format.IniFormat).value("window_state")
    assert bytes(raw) == want                       # ini round trip keeps the bytes
    w2 = make()
    w2.show()
    app.processEvents()
    assert w2.db_dock.width() == width
    w2.doc.set_dirty(False)
    w2.close()


@pytest.mark.skipif(sys.platform != "win32", reason="registry")
def test_registry_values_as_qt_writes_them(app):
    import winreg
    org, name = "ZZCmoStudioTest" + uuid.uuid4().hex[:6], "ZZ Test"
    path = rf"Software\{org}\{name}"
    key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, path)
    try:
        def put(k, v, t):
            winreg.SetValueEx(key, k, 0, t, v)
        put("recent_files", [__file__], winreg.REG_MULTI_SZ)          # single-item list
        put("check_updates", "true", winreg.REG_SZ)
        put("autosave_minutes", 9, winreg.REG_DWORD)
        put("skipped_version", "1.12.0", winreg.REG_SZ)
        put("symbology", "nato", winreg.REG_SZ)
        QSettings(org, name).setValue("window_state", QByteArray(b"\x01\x02abc"))   # Qt's own writer
        s = _settings_on(QSettings(org, name))
        assert s.recent_files == [__file__]
        assert s.check_updates is True and s.autosave_minutes == 9
        assert s.skipped_version == "1.12.0" and s.symbology == "nato"
        st = s.value("window_state")
        assert bytes(st) == b"\x01\x02abc"
        win = QtWidgets.QMainWindow()
        assert win.restoreState(st) in (True, False)     # garbage state must not raise
        s.q.clear()
        s.q.sync()
    finally:
        winreg.CloseKey(key)
        for p in (path, rf"Software\{org}"):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, p)
            except OSError:
                pass
