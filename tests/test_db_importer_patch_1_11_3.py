"""1.11.3: unreadable .db3 gives a ValueError; one bad legacy-Lua row no longer aborts the import."""
import sqlite3
from dataclasses import asdict

import pytest

from cmo_studio.db.database import Database
from cmo_studio.importers.legacy_lua import import_legacy_build


# ------------------------------------------------------------------ DB-2
def test_not_sqlite_is_valueerror(tmp_path):
    f = tmp_path / "junk.db3"
    f.write_bytes(b"this is not a database" * 50)
    with pytest.raises(ValueError, match=r"junk\.db3 is not a readable CMO database"):
        Database(f)


def test_missing_file_still_filenotfound(tmp_path):
    with pytest.raises(FileNotFoundError):
        Database(tmp_path / "nope.db3")


def test_sqlite_without_aircraft_table_still_valueerror(tmp_path):
    f = tmp_path / "x.db3"
    c = sqlite3.connect(f)
    c.execute("create table t (a)")
    c.commit()
    c.close()
    with pytest.raises(ValueError, match="is not a CMO database"):
        Database(f)


def test_valid_db_opens(tmp_path):
    f = tmp_path / "ok.db3"
    c = sqlite3.connect(f)
    c.execute("create table DataAircraft (ID integer)")
    c.commit()
    c.close()
    db = Database(f)
    assert "DataAircraft" in db.tables
    db.close()


# ------------------------------------------------------------------ DB-3
GOOD = """
RW = {}
RW.CFG = { SIDE_RU = 'Russia', SIDE_NATO = 'NATO', DURATION_DAYS = 2,
  START = { year = 2025, month = 3, day = 4, hour = 5 },
  WEATHER = { temp = 12, rain = 3, cloud = 0.5, sea = 2 } }
RW.DB = { A = { t='Aircraft', id=10, n={'Fighter'} }, S = { t='Ship', id=20, n={'Frigate'} } }
RW.BASES = {
  { s='RU', k='S', n='Port', lat=1.0, lon=2.0, ac={ {'A', 2, 'Sqn1'} } },
}
RW.UNITS = {
  { 'NATO', 'S', 'Ship one', 10.0, 11.0, 'A', 'G1' },
}
RW.US_REINFORCE = { { k='A', n=2, p='Reserve', lat=3.0, lon=4.0 } }
RW.ZONES = { RU = { Z1 = { {1,1}, {2,2}, {3,1} } } }
RW.MISSIONS = { { 'RU', 'Patrol', 'patrol', 'naval', 'Z1', 'G1' } }
"""

BAD = GOOD.replace("lat=1.0, lon=2.0, ac={ {'A', 2, 'Sqn1'} } }",
                   "lat=1.0, lon=2.0, ac={ {'A', 2, 'Sqn1'}, {'A', 'many', 'Sqn2'} } },\n"
                   "  { s='RU', k='S', n='Bad base', lat='north', lon=2.0 }")
BAD = BAD.replace("{ 'NATO', 'S', 'Ship one', 10.0, 11.0, 'A', 'G1' },",
                  "{ 'NATO', 'S', 'Ship one', 10.0, 11.0, 'A', 'G1' },\n  { 'NATO', 'S', 'Bad unit', 'x', 11.0 },")
BAD = BAD.replace("{ k='A', n=2, p='Reserve', lat=3.0, lon=4.0 }",
                  "{ k='A', n=2, p='Reserve', lat=3.0, lon=4.0 }, { k='A', n='lots', p='Bad res', lat=3.0, lon=4.0 }")
BAD = BAD.replace("{1,1}, {2,2}, {3,1} } }", "{1,1}, {2,2}, {3,1} }, Z2 = { {1,1}, {'a',2} } }")


def _run(tmp_path, text):
    f = tmp_path / "Build_Scenario.lua"
    f.write_text(text, encoding="utf-8")
    return import_legacy_build(f)


def test_well_formed_has_no_skip_line(tmp_path):
    p, report = _run(tmp_path, GOOD)
    assert not any("malformed" in line for line in report)
    assert len(p.units) == 4   # base, aircraft, ship, reserve
    assert len(p.zones) == 1 and len(p.missions) == 1


def test_bad_rows_skipped_rest_imported(tmp_path):
    good, _ = _run(tmp_path, GOOD)
    p, report = _run(tmp_path, BAD)
    # every good unit/zone/mission survives
    assert [u.name for u in p.units if u.name in ("Port", "Sqn1", "Ship one", "Reserve")] == \
        [u.name for u in good.units if u.name in ("Port", "Sqn1", "Ship one", "Reserve")]
    assert "Bad base" not in [u.name for u in p.units]
    assert "Bad res" not in [u.name for u in p.units]
    assert [z.name for z in p.zones] == ["Z1"]
    assert len(p.missions) == 1
    last = [line for line in report if line.startswith("Skipped") and "malformed" in line]
    assert len(last) == 1 and "Skipped 4 malformed row(s)" in last[0]
    assert report[-1] == last[0]


def test_bad_weather_and_clock_do_not_abort(tmp_path):
    t = GOOD.replace("temp = 12", "temp = 'warm'").replace("year = 2025", "year = 'x'")
    p, report = _run(tmp_path, t)
    assert p.units
    assert any("malformed" in line for line in report)


def test_well_formed_identical_to_previous_importer(tmp_path):
    """The 1.11.2 importer (from git) must give the same project for well-formed input."""
    import importlib.util
    import subprocess
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run(["git", "show", "release/1.11.2:src/cmo_studio/importers/legacy_lua.py"], cwd=root,
                       capture_output=True, text=True)
    if r.returncode:
        pytest.skip("release/1.11.2 not available")
    old = tmp_path / "cmo_studio_old_legacy.py"
    old.write_text(r.stdout.replace("from ..", "from cmo_studio.").replace("from .lua_table", "from cmo_studio.importers.lua_table"),
                   encoding="utf-8")
    spec = importlib.util.spec_from_file_location("old_legacy", old)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["old_legacy"] = mod
    spec.loader.exec_module(mod)
    f = tmp_path / "Build_Scenario.lua"
    f.write_text(GOOD, encoding="utf-8")
    p_old, rep_old = mod.import_legacy_build(f)
    p_new, rep_new = import_legacy_build(f)

    def norm(p):
        import json
        import re
        text = json.dumps(p.to_dict() if hasattr(p, "to_dict") else asdict(p), sort_keys=True, default=str)
        seen: dict[str, str] = {}   # random ids -> ordinal by first appearance
        return re.sub(r"\b[a-z]{1,3}_[0-9a-f]{6,12}\b", lambda m: seen.setdefault(m.group(0), f"#{len(seen)}"), text)

    assert norm(p_old) == norm(p_new)
    assert rep_old == rep_new
