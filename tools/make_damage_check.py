"""Write examples/Damage check.cmoproj: a small scenario for checking pre-damage and decoys in the game.

Run from the repository root:  python tools/make_damage_check.py
Open the project, export it, run its Build_Scenario.lua in CMO, then run CheckDamage.lua from the Lua console.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cmo_studio.model.project import Action, Event, Project, Script, Trigger, Unit  # noqa: E402

CHECK = """-- Run after Build_Scenario.lua. Prints each unit's damage points and what Blue has detected.
for _, side in ipairs({ 'Blue', 'Red' }) do
  for _, ref in ipairs(VP_GetSide({ name = side }).units) do
    local u = ScenEdit_GetUnit({ guid = ref.guid })
    local ok, line = pcall(function()
      local d = u.damage
      return string.format('dp %s of %s', tostring(d.dp or d.DP), tostring(d.startdp or d.STARTDP))
    end)
    print(string.format('CHECK %s | %s | %s', side, u.name, ok and line or 'damage not readable'))
  end
end
for _, c in ipairs(ScenEdit_GetContacts('Blue') or {}) do
  print('CONTACT Blue sees: ' .. tostring(c.name) .. ' (' .. tostring(c.type_description or c.type) .. ')')
end
"""


def main() -> None:
    base = Project.load(ROOT / "examples" / "Baltic Sentinel.cmoproj")
    real = {u.name: u for u in base.units}
    p = Project()
    p.meta.title = p.meta.folder_name = "Damage check"
    p.meta.file_prefix = "DamageCheck"
    p.meta.db_file = base.meta.db_file
    p.clock = base.clock
    blue = p.add_side("Blue", "BLUE", "#3d8bfd")
    red = p.add_side("Red", "RED", "#e5484d")
    blue.postures[red.id] = red.postures[blue.id] = "H"

    def add(source, side, name, lat, lon, **changes):
        u = real[source]
        new = Unit(side=side.id, type=u.type, dbid=u.dbid, db_name=u.db_name, name=name, lat=lat, lon=lon,
                   loadout=u.loadout, radar_active=True)
        for key, value in changes.items():
            setattr(new, key, value)
        p.units.append(new)
        return new

    hurt = {"status": "damaged", "damage": 50}
    add("Soobrazitelny", blue, "Ship 50pct", 59.80, 24.00, **hurt)
    add("B-271 Kolpino", blue, "Submarine 50pct", 59.70, 23.00, **hurt)
    add("S-400 Bn Kingisepp", blue, "SAM 50pct", 59.40, 24.80, **hurt)
    add("NAEW E-3A", blue, "Airborne aircraft 50pct", 59.50, 24.50, **hurt)
    add("Soobrazitelny", blue, "Ship intact", 59.85, 24.10)
    field = add("Amari AB", blue, "Base 50pct", 59.26, 24.21, **hurt)
    add("JG 71 Typhoon", blue, "Based jets", 59.26, 24.21, host=field.id, count=2)
    late = add("Soobrazitelny", blue, "Reinforcement 25pct", 59.90, 24.20, status="damaged", damage=25, reserve=True)
    at = datetime.fromisoformat(p.clock.start.replace("Z", "")) + timedelta(minutes=2)
    p.events.append(Event(name="Spawn reinforcement", triggers=[Trigger("StudioAtTime", {"Time": at.isoformat()})],
                          actions=[Action("SpawnUnit", {"Unit": late.id})]))
    for i, dbid in enumerate((93, 94, 95, 653, 654, 663)):
        p.units.append(Unit(side=red.id, type="Submarine", dbid=dbid, name=f"False contact {dbid}",
                            lat=59.66 - 0.02 * i, lon=23.20))
    p.units.append(Unit(side=red.id, type="Facility", dbid=3803, name="Threat emitter", lat=59.42, lon=24.90))
    p.scripts.append(Script(name="CheckDamage", content=CHECK))
    p.save(ROOT / "examples" / "Damage check.cmoproj")
    print("examples/Damage check.cmoproj written")


if __name__ == "__main__":
    main()
