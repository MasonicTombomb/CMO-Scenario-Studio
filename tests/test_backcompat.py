"""Back-compat: projects saved by released versions must keep loading, validating, round-tripping and exporting.

The files in tests/fixtures/ are FROZEN and committed as-is. NEVER regenerate or re-save them from a test or
from newer code: the whole point is that they are what an older release put on disk. If a fixture stops loading,
fix the loader (or add a migration), not the fixture. The version in each file name is the release that wrote it:
  * baltic_sentinel_1.0.0 / 1.5.0 / 1.8.0 / 1.9.0 are the shipped example project taken verbatim from those git
    tags (git show v1.0.0:"examples/Baltic Sentinel.cmoproj"), so they are genuine files from older releases;
  * the *_1.11.1 files were generated with the 1.11.1 code (the base of release 1.11.2) and cover newer
    features (courses, forecast, formations, scripts).
Note the on-disk "version" field is the FORMAT version, which is still 1 for all of them.

To protect a new release, add a new frozen fixture once, per release:
  1. On the release branch, build a project with the real model API that exercises the features that
     release added (see tests/sample.py for helpers) and save it with Project.save().
  2. Commit it as tests/fixtures/<topic>_<version>.cmoproj and never touch it again.
  3. Add an entry to FIXTURES below with a few key counts and specific values.
"""
import json
from pathlib import Path

import pytest

from cmo_studio.export import Exporter
from cmo_studio.model import Project
from cmo_studio.model.validation import validate

FIX = Path(__file__).parent / "fixtures"

# name -> expected counts
FIXTURES = {
    "baltic_sentinel_1.0.0.cmoproj": dict(sides=3, units=19, zones=6, events=8, missions=6, formations=0,
                                          scripts=2, forecast=0),
    "baltic_sentinel_1.5.0.cmoproj": dict(sides=3, units=19, zones=6, events=8, missions=6, formations=1,
                                          scripts=2, forecast=0),
    "baltic_sentinel_1.8.0.cmoproj": dict(sides=3, units=19, zones=6, events=8, missions=6, formations=1,
                                          scripts=2, forecast=0),
    "baltic_sentinel_1.9.0.cmoproj": dict(sides=3, units=19, zones=6, events=8, missions=6, formations=1,
                                          scripts=2, forecast=0),
    "minimal_1.11.1.cmoproj": dict(sides=2, units=0, zones=0, events=0, missions=0, formations=0, scripts=0,
                                  forecast=0),
    "sample_full_1.11.1.cmoproj": dict(sides=3, units=7, zones=2, events=4, missions=3, formations=0, scripts=1,
                                      forecast=0),
    "formation_1.11.1.cmoproj": dict(sides=3, units=11, zones=2, events=4, missions=3, formations=1, scripts=1,
                                    forecast=0),
    "courses_forecast_1.11.1.cmoproj": dict(sides=2, units=86, zones=1, events=1, missions=0, formations=2,
                                           scripts=1, forecast=2),
}


@pytest.fixture(params=sorted(FIXTURES))
def fixture_name(request):
    return request.param


def test_every_fixture_is_listed():
    assert {p.name for p in FIX.glob("*.cmoproj")} == set(FIXTURES)


def test_loads_with_expected_counts(fixture_name):
    p = Project.load(FIX / fixture_name)
    want = FIXTURES[fixture_name]
    got = dict(sides=len(p.sides), units=len(p.units), zones=len(p.zones), events=len(p.events),
               missions=len(p.missions), formations=len(p.formations), scripts=len(p.scripts),
               forecast=len(p.forecast))
    assert got == want


def test_validation_does_not_crash(fixture_name):
    issues = validate(Project.load(FIX / fixture_name))
    assert isinstance(issues, list)


def test_save_load_round_trip(fixture_name, tmp_path):
    p = Project.load(FIX / fixture_name)
    out = tmp_path / "again.cmoproj"
    p.save(out)
    assert Project.load(out).to_dict() == p.to_dict()


def test_export_succeeds(fixture_name, tmp_path):
    p = Project.load(FIX / fixture_name)
    res = Exporter(p).write(tmp_path, backup_dir=tmp_path / "bak")
    assert res.written
    assert any(f.name == "Build_Scenario.lua" for f in res.written)


# ------------------------------------------------------------------ specific values
def test_minimal_values():
    p = Project.load(FIX / "minimal_1.11.1.cmoproj")
    assert p.meta.title == "Frozen Minimal"
    assert len(p.sides) == 2


def test_sample_values():
    p = Project.load(FIX / "sample_full_1.11.1.cmoproj")
    assert p.meta.title == "Test Scenario"
    assert p.meta.setting == "Baltic Sea"
    assert p.key_values["MY_KEY"] == "42"
    assert {z.name for z in p.zones} == {"CAP_WEST", "NARVA"}
    assert any(u.name == "Amari AB" and u.dbid == 1592 for u in p.units)
    assert any(e.name == "Welcome" for e in p.events)
    assert p.variants[0].key == "PLAY_BLUE"
    assert p.special_actions[0].name == "SITREP"


def test_formation_values():
    p = Project.load(FIX / "formation_1.11.1.cmoproj")
    f = p.formations[0]
    assert f.name == "Red SAG" and f.preset == "circular_screen" and len(f.members) == 4
    assert p.unit(f.lead) is not None


def test_course_and_forecast_values():
    p = Project.load(FIX / "courses_forecast_1.11.1.cmoproj")
    viper = next(u for u in p.units if u.name == "VIPER 1")
    assert viper.course.finish == "rtb" and len(viper.course.waypoints) == 3
    assert viper.course.waypoints[0].altitude == 9000
    assert viper.course.waypoints[1].wait_minutes == 5 and viper.course.waypoints[1].signal == "ARRIVED"
    tartan = next(u for u in p.units if u.name == "TARTAN")
    assert tartan.course.depart_minutes == 30 and tartan.course.finish == "land"
    assert p.unit(tartan.course.land_at) is not None
    assert [e.offset_minutes for e in p.forecast] == [180, 60]
    assert any(s.name == "Util" for s in p.scripts)


def test_baltic_sentinel_values():
    p = Project.load(FIX / "baltic_sentinel_1.9.0.cmoproj")
    assert p.meta.title
    assert len(p.units) == 19 and len(p.zones) == 6
    assert all(p.side(u.side) is not None for u in p.units)


# ------------------------------------------------------------------ tolerant loader
def test_unknown_keys_still_load(tmp_path):
    """A file with keys this version has never heard of (e.g. written by a newer release) must still open.
    Whether the unknown keys survive a save is deliberately not asserted here."""
    data = json.loads((FIX / "sample_full_1.11.1.cmoproj").read_text(encoding="utf-8"))
    data["some_future_top_level_key"] = {"a": 1}
    data["meta"]["some_future_meta_key"] = "x"
    data["units"][0]["some_future_unit_key"] = [1, 2, 3]
    data["events"][0]["some_future_event_key"] = True
    path = tmp_path / "future.cmoproj"
    path.write_text(json.dumps(data), encoding="utf-8")
    p = Project.load(path)
    assert len(p.units) == 7 and len(p.events) == 4
    assert p.meta.title == "Test Scenario"
