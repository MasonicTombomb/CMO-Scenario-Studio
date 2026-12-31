"""Order of battle tree, availability and the intelligence picture."""
import os
from pathlib import Path

import pytest

from cmo_studio.export import Exporter
from cmo_studio.export.compiler import compile_build_data
from cmo_studio.export.html import oob_html
from cmo_studio.model import compare, orbat
from cmo_studio.model.briefing_pack import opord_html
from cmo_studio.model.project import (Action, Condition, Deployment, Event, Formation, IntelReport, Mission, OrbatNode, Project,
                                      Trigger, Unit, Zone, new_project)
from cmo_studio.model.validation import validate
from cmo_studio.tools.lua_engine import dry_run_build


def _scenario():
    p = new_project("Intel")
    blue, red = p.sides
    p.units = [Unit(side=blue.id, type="Ship", dbid=1, db_name="DDG Blue", name="Blue One", lat=59.0, lon=20.0),
               Unit(side=red.id, type="Ship", dbid=2, db_name="SECRETCLASS", name="Red Secret", count=7,
                    lat=60.1234, lon=27.4321)]
    return p, blue, red


def test_round_trip_and_cleanup():
    p, blue, red = _scenario()
    node = OrbatNode(side=red.id, name="Baltic Fleet", level="Fleet")
    p.orbat.append(node)
    p.units[1].orbat, p.units[1].status = node.id, "damaged"
    p.intel.append(orbat.report_from_unit(p, blue.id, p.units[1]))
    blue.use_intel = True
    q = Project.from_json(p.to_json())
    assert q.to_dict() == p.to_dict()

    q.remove_unit(q.units[1].id)
    assert q.intel[0].unit == "" and q.intel[0].db_name == "SECRETCLASS"      # still believed
    q.remove_side(red.id)
    assert q.orbat == [] and q.intel == []


def test_tree_moves_do_not_loop_and_removal_keeps_contents():
    p, _blue, red = _scenario()
    fleet, group = OrbatNode(side=red.id, name="F"), OrbatNode(side=red.id, name="G")
    p.orbat = [fleet, group]
    assert orbat.move_node(p, group.id, fleet.id)
    assert not orbat.move_node(p, fleet.id, group.id)
    p.units[1].orbat = group.id
    orbat.remove_node(p, group.id)
    assert p.units[1].orbat == fleet.id


def test_build_tree_from_groups():
    p, _blue, red = _scenario()
    p.units[1].group = "SAG"
    assert orbat.build_tree(p, red.id) == 1
    assert [n.name for n in p.orbat] == ["SAG"] and p.units[1].orbat == p.orbat[0].id


def test_intel_briefing_never_shows_the_truth():
    p, blue, red = _scenario()
    assert "SECRETCLASS" in opord_html(p, blue.id)             # off by default: unchanged behaviour
    blue.use_intel = True
    html = opord_html(p, blue.id)
    assert "SECRETCLASS" not in html and "Red Secret" not in html and "60.12" not in html
    p.intel.append(IntelReport(observer=blue.id, target=red.id, type="Ship", db_name="Phantom", count=3,
                               confidence="estimated"))
    html = opord_html(p, blue.id)
    assert "Phantom (estimated)" in html and "location unknown" in html and "SECRETCLASS" not in html


def test_built_scenario():
    p, blue, red = _scenario()
    before = compile_build_data(p)
    p.intel.append(IntelReport(observer=blue.id, target=red.id, db_name="Phantom", lat=1.0, lon=2.0, mark=True))
    assert compile_build_data(p)["RPS"] != before["RPS"]      # a ticked report is enough
    p.intel.append(IntelReport(observer=blue.id, target=red.id, db_name="Phantom", lat=3.0, lon=4.0, mark=True))
    marks = compile_build_data(p)["RPS"]
    assert [(m["side"], m["name"]) for m in marks] == [("Blue", "SUSPECTED Phantom"), ("Blue", "SUSPECTED Phantom 2")]
    assert len(compile_build_data(p)["UNITS"]) == 2            # a false report never becomes a unit

    p.units[1].status = "repair"
    assert [u["name"] for u in compile_build_data(p)["UNITS"]] == ["Blue One"]
    assert len(p.units) == 2                                   # the project itself is untouched
    assert any("not built" in i.message for i in validate(p))


def test_unit_out_of_action_is_absent_everywhere():
    p, blue, red = _scenario()
    carrier = p.units[0]
    carrier.name, carrier.status = "Broken Carrier", "repair"
    p.units.append(Unit(side=blue.id, type="Aircraft", dbid=3, db_name="Jet", name="Lost Jets", host=carrier.id))
    assert "Jet" not in opord_html(p, blue.id) and "Broken Carrier" not in opord_html(p, blue.id)
    assert "DDG Blue" not in opord_html(p, red.id)


def test_intel_hides_enemy_areas_and_event_codewords():
    p, blue, red = _scenario()
    p.zones.append(Zone(side=red.id, name="SECRET_AREA", points=[[0, 0], [0, 10], [10, 10], [10, 0]]))
    p.events.append(Event(name="Red ambush", actions=[Action("SetFlag", {"Key": "AMBUSH"})]))
    p.intel.append(IntelReport(observer=blue.id, target=red.id, db_name="X", lat=5.0, lon=5.0, source="SIGINT"))
    blue.use_intel = True
    html = opord_html(p, blue.id)
    assert "SECRET_AREA" not in html and "AMBUSH" not in html and "source: SIGINT" in html


def test_export_survives_references_to_an_unbuilt_unit(tmp_path, lua_dll):
    p, blue, red = _scenario()
    gone = p.units[1]
    gone.status, gone.reserve = "unavailable", True
    p.events.append(Event(name="E", triggers=[Trigger("UnitDestroyed", {"SpecificUnit": gone.id})],
                          conditions=[Condition("UnitAlive", {"Unit": gone.id})],
                          actions=[Action("SpawnUnit", {"Unit": gone.id})]))
    p.missions.append(Mission(side=blue.id, name="Hit", mclass="strike", subtype="sea", targets=[gone.id]))
    p.formations.append(Formation(side=red.id, lead=gone.id))
    Exporter(p).write(tmp_path)
    assert all("not built" in e for e in dry_run_build(p, lua_dll).errors)     # warnings only, no failure


def test_damaged_units_start_damaged(lua_dll):
    p, blue, red = _scenario()
    p.units[0].status, p.units[0].damage, p.units[0].count = "damaged", 50, 2
    p.units[1].status, p.units[1].damage, p.units[1].reserve = "damaged", 25, True
    p.events.append(Event(name="E",
                          actions=[Action("SpawnUnit", {"Unit": p.units[1].id})]))
    check = ("StudioSpawn('%s') for _, u in pairs(MOCK.units) do assert(u.damage.dp == (u.side == 'Blue' and 100 "
             "or 150), u.name .. ' ' .. u.damage.dp) end" % p.units[1].id)
    errors = dry_run_build(p, lua_dll, after=check).errors
    assert all("no trigger" in e for e in errors), errors


def test_balance_and_history():
    p, blue, red = _scenario()
    analyst = compare.Analyst()
    a, unknown, _ = analyst.tally(compare.actual(p, blue.id))
    b, _, _ = analyst.tally(compare.actual(p, red.id))
    assert compare.balance(a, b) == [("Surface ships", 1, 7, "1 : 7.0")] and unknown == 1
    assert compare.believed(p, blue.id, red.id) == []
    p.events.append(Event(name="Arrive", triggers=[Trigger("StudioAtTime", {"Time": p.clock.start})],
                          actions=[Action("SpawnUnit", {"Unit": p.units[1].id})]))
    p.deployments.append(Deployment(unit=p.units[0].id, minutes=30, place="Gotland"))
    assert [(e.minutes, e.what, e.unit) for e in compare.history(p)] == [(0, "Arrives", "Red Secret"),
                                                                         (30, "Arrives", "Blue One")]
    p.remove_unit(p.units[0].id)
    assert p.deployments == []


def test_edited_report_never_uses_the_real_class(database):
    p, blue, red = _scenario()
    real = database.search("Ship", "Arleigh Burke", limit=1)[0]
    p.units[1].dbid, p.units[1].db_name = real.id, real.name
    report = orbat.report_from_unit(p, blue.id, p.units[1])
    report.dbid, report.db_name = 0, "Fishing boat"
    p.intel.append(report)
    analyst = compare.Analyst(database)
    seen, unknown, _ = analyst.tally(compare.believed(p, blue.id, red.id))
    assert seen == {"Surface ships": 7} and unknown == 7
    truth, _, _ = analyst.tally(compare.actual(p, red.id))
    assert truth["Radars"] > 0 and truth["Surface combatants"] == 7
    assert any(k.startswith("Anti-air expected hits") for k in truth) and truth["Anti-ship: longest weapon range, nm"] > 0
    assert truth["Radars: longest range, nm"] > 0
    decoy = database.search("Submarine", "False Contact", limit=1)[0]
    assert analyst.capability(compare.Item("Submarine", decoy.id, decoy.name, 1)) == ""


def test_saved_briefing_leak_is_found_even_with_a_false_report():
    p, blue, red = _scenario()
    p.units[1].db_name = "Kirov & Co [Pr.1144]"
    blue.briefing_html = oob_html(p, red.id)                  # the Briefings page's own insert
    report = orbat.report_from_unit(p, blue.id, p.units[1])
    report.db_name = "Fishing boat"
    p.intel.append(report)
    blue.use_intel = True
    assert any("saved briefing names" in i.message for i in validate(p))
    report.db_name = p.units[1].db_name                       # truthfully reported: nothing is given away
    assert not any("saved briefing names" in i.message for i in validate(p))


def test_damaged_base_still_takes_its_aircraft(lua_dll):
    p, blue, red = _scenario()
    p.units[0].status, p.units[0].damage = "damaged", 50
    p.units.append(Unit(side=blue.id, type="Aircraft", dbid=3, name="Jets", host=p.units[0].id, loadout=1, count=2))
    p.events.append(Event(name="Hurt", triggers=[Trigger("UnitDamaged", {"SpecificUnit": p.units[0].id,
                                                                         "DamagePercent": "40"})]))
    assert any("already has that much damage" in i.message for i in validate(p))
    p.events.clear()
    check = ("local n = 0 for _, u in pairs(MOCK.units) do if u.base then n = n + 1 end "
             "if u.name == 'Blue One' then assert(u.damage.dp == 100) end end assert(n == 2, n)")
    assert dry_run_build(p, lua_dll, after=check).errors == []


def test_reported_aircraft_loadout_is_assumed_without_looking_at_the_truth(database):
    p, blue, red = _scenario()
    jet = database.search("Aircraft", "F-35A Lightning", limit=1)[0]
    options = database.loadouts(jet.id, combat_only=True)
    analyst = compare.Analyst(database)
    seen = []
    for real in (options[0].id, options[-1].id):          # whatever it really carries...
        p.units = [Unit(side=red.id, type="Aircraft", dbid=jet.id, db_name=jet.name, loadout=real, count=4)]
        report = orbat.report_from_unit(p, blue.id, p.units[0])
        assert report.loadout == real
        report.loadout = 0                                # ...an unreported loadout gives the same answer
        p.intel = [report]
        totals, unknown, assumed = analyst.tally(compare.believed(p, blue.id, red.id))
        seen.append(totals)
        assert (unknown, assumed) == (0, 4)
    assert seen[0] == seen[1] and seen[0]["Anti-air expected hits on aircraft (rated)"] > 0
    assert seen[0]["Fighter and multirole aircraft"] == 4


def test_damage_that_does_not_take_is_reported(lua_dll):
    p, blue, red = _scenario()
    p.units[0].status = "damaged"
    p.events.append(Event(name="E", actions=[Action("SpawnUnit", {"Unit": p.units[1].id})]))
    p.units[1].status, p.units[1].reserve = "damaged", True
    check = ("ScenEdit_SetUnitDamage = function() return true end local said = false local log = StudioLog "
             "StudioLog = function(m) if m:find('could not be damaged') then said = true end end "
             "StudioSpawn('%s') assert(said, 'silent')" % p.units[1].id)
    assert all("no trigger" in e for e in dry_run_build(p, lua_dll, after=check).errors)


def test_damage_check_project_builds(lua_dll):
    path = Path(__file__).resolve().parents[1] / "examples" / "Damage check.cmoproj"
    p = Project.load(path)
    assert [str(i) for i in validate(p) if i.level != "info"] == []
    assert dry_run_build(p, lua_dll).errors == []


def test_tabs(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    app = widgets.QApplication.instance() or widgets.QApplication([])
    from test_symbology_terms import _settings

    from cmo_studio.ui.main_window import MainWindow
    w = MainWindow(_settings(tmp_path))
    w._notify = lambda *a: None
    p, blue, red = _scenario()
    w.doc.project = p
    page = w.units_page
    page.intel_tab.side.set_items([(s.name, s.id) for s in p.sides])
    page.refresh()
    page.intel_tab.add_false()
    assert page.intel_tab.table.rowCount() == 1
    page.intel_tab.table.item(0, 3).setText("4")
    p.intel[0].dbid = 99
    page.intel_tab.table.item(0, 2).setText("Something else")
    assert p.intel[0].dbid == 0
    w.doc.undo()
    p = w.doc.project
    assert (p.intel[0].dbid, p.intel[0].db_name) == (99, "Unidentified")      # both, in one step
    page.intel_tab.refresh()
    page.intel_tab.table.item(0, 5).setText("95")              # not a latitude
    assert (p.intel[0].count, p.intel[0].lat) == (4, None)
    page.tabs.setCurrentWidget(page.compare_tab)
    page.refresh()
    assert page.compare_tab.table.rowCount() == 1
    p.deployments.append(Deployment(unit=p.units[0].id))
    page.history_tab.refresh()
    page.history_tab.table.item(0, 0).setText("45")
    assert p.deployments[0].minutes == 45
    page.tree_tab.build()
    page.tree_tab.refresh()
    assert page.tree_tab.tree.topLevelItemCount() == 1
    w.doc.set_dirty(False)
    w.close()
    assert app is not None
