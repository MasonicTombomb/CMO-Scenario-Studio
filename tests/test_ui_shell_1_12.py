"""1.12 shell: tab count badges, issue badge, Database dock auto-hide, tab tooltips."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from cmo_studio.model.project import Event, Script  # noqa: E402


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
    w.show()
    app.processEvents()
    yield w
    w.doc.set_dirty(False)
    w.close()


def _text(w, page):
    return w.tabs.tabText(w.tabs.indexOf(page))


def test_count_badges(window):
    w = window
    assert _text(w, w.events_page) == "Events"
    with w.doc.modify("Add events"):
        w.doc.project.events.extend([Event(name="a"), Event(name="b")])
    assert _text(w, w.events_page) == "Events (2)"
    with w.doc.modify("Add script"):
        w.doc.project.scripts.append(Script())
    assert _text(w, w.scripts_page) == "Scripts (1)"
    assert _text(w, w.sides_page) == "Sides"
    with w.doc.modify("Clear"):
        w.doc.project.events.clear()
    assert _text(w, w.events_page) == "Events"
    # menu / palette names stay plain
    assert all("(" not in n for n, *_ in w.search_commands()[:13])


def test_issue_badge(window):
    from PySide6.QtGui import QColor
    w = window
    i = w.tabs.indexOf(w.export_page)
    bar = w.tabs.tabBar()
    w._set_issue_badge(2, 1)
    assert w.tabs.tabText(i) == "Build && Export  (2 errors, 1 warning)"
    assert w.tabs.tabText(i).replace("&&", "&").startswith("Build & Export")
    assert bar.tabTextColor(i) == QColor("#e06c6c")
    assert w.issues_dock.windowTitle() == "Issues  (2 errors, 1 warning)"
    w._set_issue_badge(0, 3)
    assert bar.tabTextColor(i) == QColor("#e5c07b")
    assert "3 warnings" in w.tabs.tabText(i)
    w._set_issue_badge(0, 0)
    assert w.tabs.tabText(i) == "Build && Export" and w.issues_dock.windowTitle() == "Issues"
    assert bar.tabData(i) == "Build & Export"


def test_issue_badge_from_validation(window):
    w = window
    w.issues.run()
    errs, warns = w._issue_counts
    assert (errs or warns) == bool("(" in w.tabs.tabText(w.tabs.indexOf(w.export_page)))


def test_dock_auto_hide_and_manual_override(window, app):
    w = window
    w.tabs.setCurrentWidget(w.map_page)
    assert not w.db_dock.isHidden()
    w.tabs.setCurrentWidget(w.events_page)
    assert w.db_dock.isHidden()
    w.tabs.setCurrentWidget(w.units_page)
    assert not w.db_dock.isHidden()
    # user closes it on a DB tab: stays closed on other DB tabs
    w.db_dock.hide()
    w.tabs.setCurrentWidget(w.map_page)
    assert w.db_dock.isHidden()
    w.db_dock.show()
    w.tabs.setCurrentWidget(w.scenario_page)
    assert w.db_dock.isHidden()
    # user opens it on a non-DB tab: stays open there
    w.db_dock.show()
    w.tabs.setCurrentWidget(w.sides_page)
    assert not w.db_dock.isHidden()


def test_floating_dock_not_hidden(window):
    w = window
    w.db_dock.setFloating(True)
    w.tabs.setCurrentWidget(w.events_page)
    assert not w.db_dock.isHidden()


def test_tab_tooltips(window):
    w = window
    for i in range(w.tabs.count()):
        tip = w.tabs.tabToolTip(i)
        assert tip and tip.endswith(".") and len(tip) < 80


def test_badge_colour_survives_theme(window, app):
    from cmo_studio.ui.theme import apply_dark_theme
    w = window
    w.issues._timer.stop()
    apply_dark_theme(app)
    try:
        i = w.tabs.indexOf(w.export_page)
        w._set_issue_badge(2, 0)
        app.processEvents()
        img = w.tabs.tabBar().grab(w.tabs.tabBar().tabRect(i)).toImage()
        red = sum(1 for x in range(img.width()) for y in range(img.height())
                  if img.pixelColor(x, y).red() > 180 and img.pixelColor(x, y).green() < 140)
        assert red > 50
    finally:
        app.setStyleSheet("")
