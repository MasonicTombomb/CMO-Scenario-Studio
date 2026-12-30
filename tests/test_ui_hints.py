from PySide6.QtWidgets import QApplication, QListWidget, QPushButton

from cmo_studio.ui.hints import attach_empty_hint, explain_disabled

_app = QApplication.instance() or QApplication([])


def test_empty_hint_follows_row_count():
    lw = QListWidget()
    lw.resize(300, 200)
    lw.show()
    lab = attach_empty_hint(lw, "Nothing yet")
    assert lab.isVisible()
    lw.addItem("x")
    assert not lab.isVisible()
    lw.clear()
    assert lab.isVisible()
    assert lab.geometry() == lw.viewport().rect()


def test_explain_disabled_swaps_tooltip():
    b = QPushButton("Go")
    b.setToolTip("Runs it")
    explain_disabled(b, "Select a unit first")
    b.setEnabled(False)
    assert b.toolTip() == "Select a unit first"
    b.setEnabled(True)
    assert b.toolTip() == "Runs it"
    b.setEnabled(False)
    assert b.toolTip() == "Select a unit first"


def test_main_window_closes_and_process_exits_cleanly(tmp_path):
    """Hints watch their model; a slot touching the deleted viewport used to abort the process at shutdown."""
    import os
    import subprocess
    import sys
    code = (
        "from PySide6.QtCore import QSettings\n"
        "from PySide6.QtWidgets import QApplication\n"
        "from cmo_studio.settings import AppSettings\n"
        "from cmo_studio.ui.main_window import MainWindow\n"
        "import sys\n"
        "app = QApplication([])\n"
        "s = AppSettings(); s.q = QSettings(sys.argv[1] + '/s.ini', QSettings.Format.IniFormat)\n"
        "s.q.setValue('cmo_dir', ''); s.tile_source = 'None (offline grid)'\n"
        "from pathlib import Path; s.autosave_root = Path(sys.argv[1]) / 'as'\n"
        "w = MainWindow(s); w.show(); app.processEvents(); w.doc.set_dirty(False); w.close(); del w\n"
    )
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", CMO_STUDIO_NO_UPDATE_CHECK="1")
    r = subprocess.run([sys.executable, "-I", "-c", code, str(tmp_path)], env=env, capture_output=True, text=True,
                       timeout=120)
    assert r.returncode == 0, r.stderr
