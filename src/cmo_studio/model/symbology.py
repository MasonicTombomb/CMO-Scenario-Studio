"""Which NATO / APP-6 style mark a unit gets, from its database category and type (and its class name).

``resolve`` is pure: the drawing is in ``ui.map.symbols``. The strings are the ones in DB3000; a string that is not
known here gets a generic mark. Ground units have only a category, and many facilities have no type, so the class
name decides for those (riflemen, combat swimmers, airfields, bridges and the like).
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import NamedTuple


class Mark(NamedTuple):
    dim: str                        # air, ground, surface, subsurface
    icons: tuple[str, ...] = ()     # drawn icon parts, see ui.map.symbols
    text: str = ""                  # letters: the whole mark, or a modifier under the icons
    echelon: str = ""               # "..", "...", "|", "||", "|||", "X", "XX" above the frame
    installation: bool = False      # fixed site: black bar on top of the frame


AIRCRAFT_MARKS = {
    "Fighter": "F", "Multirole (Fighter/Attack)": "F/A", "Attack": "A",
    "Battlefield Air Interdiction (BAI/CAS)": "CAS", "Wild Weasel": "WW", "Bomber": "B",
    "Electronic Warfare": "J", "Airborne Early Warning (AEW)": "AEW", "Airborne Command Post (ACP)": "CP",
    "Search And Rescue (SAR)": "SAR", "Mine Sweeper (MCM)": "MCM", "Anti-Submarine Warfare (ASW)": "S",
    "Maritime Patrol Aircraft (MPA)": "P", "Forward Observer": "FO", "Area Surveillance": "AS", "Recon": "R",
    "Electronic Intelligence (ELINT)": "EL", "Signals Intelligence (SIGINT)": "SI", "Transport": "C", "Cargo": "C",
    "Commercial": "CIV", "Civilian": "CIV", "Utility": "U", "Naval Utility": "NU", "Tanker (Air Refueling)": "K",
    "Trainer": "T", "Target Towing": "TT", "Target Drone": "TD", "Unmanned Aerial Vehicle (UAV)": "UAV",
    "Unmanned Combat Aerial Vehicle (UCAV)": "UCAV", "Aerostat": "AER", "Blimp": "BLP",
    "Airborne Laser Platform": "ABL",
}

SATELLITE_MARKS = {
    "Communications": "COM", "ELINT": "EL", "IMGSAT": "IMG", "MASINT": "MAS", "EORSAT": "EOR", "NOSS": "NOSS",
    "RORSAT": "ROR", "SIGINT": "SI", "Reusable Test Vehicle": "RTV",
}

# ship and submarine types that do not start with a hull code
NAVAL_MARKS = {
    "Civilian": "CIV", "Merchant": "MV", "Platform": "PLT", "Small Watercraft": "SC", "NGS Buoy": "BUOY",
    "Mobile Offshore Base (MOB)": "MOB", "Special (Land Unit/Satellite)": "SPL", "Biologics": "BIO",
    "False Target": "DEC", "Unmanned Underwater Glider": "UUV",
}

# GroundUnit category (and, in the same words, the facility types of mobile units) -> icons, letters
LAND = {
    "Infantry": ("infantry", ""), "Armor": ("armour", ""), "Armored": ("armour", ""),
    "Mech Infantry": ("infantry armour", ""), "Mechanized": ("infantry armour", ""),
    "Mech Wheeled": ("infantry armour wheels", ""), "Mechanized Wheeled": ("infantry armour wheels", ""),
    "Mech Airborne": ("infantry armour parachute", ""), "Motorized": ("infantry motor", ""),
    "Motorized Infantry": ("infantry motor", ""), "Airborne": ("infantry parachute", ""),
    "Marines": ("infantry anchor", ""), "Special Forces": ("", "SOF"), "Recon": ("recon", ""),
    "Armor Recon": ("recon armour", ""), "Amphibious Recon": ("recon anchor", ""), "AAA": ("airdefence gun", ""),
    "SAM": ("airdefence missile", ""), "SSM": ("missile", ""), "Anti Tank": ("antitank", ""),
    "Artillery": ("artillery", ""), "Self-Propelled Artillery": ("artillery armour", ""),
    "Self Propelled Artillery": ("artillery armour", ""), "Towed Artillery": ("artillery towed", ""),
    "Tracked Rocket Artillery": ("rocket tracks", ""), "Wheeled Rocket Artillery": ("rocket wheels", ""),
    "Mortar": ("mortar", ""), "Engineer": ("engineer", ""), "Headquarters": ("", "HQ"), "Radar": ("radar", ""),
    "Supply": ("supply", ""), "Surveillance": ("", "ISR"), "Electronic Warfare": ("", "EW"),
}

# class-name rules, first match wins: (pattern, icons, letters)
PERSON_NAMES = [
    (r"Combat Swimmer", "swimmer", ""), (r"SEAL|SBS|Naval Spetsnaz", "swimmer", "SOF"),
    (r"Sniper", "rifle", "SN"), (r"Automatic Rifleman", "lmg", ""), (r"Rifleman", "rifle", ""),
    (r"MG Team", "hmg", ""), (r"AT Team|ATGM|TOW|Anti-Tank", "antitank", ""),
    (r"MANPADS", "airdefence missile", "MP"), (r"SOF Trooper", "", "SOF"), (r"Civilians?", "", "CIV"),
    (r"UAV Operator", "infantry", "UAV"), (r"Fireteam Leader", "infantry", "FTL"),
    (r"Forward Air Controller", "recon", "FAC"), (r"Observation Post", "recon", "OP"),
]
UNTYPED_MOBILE_NAMES = [
    (r"HQ", "", "HQ"), (r"EW|Jammer|ELINT", "", "EW"), (r"UAV", "", "UAV"), (r"Sensor", "", "SNS"),
    (r"Radar", "radar", ""), (r"Mech Inf", "infantry armour", ""), (r"Arty|Artillery", "artillery", ""),
    (r"AAA", "airdefence gun", ""), (r"AD (Bde|Bn)", "airdefence", ""), (r"Support|Logistics", "supply", ""),
    (r"SAM", "airdefence missile", ""), (r"SSM|TEL", "missile", ""),
    (r"Recon", "recon", ""), (r"Train", "", "TRN"), (r"Law Enforcement", "", "POL"), (r"Spy", "", "SPY"),
    (r"Stranded Personnel", "", "SVR"), (r"Officer", "", "VIP"), (r"Marker", "", "MKR"),
]
SITE_NAMES = [
    (r"Airfields?|Air Base|Airbase", "", "AB"), (r"Runway|Taxiway", "", "RWY"), (r"Helipad", "", "HP"),
    (r"A/C|Hangars?", "", "A/C"), (r"Port|Pier|Dock|Quay", "", "PORT"), (r"Bridge", "", "BRG"),
    (r"Diesel", "", "FUEL"), (r"Command Post|HQ|Headquarters", "", "HQ"), (r"Jammer", "", "EW"), (r"Radar", "radar", ""),
    (r"Antenna|HF/DF|Radio", "", "COM"), (r"Array|Sonar|Hydrophone", "", "SON"), (r"Mines?|Minefield", "", "MINE"),
    (r"Fort|Torpedo Bty", "", "FORT"), (r"Bunker", "", "BKR"), (r"Marker", "", "MKR"),
    (r"UAV", "", "UAV"), (r"Missile|LLBM", "missile", ""), (r"Vehicles?", "", "VEH"),
    (r"Buildings?", "", "BLDG"), (r"Structure", "", "STR"),
]
SITE_CATEGORIES = {
    "Air Base": "AB", "Runway": "RWY", "Runway Access Point": "RWY", "Runway-Grade Taxiway": "RWY",
    "Underwater": "UW", "Water (Surface)": "PLT", "Aerostat Mooring": "AER",
}
# first word of a facility's class name -> type, used when no database is loaded
NAME_TYPES = {
    "SAM": "SAM", "SSM": "SSM", "AAA": "AAA", "Radar": "Radar", "Arty": "Artillery", "Inf": "Infantry",
    "Armored": "Armored", "Mech": "Mechanized", "Mortar": "Mortar", "ATGM": "Anti Tank", "Anti-Tank": "Anti Tank",
    "Motor": "Motorized", "Motorized": "Motorized",
}
ECHELONS = {"Sec": "..", "Plt": "...", "Trp": "...", "Flt": "...", "Coy": "|", "Bty": "|", "Bn": "||",
            "Regt": "|||", "Bde": "X", "Div": "XX"}
DIMENSIONS = {"Aircraft": "air", "Satellite": "air", "Ship": "surface", "Submarine": "subsurface"}


def _named(rules, name: str):
    """The mark of the first rule whose pattern is a whole word (or words) of ``name``."""
    for pattern, icons, text in rules:
        if re.search(rf"(?<![\w-])(?:{pattern})(?![\w-])", name):
            return icons, text
    return None


@lru_cache(maxsize=4096)
def resolve(utype: str, category: str = "", subtype: str = "", name: str = "") -> Mark:
    """The mark for a unit. ``category`` and ``subtype`` are empty when there is no database."""
    subtype = " ".join(subtype.split())
    dim = DIMENSIONS.get(utype, "ground")
    if utype == "Aircraft":
        letters = AIRCRAFT_MARKS.get(subtype, "")
        if category in ("Helicopter", "Tiltrotor"):
            return Mark(dim, ("rotary",), letters)
        return Mark(dim, () if letters else ("plane",), letters)
    if utype == "Satellite":
        return Mark(dim, (), SATELLITE_MARKS.get(subtype, "SAT"))
    if utype in ("Ship", "Submarine"):
        text = NAVAL_MARKS.get(subtype, "")
        if not text:
            code = re.match(r"([A-Z][A-Z-]{0,5})(?:/[A-Z]+)?\s+- ", subtype)
            code = code or re.match(r"([A-Z]{2,5})(?![A-Za-z])", name)     # no database: the class name
            text = code[1] if code else ""
        return Mark(dim, (), text)
    if utype == "GroundUnit":
        found = _named(PERSON_NAMES, name) if category in ("Infantry", "") else None
        if category == "Surveillance":
            found = _named([(r"Radar", "radar", "")], name)
        icons, text = found or LAND.get(category, ("", "GND"))
        return Mark(dim, tuple(icons.split()), text)
    return _facility(category, "" if subtype == "None" else subtype, name)


def _facility(category: str, subtype: str, name: str) -> Mark:
    words = re.split(r" [(\[]", name)[0].replace("/", " ").split()
    echelon = next((ECHELONS[w] for w in words if w in ECHELONS), "")
    mobile = category.startswith("Mobile") or (not category and bool(echelon))
    if not category and words:
        subtype = NAME_TYPES.get(words[0], "")
    dim = {"Underwater": "subsurface", "Water (Surface)": "surface"}.get(category, "ground")
    found = None
    if category == "Mobile Personnel" or (mobile and subtype in ("", "Infantry", "SAM", "SSM")):
        found = _named(PERSON_NAMES, name)
    if not found and subtype in ("Mechanized", "") and mobile:
        found = _named([(r"EW", "", "EW"), (r"Armou?red", "armour", "")], " ".join(words))
    kind = " ".join(words)                  # the name without its equipment list
    if not found and mobile and re.search(r"(?<![\w-])(ATGM|Anti-Tank)(?![\w-])", kind):
        carrier = {"Mechanized": " armour", "Armored": " armour", "Motorized": " motor"}.get(subtype, "")
        found = "antitank" + carrier, ""
    if not found and mobile and subtype == "Mechanized" and re.search(r"\bMortar\b", kind):
        found = "mortar armour", ""
    if not found and subtype in LAND:
        icons, text = LAND[subtype]
        if "SPAAG" in name:
            icons += " armour"
        if "ASAT" in name:
            text = "ASAT"
        found = icons, text
    if not found and subtype in ("Ammo", "Fuel"):
        found = "", subtype.upper()
    if not found:
        found = _named(UNTYPED_MOBILE_NAMES, name) if mobile else _named(SITE_NAMES, name)
    if not found:
        found = "", "VEH" if category.startswith("Mobile Veh") else "PER" if mobile else \
            SITE_CATEGORIES.get(category, "INS")
    icons, text = found
    return Mark(dim, tuple(icons.split()), text, echelon if mobile else "", bool(category) and not mobile)
