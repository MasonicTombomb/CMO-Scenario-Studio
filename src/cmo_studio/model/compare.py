"""Force comparison: what each side has (or is believed to have) in platforms, weapons and sensors, and the deployment
history. Read-only; the database is optional (without it only platforms are counted)."""

from __future__ import annotations

from datetime import datetime
from typing import NamedTuple

from .callsigns import TYPE_ROLES, detect_role
from .enums import UNIT_TABLES
from .orbat import buildable, reports
from .project import Project
from .symbology import resolve


class Item(NamedTuple):
    """One entry of a force: a unit that exists, or one that is believed to."""
    type: str
    dbid: int
    name: str
    count: int
    loadout: int = 0


ROLE_CAPABILITY = {
    "FIGHTER": "Fighter and multirole aircraft", "ATTACK": "Strike aircraft", "STRIKE": "Strike aircraft",
    "SEAD": "Strike aircraft", "BOMBER": "Strike aircraft", "ASUW": "Strike aircraft",
    "ATTACK_HELO": "Attack helicopters", "MPA": "Maritime patrol and ASW aircraft",
    "ASW_HELO": "Maritime patrol and ASW aircraft", "AEW": "AEW, ISR and EW aircraft",
    "ISR": "AEW, ISR and EW aircraft", "EW": "AEW, ISR and EW aircraft", "TANKER": "Tankers",
}
GUIDED = {2001, 2012, 8001, 8002, 8003}
# guided weapons get a row for each kind of target they can reach (DataWeapon range columns, in this order)
TARGETS = ("Anti-air", "Anti-ship", "Land attack", "Anti-submarine")
# other EnumWeaponType -> row; anything else (decoys, tanks, cargo) is not combat power
WEAPON_KINDS = {2002: "Rockets", 2003: "Bombs", 2004: "Gun bursts", 2013: "Gun bursts",
                4001: "Torpedoes", 4002: "Depth charges", 4012: "Depth charges", 4003: "Sonobuoys",
                **{n: "Mines" for n in range(4004, 4011)}}
SENSOR_KINDS = {2001: "Radars", 2003: "Optical and infrared", 2004: "Optical and infrared", 3001: "ESM", 3002: "ECM"}
SHIP_CAPABILITY = {
    "Carrier (Aviation Ship)": "Carriers and aviation ships", "Surface Combatant": "Surface combatants",
    "Surface Combatant (Aviation Capable)": "Surface combatants", "Amphibious": "Amphibious ships",
}
PLATFORMS = ["Fighter and multirole aircraft", "Strike aircraft", "Attack helicopters",
             "Maritime patrol and ASW aircraft", "AEW, ISR and EW aircraft", "Tankers", "Other aircraft", "Carriers and aviation ships",
             "Surface combatants", "Amphibious ships", "Auxiliary and civilian ships", "Surface ships",
                         "Submarines", "Air defence units", "Ground units", "Radar sites", "Airfields"]


def actual(p: Project, side: str, reserves: bool = False) -> list[Item]:
    return [Item(u.type, u.dbid, u.db_name or u.name, max(1, u.count), u.loadout or 0)
            for u in buildable(p).units if u.side == side and u.reserve == reserves]


def believed(p: Project, observer: str, side: str) -> list[Item]:
    """From the reports only: never anything looked up from the real units."""
    return [Item(r.type, r.dbid, r.db_name, max(1, r.count)) for r in reports(p, observer, side)]


class Analyst:
    """Counts capabilities, remembering each database lookup."""

    def __init__(self, db=None):
        self.db = db
        self._cache: dict[tuple, dict] = {}

    def capability(self, item: Item) -> str:
        """The platform row of one item, or "" if it is not a fighting platform."""
        entry = self.db.get(item.type, item.dbid) if self.db and item.dbid else None
        category, subtype = (entry.category, entry.subtype) if entry else ("", "")
        if item.type == "Aircraft":
            if entry is None or subtype not in TYPE_ROLES:     # detect_role would call these fighters
                return "Other aircraft"
            rid = 0
            if item.loadout:
                r = self.db.conn.execute("select LoadoutRole from DataLoadout where ID=?", (item.loadout,)).fetchone()
                rid = (r[0] or 0) if r else 0
            return ROLE_CAPABILITY.get(detect_role(category, subtype, rid), "Other aircraft")
        if item.type == "Ship":
            return SHIP_CAPABILITY.get(category, "Auxiliary and civilian ships") if entry else "Surface ships"
        if item.type == "Submarine":
            return "" if category in ("False Target", "Biologics") else "Submarines"     # contacts, not boats
        mark = resolve(item.type, category, subtype, item.name)
        if "airdefence" in mark.icons:
            return "Air defence units"
        if mark.installation or (item.type == "Facility" and not mark.icons):
            return "Radar sites" if "radar" in mark.icons else "Airfields" if mark.text == "AB" else ""
        return "Ground units"

    def _rows(self, sql: str, dbid: int) -> list:
        import sqlite3
        try:
            return self.db.conn.execute(sql, (dbid,)).fetchall()
        except sqlite3.Error:           # a table this database does not have
            return []

    def fit(self, item: Item) -> dict[str, int]:
        """Weapons and sensors of one platform: {row: number}."""
        key = (item.type, item.dbid, item.loadout)
        if key not in self._cache:
            out: dict[str, int] = {}
            table = UNIT_TABLES.get(item.type)
            if self.db and table and item.dbid:
                sources = [("on mounts", f"{table}Mounts l join DataMountWeapons c on c.ID = l.ComponentID", item.dbid),
                           ("in magazines", f"{table}Magazines l join DataMagazineWeapons c on c.ID = l.ComponentID",
                            item.dbid)]
                if item.loadout:
                    sources.append(("on aircraft", "DataLoadoutWeapons c", item.loadout))
                for where, joins, ident in sources:
                    first = "c" if joins.startswith("DataLoadout") else "l"
                    reach = ", ".join(f"coalesce(w.{c}RangeMax, 0) > 0" for c in ("Air", "Surface", "Land", "Subsurface"))
                    for kind, *hits, n in self._rows(
                            f"select w.Type, {reach}, sum(r.DefaultLoad) from {joins} "
                            "join DataWeaponRecord r on r.ID = c.ComponentID join DataWeapon w on w.ID = r.ComponentID "
                            f"where {first}.ID = ? group by w.Type, {reach}", ident):
                        if kind in GUIDED:
                            names = [f"{t} missiles and guided weapons" for t, hit in zip(TARGETS, hits) if hit] or \
                                ["Other guided weapons"]
                        else:
                            names = [WEAPON_KINDS[kind]] if kind in WEAPON_KINDS else []
                        for name in names if n else []:
                            row = f"{name} {where}"
                            out[row] = out.get(row, 0) + n
                for kind, n in self._rows(f"select s.Type, count(*) from {table}Sensors l join DataSensor s "
                                          "on s.ID = l.ComponentID where l.ID = ? group by s.Type", item.dbid):
                    row = "Sonars" if 5000 <= (kind or 0) < 5900 else SENSOR_KINDS.get(kind)
                    if row:
                        out[row] = out.get(row, 0) + n
            self._cache[key] = out
        return self._cache[key]

    def tally(self, items: list[Item]) -> tuple[dict[str, int], int]:
        """({row: total}, platforms whose weapons and sensors are unknown)."""
        out: dict[str, int] = {}
        unknown = 0
        for item in items:
            row = self.capability(item)
            if row:
                out[row] = out.get(row, 0) + item.count
            if not (self.db and item.dbid):
                unknown += item.count
            for name, n in self.fit(item).items():
                out[name] = out.get(name, 0) + n * item.count
        return out, unknown


def ratio(a: int, b: int) -> str:
    if not a or not b:
        return "only A" if a else "only B" if b else ""
    return f"{a / b:.1f} : 1" if a >= b else f"1 : {b / a:.1f}"


def balance(a: dict[str, int], b: dict[str, int]) -> list[tuple[str, int, int, str]]:
    order = {name: i for i, name in enumerate(PLATFORMS)}
    return [(k, a.get(k, 0), b.get(k, 0), ratio(a.get(k, 0), b.get(k, 0)))
            for k in sorted(set(a) | set(b), key=lambda k: (order.get(k, len(order)), k))]


# ------------------------------------------------------------------ deployment history
KINDS = ("Arrives", "Departs", "Relocates", "Becomes operational")


class Entry(NamedTuple):
    minutes: int | None             # after the scenario start; None: no fixed time
    side: str                       # side id
    unit: str                       # unit name
    what: str                       # one of KINDS
    detail: str
    manual: str = ""                # id of the stored entry; "" when derived from the scenario


def _event_minutes(p: Project, event) -> int | None:
    for t in event.triggers:
        if t.type == "StudioAtTime" and t.params.get("Time"):
            try:
                at = datetime.fromisoformat(str(t.params["Time"]).replace("Z", ""))
                start = datetime.fromisoformat(p.clock.start.replace("Z", ""))
                return int((at - start).total_seconds() // 60)
            except ValueError:
                return None
    return None


def history(p: Project, side: str = "") -> list[Entry]:
    """Arrivals from spawn events, departures from courses, then what the designer added. Timed entries first."""
    out: list[Entry] = []
    for e in p.events:
        for a in e.actions:
            u = p.unit(a.params.get("Unit", "")) if a.type == "SpawnUnit" else None
            if u:
                m = _event_minutes(p, e)
                out.append(Entry(m, u.side, u.name, "Arrives", f"when event '{e.name}' fires"))
    for u in p.units:
        if u.course and u.course.waypoints:
            last = u.course.waypoints[-1]
            where = last.name or f"{last.lat:.2f}, {last.lon:.2f}"
            out.append(Entry(u.course.depart_minutes, u.side, u.name, "Departs", f"route to {where}"))
    for d in p.deployments:
        u = p.unit(d.unit)
        if u:
            detail = " - ".join(x for x in (d.place, d.notes) if x)
            out.append(Entry(d.minutes, u.side, u.name, d.what, detail, d.id))
    return sorted((x for x in out if not side or x.side == side),
                  key=lambda x: (x.minutes is None, x.minutes or 0, x.unit))
