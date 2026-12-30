"""NATO / APP-6 style unit symbols for the map.

Only the *frame* is drawn: its shape says who it belongs to (affiliation) and where it operates (dimension), and its
fill colour follows the standard (friendly blue, hostile red, neutral green, unknown yellow). Aircraft also get a small
plane glyph. The full APP-6 icon set, echelon and modifier marks are not drawn.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainterPath

# affiliation: F friendly, H hostile, N neutral, U unknown (the posture letters CMO uses)
FILL = {"F": "#80e0ff", "H": "#ff8080", "N": "#aaffaa", "U": "#ffff80"}
AFFILIATION_NAME = {"F": "friendly", "H": "hostile", "N": "neutral", "U": "unknown"}

AIR, GROUND, SURFACE, SUBSURFACE = "air", "ground", "surface", "subsurface"


def dimension(unit_type: str) -> str:
    """Battle dimension of a CMO unit type."""
    return {"Aircraft": AIR, "Ship": SURFACE, "Submarine": SUBSURFACE}.get(unit_type, GROUND)


def affiliation(project, unit_side: str, viewpoint: str) -> str:
    """Affiliation of ``unit_side`` as seen from ``viewpoint`` (a side id): own side friendly, else its posture."""
    if not unit_side or unit_side == viewpoint:
        return "F"
    vp = project.side(viewpoint) if viewpoint else None
    code = (vp.postures.get(unit_side, "") if vp else "")[:1].upper()
    return code if code in FILL else "U"


def _half(poly: list[tuple[float, float]]) -> QPainterPath:
    path = QPainterPath(QPointF(*poly[0]))
    for x, y in poly[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def frame_path(aff: str, dim: str, s: float) -> QPainterPath:
    """The frame outline centred on (0, 0); ``s`` is its half-size in pixels."""
    a = s * 1.15
    path = QPainterPath()
    if aff == "F":
        if dim == AIR:           # arch
            path.moveTo(-a, 0.6 * a)
            path.lineTo(-a, 0)
            path.arcTo(QRectF(-a, -a, 2 * a, 2 * a), 180, -180)
            path.lineTo(a, 0.6 * a)
        elif dim == SUBSURFACE:  # bowl
            path.moveTo(-a, -0.6 * a)
            path.lineTo(a, -0.6 * a)
            path.lineTo(a, 0)
            path.arcTo(QRectF(-a, -a, 2 * a, 2 * a), 0, -180)
        elif dim == SURFACE:     # circle
            path.addEllipse(QPointF(0, 0), a, a)
        else:                    # ground: rectangle
            path.addRect(QRectF(-1.25 * a, -0.85 * a, 2.5 * a, 1.7 * a))
    elif aff == "H":
        d = 1.3 * a
        if dim == AIR:
            return _half([(-d, 0.6 * d), (-d, 0), (0, -d), (d, 0), (d, 0.6 * d)])
        if dim == SUBSURFACE:
            return _half([(-d, -0.6 * d), (-d, 0), (0, d), (d, 0), (d, -0.6 * d)])
        return _half([(0, -d), (d, 0), (0, d), (-d, 0)])
    elif aff == "N":
        if dim == AIR:
            return _half([(-a, 0.6 * a), (-a, -a), (a, -a), (a, 0.6 * a)])
        if dim == SUBSURFACE:
            return _half([(-a, -0.6 * a), (-a, a), (a, a), (a, -0.6 * a)])
        path.addRect(QRectF(-a, -a, 2 * a, 2 * a))
    else:                        # unknown: quatrefoil (lobes), upper or lower half for air / subsurface
        r = 0.62 * a
        spots = [(-0.55 * a, -0.55 * a), (0.55 * a, -0.55 * a), (-0.55 * a, 0.55 * a), (0.55 * a, 0.55 * a)]
        if dim == AIR:
            spots = [(-0.55 * a, -0.45 * a), (0.55 * a, -0.45 * a), (0, -0.7 * a)]
            path.addRect(QRectF(-0.55 * a, -0.45 * a, 1.1 * a, 1.05 * a))
        elif dim == SUBSURFACE:
            spots = [(-0.55 * a, 0.45 * a), (0.55 * a, 0.45 * a), (0, 0.7 * a)]
            path.addRect(QRectF(-0.55 * a, -0.6 * a, 1.1 * a, 1.05 * a))
        for x, y in spots:
            path.addEllipse(QPointF(x, y), r, r)
        if dim in (GROUND, SURFACE):
            path.addRect(QRectF(-0.6 * a, -0.6 * a, 1.2 * a, 1.2 * a))
    return path.simplified()


def aircraft_glyph(s: float) -> QPainterPath:
    """A small fixed-wing plane, to be stroked, for the middle of an air frame."""
    g = QPainterPath()
    k = s * 0.55
    g.moveTo(0, -k * 1.0)       # fuselage
    g.lineTo(0, k * 0.9)
    g.moveTo(-k * 1.0, k * 0.1)  # wings
    g.lineTo(0, -k * 0.35)
    g.lineTo(k * 1.0, k * 0.1)
    g.moveTo(-k * 0.5, k * 0.9)  # tail
    g.lineTo(0, k * 0.55)
    g.lineTo(k * 0.5, k * 0.9)
    return g
