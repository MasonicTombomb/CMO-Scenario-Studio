"""Order of battle beyond the unit list: the hierarchy tree, equipment availability and each side's intelligence
picture of the others. The data classes are in ``model.project``; this module is what reads them."""

from __future__ import annotations

from .project import IntelReport, OrbatNode, Project, Unit

#: Unit.status -> label. "Reserve" is not here: it is ``Unit.reserve`` (spawned by an event), stored once.
STATUS = {"": "Operational", "damaged": "Damaged", "repair": "Under repair", "unavailable": "Unavailable"}
#: statuses whose units are left out of the built scenario and of own-force tables
NOT_BUILT = ("repair", "unavailable")
#: confidence -> label. "Unknown" is the absence of a report.
CONFIDENCE = {"known": "Known", "suspected": "Suspected", "estimated": "Estimated"}
LEVELS = ("Force", "Fleet", "Army", "Air command", "Task force", "Task group", "Wing", "Brigade", "Squadron",
          "Battalion", "Flight", "Company", "Detachment")


def buildable(p: Project) -> Project:
    """``p`` without the units that cannot take part (and, as with deleting, what they host)."""
    out = [u.id for u in p.units if u.status in NOT_BUILT]
    if not out:
        return p
    q = p.clone()
    for uid in out:
        q.remove_unit(uid)
    return q


# ------------------------------------------------------------------ tree
def children(p: Project, side: str, parent: str) -> list[OrbatNode]:
    ids = {n.id for n in p.orbat if n.side == side}
    # a node whose parent is missing shows at the top rather than vanishing
    return [n for n in p.orbat if n.side == side and (n.parent if n.parent in ids else "") == parent]


def units_in(p: Project, side: str, node: str) -> list[Unit]:
    """Units assigned directly to ``node``; node '' is the unassigned ones."""
    ids = {n.id for n in p.orbat if n.side == side}
    return [u for u in p.units if u.side == side and (u.orbat if u.orbat in ids else "") == node]


def descendants(p: Project, node: str) -> set[str]:
    found = {node}
    while True:
        more = {n.id for n in p.orbat if n.parent in found} - found
        if not more:
            return found
        found |= more


def move_node(p: Project, node: str, parent: str) -> bool:
    """Put ``node`` under ``parent`` ('' top). False if that would make a loop or cross sides."""
    n = p.orbat_node(node)
    target = p.orbat_node(parent) if parent else None
    if n is None or (parent and (target is None or target.side != n.side or parent in descendants(p, node))):
        return False
    n.parent = parent
    return True


def remove_node(p: Project, node: str) -> None:
    """Delete a node; its sub-nodes and units move up to its parent."""
    n = p.orbat_node(node)
    if n is None:
        return
    for child in p.orbat:
        if child.parent == node:
            child.parent = n.parent
    for u in p.units:
        if u.orbat == node:
            u.orbat = n.parent
    p.orbat = [x for x in p.orbat if x.id != node]


def build_tree(p: Project, side: str) -> int:
    """Nodes for the side's unassigned units, one per group tag (else per host base). Returns units placed."""
    placed = 0
    made: dict[str, str] = {}
    for u in units_in(p, side, ""):
        host = p.unit(u.host) if u.host else None
        name = u.group or (host.group or host.name if host else u.name if p.hosted_by(u.id) else "")   # a base with its own
        if not name:
            continue
        if name not in made:
            existing = next((n for n in p.orbat if n.side == side and n.name == name), None)
            if existing is None:
                existing = OrbatNode(side=side, name=name, level="Task group")
                p.orbat.append(existing)
            made[name] = existing.id
        u.orbat = made[name]
        placed += 1
    return placed


# ------------------------------------------------------------------ intelligence
def uses_intel(p: Project, side: str) -> bool:
    s = p.side(side)
    return bool(s and s.use_intel)


def reports(p: Project, observer: str, target: str = "") -> list[IntelReport]:
    return [r for r in p.intel if r.observer == observer and (not target or r.target == target)]


def report_from_unit(p: Project, observer: str, u: Unit, confidence: str = "known") -> IntelReport:
    """A truthful report of ``u``, ready to be degraded or falsified."""
    host = p.unit(u.host) if u.host else None
    where = host or u
    return IntelReport(observer=observer, target=u.side, unit=u.id, confidence=confidence, type=u.type,
                       dbid=u.dbid, db_name=u.db_name or u.name, count=max(1, u.count),
                       lat=round(where.lat, 4), lon=round(where.lon, 4), loadout=u.loadout or 0)


def map_marks(p: Project) -> list[dict]:
    """Reports to show the observer in game, as reference points on its side only (CMO's Lua cannot add contacts)."""
    out = []
    used = {(s.name, rp.name) for s in p.sides for rp in p.reference_points if rp.all_sides or rp.side == s.id}
    for r in p.intel:
        if not r.mark or r.lat is None or r.lon is None:
            continue
        side = p.side_name(r.observer)
        base = f"{CONFIDENCE.get(r.confidence, r.confidence).upper()} {r.db_name}".strip()
        name, i = base, 2
        while (side, name) in used:
            name, i = f"{base} {i}", i + 1
        used.add((side, name))
        out.append({"side": side, "name": name, "lat": round(r.lat, 6), "lon": round(r.lon, 6), "hl": False})
    return out
