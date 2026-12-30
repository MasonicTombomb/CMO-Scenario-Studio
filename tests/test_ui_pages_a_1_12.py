"""1.12 pages A: empty-state hints and why-disabled tooltips on Units, Formations, Sides, Areas, Timeline."""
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


def _btn(root, text):
    return next(b for b in root.findChildren(QtWidgets.QPushButton) if b.text() == text)


def _label(view):
    return next(l for l in view.viewport().findChildren(QtWidgets.QLabel))


def _empty(window):
    from cmo_studio.model.project import Project
    window.doc.project = Project()
    window.doc.project.units.clear()
    window.doc.project.sides.clear()
    window.doc.project.formations.clear()
    window.doc.project.zones.clear()
    window.doc.project.reference_points.clear()
    window.doc.project.variants.clear()
    for pg in (window.units_page, window.formations_page, window.sides_page, window.areas_page,
               window.timeline_page):
        pg.refresh()


def test_units_empty_hint_and_filter_text(window):
    _empty(window)
    pg = window.units_page
    lab = _label(pg.table)
    assert "No units yet" in lab.text()
    assert not lab.isHidden()
    pg.filter.setText("zzz")
    assert "No units yet" in lab.text()   # nothing to filter: still say what to do first


def test_units_filtered_to_nothing_with_units(window, sample):
    window.doc.project = sample
    pg = window.units_page
    pg.refresh()
    assert pg.table.rowCount() > 0
    assert _label(pg.table).isHidden()
    pg.filter.setText("zzzzqqq")
    assert pg.table.rowCount() == 0
    assert _label(pg.table).text() == "No units match the filter."


def test_units_buttons_disabled_without_selection(window, sample):
    window.doc.project = sample
    pg = window.units_page
    pg.refresh()
    pg.table.clearSelection()
    for text in ("Edit selected...", "Assign to mission...", "Make formation", "Set group...",
                 "Toggle reinforcement", "Delete selected"):
        b = _btn(pg, text)
        assert not b.isEnabled(), text
        assert b.toolTip() == "Select one or more units in the table first."
    pg.table.selectRow(0)
    for text in ("Edit selected...", "Delete selected"):
        b = _btn(pg, text)
        assert b.isEnabled()
        assert b.toolTip() and "Select one" not in b.toolTip()
    assert _btn(pg, "Callsigns...").isEnabled()


def test_unit_form_note_and_tooltips(window, sample):
    window.doc.project = sample
    pg = window.units_page
    pg.refresh()
    form = pg.form
    form.set_unit("")
    assert form.header.text() == "No unit selected"
    assert not form.empty_note.isHidden()
    assert not form.body.isEnabled()
    assert "Select a unit" in form.body.toolTip()
    assert "Select a unit" in _btn(form, "Delete unit").toolTip()
    form.set_unit(sample.units[0].id)
    assert form.empty_note.isHidden()
    assert form.body.isEnabled()
    assert _btn(form, "Delete unit").toolTip() == "Delete this unit and anything it hosts"


def test_formations_sides_areas_hints(window):
    _empty(window)
    fp, sp, ap = window.formations_page, window.sides_page, window.areas_page
    assert "No formations yet" in _label(fp.list).text()
    assert not _label(fp.list).isHidden()
    for text in ("Duplicate", "Delete", "Put members on station now", "Show on map", "Remove", "Up", "Down",
                 "Make lead"):
        b = _btn(fp, text)
        assert not b.isEnabled(), text
        assert "Select" in b.toolTip(), text
    assert "No sides yet" in _label(sp.list).text()
    side_btns = [b for b in sp._side_btns]
    assert side_btns and all(not b.isEnabled() and "Select a side" in b.toolTip() for b in side_btns)
    assert "No areas yet" in _label(ap.zones).text()
    assert "No reference points yet" in _label(ap.rps).text()
    assert "Select an area or reference point" in ap.blank_note.text()
    ap.zone_form.set_zone("")
    assert not ap.zone_form.body.isEnabled()
    assert "Select an area" in ap.zone_form.body.toolTip()
    ap.rp_form.set_rp("")
    assert "Select a reference point" in ap.rp_form.body.toolTip()


def test_formations_enable_with_formation(window, sample):
    window.doc.project = sample
    fp = window.formations_page
    fp.refresh()
    from cmo_studio.model.project import Formation
    u = sample.units[0]
    f = Formation(name="F1", side=u.side, lead=u.id)
    sample.formations.append(f)
    fp.select_formation(f.id)
    assert _btn(fp, "Duplicate").isEnabled()
    assert _btn(fp, "Add...").isEnabled()
    assert not _btn(fp, "Remove").isEnabled()      # no member selected
    assert _label(fp.list).isHidden()


def test_timeline_empty_text(window):
    _empty(window)
    tp = window.timeline_page
    assert not tp.canvas.rows
    assert "Events tab" in tp.canvas.empty_text
    tp.filter.setText("nothing")
    assert tp.canvas.empty_text == tp.EMPTY_FILTERED
    tp.canvas.grab()  # paints the hint without error
    for text in ("Fit", "Zoom in", "Zoom out"):
        assert _btn(tp, text).toolTip()


def test_stations_hint_follows_selection(window):
    from cmo_studio.model import Formation
    pg = window.formations_page
    window.tabs.setCurrentWidget(pg)
    pg.refresh()
    assert pg.table_hint.text().startswith("Select a formation")
    with window.doc.modify("add formation", "formation", None):
        window.doc.project.formations.append(Formation(name="Empty"))
    pg.refresh()
    pg.list.setCurrentRow(pg.list.count() - 1)
    assert "no members yet" in pg.table_hint.text()
