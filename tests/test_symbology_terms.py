"""1.13: NATO / APP-6 map symbols setting, and the terms / privacy / licence text and its first-start gate."""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from cmo_studio import legal  # noqa: E402
from cmo_studio.ui.map import symbols  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _settings(tmp_path):
    from PySide6.QtCore import QSettings

    from cmo_studio.settings import AppSettings
    s = AppSettings()
    s.q = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    s.q.setValue("cmo_dir", "")
    s.tile_source = "None (offline grid)"
    s.autosave_root = tmp_path / "appdata"
    return s


@pytest.fixture
def window(app, tmp_path):
    from cmo_studio.ui.main_window import MainWindow
    w = MainWindow(_settings(tmp_path))
    w._notify = lambda *a: None
    yield w
    w.doc.set_dirty(False)
    w.close()


# ------------------------------------------------------------------ symbols
def test_affiliation_from_postures():
    from cmo_studio.model.project import Project, Side
    p = Project()
    a, b, c, d, e = (Side(name=n) for n in "ABCDE")
    p.sides = [a, b, c, d, e]
    a.postures = {b.id: "H", c.id: "N", d.id: "F"}
    assert symbols.affiliation(p, a.id, a.id) == "F"       # own side
    assert symbols.affiliation(p, b.id, a.id) == "H"
    assert symbols.affiliation(p, c.id, a.id) == "N"
    assert symbols.affiliation(p, d.id, a.id) == "F"
    assert symbols.affiliation(p, e.id, a.id) == "U"       # no posture set
    assert symbols.affiliation(p, b.id, "") == "U"         # no side to view from


def test_dimension_of_unit_types():
    assert [symbols.dimension(t) for t in ("Aircraft", "Ship", "Submarine", "Facility", "GroundUnit")] == \
        ["air", "surface", "subsurface", "ground", "ground"]


@pytest.mark.parametrize("aff", ["F", "H", "N", "U"])
@pytest.mark.parametrize("dim", ["air", "ground", "surface", "subsurface"])
def test_every_frame_is_drawable_and_centred(app, aff, dim):
    r = symbols.frame_path(aff, dim, 10).boundingRect()
    assert not r.isEmpty()
    assert r.width() < 40 and r.height() < 40
    assert abs(r.center().x()) < 1.0
    if dim == "air":
        assert r.center().y() < 0.5      # the frame sits on the upper half
    if dim == "subsurface":
        assert r.center().y() > -0.5


def test_unit_type_is_looked_up_once(window):
    from types import SimpleNamespace
    calls = []

    def get(utype, dbid):
        calls.append(dbid)
        return SimpleNamespace(category="Fixed Wing", subtype="Fighter")

    page = window.map_page
    window.ctx.dbm.db = SimpleNamespace(get=get, path=Path("x.db3"), close=lambda: None)
    u = SimpleNamespace(type="Aircraft", dbid=7)
    assert page.map.unit_kind(u) == page.map.unit_kind(u) == ("Fixed Wing", "Fighter")
    assert calls == [7]
    page.map.unit_kind(SimpleNamespace(type="Ship", dbid=7))
    assert calls == [7, 7]
    window.ctx.dbm.db = None
    assert page.map.unit_kind(u) == ("", "")


# ------------------------------------------------------------------ setting
def test_symbology_setting_defaults_and_rejects_junk(tmp_path):
    s = _settings(tmp_path)
    assert s.symbology == "studio"
    s.symbology = "nato"
    assert s.symbology == "nato"
    s.symbology = "bogus"
    assert s.symbology == "studio"


def test_settings_dialog_saves_symbology(app, tmp_path):
    from cmo_studio.ui.dialogs import SettingsDialog
    s = _settings(tmp_path)
    d = SettingsDialog(s)
    assert d.symbols.currentData() == "studio"
    d.symbols.setCurrentIndex(d.symbols.findData("nato"))
    d._ok()
    assert s.symbology == "nato"
    assert SettingsDialog(s).symbols.currentData() == "nato"


def _pixels(widget, rgb):
    img = widget.grab().toImage()
    n = 0
    for y in range(0, img.height(), 1):
        for x in range(0, img.width(), 1):
            c = img.pixelColor(x, y)
            if (c.red(), c.green(), c.blue()) == rgb:
                n += 1
    return n


def test_map_draws_nato_frames_only_in_nato_mode(window):
    w = window
    w.open_project(str(ROOT / "examples" / "Baltic Sentinel.cmoproj"))
    w.show()                               # pages fill their combos when first shown
    w.tabs.setCurrentWidget(w.map_page)
    QtWidgets.QApplication.processEvents()
    m = w.map_page.map
    m.resize(900, 600)
    m.center_on(60.0, 26.3, 7)
    friendly, hostile = (0x80, 0xe0, 0xff), (0xff, 0x80, 0x80)
    assert w.map_page.map.symbology == "studio"
    assert _pixels(m, friendly) == 0 and _pixels(m, hostile) == 0
    w.settings.symbology = "nato"
    w.map_page.apply_symbology()
    assert m.symbology == "nato"
    assert _pixels(m, friendly) > 20       # NATO side's own units
    assert _pixels(m, hostile) > 20        # Russia is hostile to NATO
    # seen from Russia's side, Russian units are friendly: the NATO frames turn red and the pale blue is the Russian
    nato_blue = _pixels(m, friendly)
    ru = next(x for x in w.doc.project.sides if x.name == "Russia")
    w.map_page.side_combo.setCurrentIndex(w.map_page.side_combo.findData(ru.id))   # as a user would: fires the repaint
    assert w.map_page.current_side() == ru.id
    assert _pixels(m, friendly) != nato_blue


# ------------------------------------------------------------------ terms
def test_terms_file_in_repo_matches_the_in_app_text():
    on_disk = (ROOT / "TERMS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert on_disk == legal.TERMS_MD


def test_terms_text_covers_the_essentials():
    t = legal.TERMS_MD
    assert legal.TERMS_VERSION in t
    for needle in ("MIT License", "without warranty", "not liable", "does not collect", "api.github.com",
                   "Esri", "OpenStreetMap", "OpenTopoMap", "not affiliated", "THIRD_PARTY_NOTICES"):
        assert needle.lower() in t.lower(), needle


def test_terms_names_every_network_host_the_studio_uses():
    from urllib.parse import urlparse

    from cmo_studio import updater
    from cmo_studio.settings import TILE_SOURCES
    t = legal.TERMS_MD.lower()
    assert urlparse(updater.API_LATEST).hostname in t
    for name, (url, _, _) in TILE_SOURCES.items():
        if url:
            assert name.split()[0].lower() in t, name


def test_gate_skips_when_current_terms_accepted(app, tmp_path, monkeypatch):
    from cmo_studio.ui import dialogs
    s = _settings(tmp_path)
    s.accepted_terms = legal.TERMS_VERSION
    monkeypatch.setattr(dialogs.TermsDialog, "exec", lambda self: pytest.fail("must not ask again"))
    assert dialogs.terms_accepted(s) is True


def test_gate_decline_remembers_nothing_and_accept_remembers_version(app, tmp_path, monkeypatch):
    from cmo_studio.ui import dialogs
    s = _settings(tmp_path)
    monkeypatch.setattr(dialogs.TermsDialog, "exec", lambda self: 0)
    assert dialogs.terms_accepted(s) is False
    assert s.accepted_terms == ""
    monkeypatch.setattr(dialogs.TermsDialog, "exec", lambda self: 1)
    assert dialogs.terms_accepted(s) is True
    assert s.accepted_terms == legal.TERMS_VERSION
    s.accepted_terms = "2020-01-01"        # an older version of the terms: ask again
    monkeypatch.setattr(dialogs.TermsDialog, "exec", lambda self: 0)
    assert dialogs.terms_accepted(s) is False


def test_terms_dialog_modes_and_help_menu(app, window):
    from cmo_studio.ui.dialogs import TermsDialog
    first = TermsDialog(require=True)
    assert {b.text() for b in first.findChildren(QtWidgets.QPushButton)} == {"I accept", "Decline and exit"}
    assert "no warranty" in first.text.toPlainText().lower()
    view = TermsDialog()
    assert [b.text() for b in view.findChildren(QtWidgets.QPushButton)] == ["Close"]
    help_menu = next(a.menu() for a in window.menuBar().actions() if a.text() == "&Help")
    assert "Terms, privacy and licence..." in [a.text() for a in help_menu.actions()]


@pytest.mark.parametrize("dim", ["air", "ground", "surface", "subsurface"])
def test_unknown_frame_has_no_hole(app, dim):
    from PySide6.QtCore import QPointF
    assert symbols.frame_path("U", dim, 10).contains(QPointF(0, 0))
