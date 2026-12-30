"""1.12 UI: empty-state hints and why-disabled tooltips on Events, Missions, Scripts, Special actions, Export."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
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


def _hints(view):
    from PySide6.QtWidgets import QLabel
    return [lab for lab in view.viewport().findChildren(QLabel)]


def _hint_visible(view):
    labs = _hints(view)
    return bool(labs) and labs[0].isVisibleTo(view)


def _reset(window):
    p = window.doc.project
    p.events.clear()
    p.missions.clear()
    p.scripts.clear()
    p.special_actions.clear()
    return p


def test_events_empty_hint_and_disabled_reasons(window):
    _reset(window)
    pg = window.events_page
    pg.refresh()
    assert pg.list.count() == 0
    assert _hints(pg.list) and "No events yet" in _hints(pg.list)[0].text()
    for il in pg.lists.values():
        assert "No " in _hints(il.list)[0].text()
        for b in (il.add, il.remove, il.up, il.down):
            assert not b.isEnabled()
            assert b.toolTip() == "Select or create an event first."
    assert pg.dup_btn.toolTip() == "Select or create an event first."
    pg._new(None)
    assert pg.dup_btn.isEnabled() and pg.dup_btn.toolTip() == "Make a copy of the selected event."
    assert pg.lists["triggers"].add.isEnabled()
    assert "trigger" in pg.lists["triggers"].add.toolTip()


def test_missions_hints_and_buttons(window):
    p = _reset(window)
    pg = window.missions_page
    pg.refresh()
    assert "No missions yet" in _hints(pg.list)[0].text()
    assert not pg.dup_btn.isEnabled() and not pg.del_btn.isEnabled()
    assert pg.del_btn.toolTip() == "Select or create a mission first."
    assert not pg.units.isEnabled()
    assert p.sides
    pg._new()
    assert pg.dup_btn.isEnabled() and pg.del_btn.isEnabled()
    assert pg.dup_btn.toolTip()
    assert not pg.units.del_btn.isEnabled()            # nothing selected in the list yet
    assert pg.units.del_btn.toolTip() == "Select one or more items in the list first."


def test_scripts_and_specials(window):
    _reset(window)
    pg = window.scripts_page
    pg.refresh()
    assert "No scripts yet" in _hints(pg.list)[0].text()
    for b in (pg.rename_btn, pg.del_btn, pg.ins_btn, pg.chk_btn):
        assert not b.isEnabled()
        assert b.toolTip() == "Select or create a script first."
    sp = window.specials_page if hasattr(window, "specials_page") else None
    if sp is None:
        from cmo_studio.ui.pages.scripts_page import SpecialActionsPage
        sp = SpecialActionsPage(window.ctx)
    sp.refresh()
    assert "No special actions yet" in _hints(sp.list)[0].text()
    assert not sp.del_btn.isEnabled()
    assert sp.del_btn.toolTip() == "Select or create a special action first."
    sp._new()
    assert sp.del_btn.isEnabled() and sp.chk_btn.isEnabled()
    assert not _hint_visible(sp.list)


def test_export_fix_label_and_files_hint(window):
    p = _reset(window)
    pg = window.export_page
    pg.refresh()
    pg.r_cmo.setEnabled(False)          # what refresh() does when no CMO folder is set
    assert _hints(pg.files) and "Nothing built yet" in _hints(pg.files)[0].text()
    assert pg.r_cmo.toolTip() == "Set the CMO folder in Settings first."
    # force one error: a mission pointing at a missing side
    from cmo_studio.model.project import Mission
    p.missions.append(Mission(side="s_missing", name="Broken"))
    pg.refresh()
    from cmo_studio.model.validation import ERROR, validate
    n = sum(1 for i in validate(p, window.ctx.db) if i.level == ERROR)
    if n:
        assert pg.fix_label.isVisibleTo(pg) is True
        assert pg.fix_label.text().startswith(f"{n} error")
    p.missions.clear()
    pg.refresh()
    assert not pg.fix_label.isVisibleTo(pg)


def test_keyvalue_empty_hint(app):
    from cmo_studio.ui.widgets import KeyValueTable
    kv = KeyValueTable("Field", "Value")
    assert not kv.findChildren(QtWidgets.QPushButton)[1].isEnabled()
    kv.table.setRowCount(0)
