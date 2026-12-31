"""Which mark each unit gets, and that every mark can be drawn."""
import os
from pathlib import Path

import pytest

from cmo_studio.model.callsigns import TYPE_ROLES
from cmo_studio.model.symbology import AIRCRAFT_MARKS, resolve

# every (unit type, category, type) in DB3K_520
TYPES = [line.split("\t") for line in
         (Path(__file__).with_name("data_db3k_types.tsv")).read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("utype,category,subtype", TYPES)
def test_every_database_type_has_a_mark(utype, category, subtype):
    mark = resolve(utype, category, subtype, "")
    assert mark.icons or mark.text
    assert mark.text != "GND"
    assert utype not in ("Ship", "Submarine") or mark.text


def test_callsign_types_are_all_marked():
    assert set(TYPE_ROLES) <= set(AIRCRAFT_MARKS)


@pytest.mark.parametrize("args,icons,text", [
    (("Aircraft", "Fixed Wing", "Multirole (Fighter/Attack)"), (), "F/A"),
    (("Aircraft", "Fixed Wing", "Area Surveillance"), (), "AS"),
    (("Aircraft", "Helicopter", "Anti-Submarine Warfare (ASW)"), ("rotary",), "S"),
    (("Aircraft", "", ""), ("plane",), ""),
    (("GroundUnit", "Infantry", "", "Rifleman"), ("rifle",), ""),
    (("GroundUnit", "Infantry", "", "Automatic Rifleman"), ("lmg",), ""),
    (("GroundUnit", "Infantry", "", "Combat Swimmer [DPD]"), ("swimmer",), ""),
    (("GroundUnit", "Recon", "", "BRDM-2"), ("recon",), ""),
    (("GroundUnit", "Infantry", "", "RG-31 Nyala"), ("infantry",), ""),
    (("Facility", "Mobile Personnel", "Special Forces", "Inf Plt (US Navy SEAL Platoon)"), ("swimmer",), "SOF"),
    (("Facility", "Mobile Personnel", "Anti Tank", "Anti-Tank Sec (M40 Recoilless Rifle)"), ("antitank",), ""),
    (("Facility", "Mobile Personnel", "SSM", "ATGM Plt (Spike LR)"), ("antitank",), ""),
    (("Facility", "Mobile Vehicle(s)", "Armored", "ATGM Plt (x)"), ("antitank", "armour"), ""),
    (("Facility", "Mobile Vehicle(s)", "Motorized", "ATGM Plt (x)"), ("antitank", "motor"), ""),
    (("Facility", "Mobile Vehicle(s)", "Mechanized", "Mortar Plt (x)"), ("mortar", "armour"), ""),
    (("Facility", "Mobile Vehicle(s)", "Mechanized", "Mech Inf Plt (Armored x 4)"), ("infantry", "armour"), ""),
    (("Facility", "Building (Surface)", "None", "Diesel Bunker"), (), "FUEL"),
    (("Facility", "Mobile Personnel", "Infantry", "Inf Plt (C-UAV)"), ("infantry",), ""),
    (("Facility", "Building (Surface)", "None", "Single-Unit Airfield (1x Runway)"), (), "AB"),
    (("Facility", "Structure (Open)", "None", "Structure (Bridge)"), (), "BRG"),
    (("Ship", "Auxiliary", "T-AO - MSC Fleet Oiler"), (), "T-AO"),
    (("Ship", "Auxiliary", "APB/APL - Accomodation Ship"), (), "APB"),
    (("Ship", "", "", "DDG 51 Arleigh Burke"), (), "DDG"),
    (("Facility", "", "", "SAM Bn (SA-21)"), ("airdefence", "missile"), ""),
])
def test_marks(args, icons, text):
    mark = resolve(*args)
    assert (mark.icons, mark.text) == (icons, text)


def test_echelon_and_installation():
    mobile = resolve("Facility", "Mobile Vehicle(s)", "SAM", "SAM Bn (SA-10)")
    assert (mobile.echelon, mobile.installation) == ("||", False)
    fixed = resolve("Facility", "Building (Surface)", "Radar", "Radar (FPS-117)")
    assert (fixed.echelon, fixed.installation) == ("", True)
    assert resolve("Facility", "Underwater", "None", "Bottom Fixed Array").dim == "subsurface"


@pytest.mark.parametrize("aff", ["F", "H", "N", "U"])
def test_every_mark_draws(aff):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtGui import QColor, QImage, QPainter, QPen

    from cmo_studio.ui.map import symbols
    app = widgets.QApplication.instance() or widgets.QApplication([])
    img = QImage(80, 80, QImage.Format.Format_ARGB32)
    p = QPainter(img)
    p.translate(40, 40)
    marks = {resolve(u, c, s, "") for u, c, s in TYPES}
    marks |= {resolve("GroundUnit", "Infantry", "", n) for n in ("Rifleman", "MG Team", "Combat Swimmer")}
    for mark in marks:
        symbols.draw_symbol(p, mark, aff, 11, QColor(symbols.FILL[aff]), QPen(QColor("#000000")))
    p.end()
    assert app is not None
