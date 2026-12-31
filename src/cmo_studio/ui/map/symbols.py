"""NATO / APP-6 style unit symbols for the map: the drawing. Which unit gets what is in ``model.symbology``.

A symbol is a *frame* (its shape says who the unit belongs to and where it operates, its fill follows the standard:
friendly blue, hostile red, neutral green, unknown yellow) with icon parts and/or letters inside, an echelon mark above
it for formations and a bar on top for fixed installations. The icons are drawn here in the APP-6 style; they have not been checked against the standard's drawings.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QTransform

from ...model.symbology import Mark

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
        path.setFillRule(Qt.FillRule.WindingFill)    # overlapping lobes must merge, not cancel out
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


def text_path(text: str, box: QRectF) -> QPainterPath:
    """``text`` as a filled path, as large as fits ``box`` and centred in it."""
    font = QFont()
    font.setPixelSize(100)       # drawn large then scaled, so small marks keep their shape
    font.setBold(True)
    path = QPainterPath()
    path.addText(0, 0, font, text)
    r = path.boundingRect()
    k = min(box.width() / r.width(), box.height() / r.height())
    c = box.center()
    return QTransform().translate(c.x(), c.y()).scale(k, k).translate(-r.center().x(), -r.center().y()).map(path)


def icon_box(aff: str, dim: str, s: float) -> QRectF:
    """The area inside a frame that icons and letters are drawn in."""
    if aff == "F" and dim == GROUND:
        w, h = 1.3 * s, 0.9 * s
    elif aff == "H":
        w, h = 0.85 * s, 0.7 * s
    else:
        w, h = 0.9 * s, 0.75 * s
    y = {AIR: -0.2, SUBSURFACE: 0.2}.get(dim, 0.0) * s      # air and subsurface frames sit off centre
    return QRectF(-w, y - h, 2 * w, 2 * h)


def _icon(name: str, r: QRectF) -> tuple[QPainterPath, QPainterPath]:
    """One icon part inside ``r`` as (lines to stroke, shapes to fill)."""
    line, solid = QPainterPath(), QPainterPath()
    cx, cy, w, h = r.center().x(), r.center().y(), r.width() / 2, r.height() / 2

    def pt(x: float, y: float) -> QPointF:          # -1..1 across the box
        return QPointF(cx + x * w, cy + y * h)

    def poly(*points, path=line, close=False):
        path.moveTo(pt(*points[0]))
        for p in points[1:]:
            path.lineTo(pt(*p))
        if close:
            path.closeSubpath()

    def dot(x, y, size, path=solid):
        path.addEllipse(pt(x, y), size * h, size * h)

    if name == "infantry":
        poly((-1, -1), (1, 1))
        poly((-1, 1), (1, -1))
    elif name == "armour":
        line.addRoundedRect(QRectF(pt(-0.68, -0.48), pt(0.68, 0.48)), 0.48 * h, 0.48 * h)
    elif name == "recon":
        poly((-1, 1), (1, -1))
    elif name == "motor":
        poly((0, -1), (0, 1))
    elif name == "wheels":
        low = h < r.width() / 3                 # a modifier strip, else along the bottom of the full box
        for x in (-0.6, 0, 0.6) if low else (-0.45, 0, 0.45):
            dot(x, 0 if low else 0.82, 0.6 if low else 0.17)
    elif name == "towed":
        dot(-0.6, 0, 0.6, line)
        dot(0.6, 0, 0.6, line)
        poly((-0.35, 0), (0.35, 0))
    elif name == "tracks":
        line.addRoundedRect(QRectF(pt(-0.8, -0.6), pt(0.8, 0.6)), 0.6 * h, 0.6 * h)
    elif name == "artillery":
        dot(0, 0, 0.5)
    elif name == "rocket":
        dot(0, 0.4, 0.45)
        poly((-0.4, -0.2), (0, -0.55), (0.4, -0.2))
        poly((-0.4, -0.55), (0, -0.9), (0.4, -0.55))
    elif name == "mortar":
        dot(0, 0.55, 0.22, line)
        poly((0, 0.3), (0, -0.85))
        poly((-0.25, -0.45), (0, -0.85), (0.25, -0.45))
    elif name == "antitank":
        poly((-1, 1), (0, -1), (1, 1))
    elif name == "airdefence":
        line.moveTo(pt(-1, 1))
        line.quadTo(pt(0, -0.1), pt(1, 1))
    elif name == "missile":
        poly((-0.18, 0.75), (-0.18, -0.45), (0, -0.85), (0.18, -0.45), (0.18, 0.75))
    elif name == "gun":
        poly((-0.18, 0.4), (-0.18, -0.8))
        poly((0.18, 0.4), (0.18, -0.8))
    elif name == "radar":
        line.moveTo(pt(-0.65, -0.55))
        line.quadTo(pt(-0.75, 0.75), pt(0.45, 0.65))
        line.closeSubpath()
        poly((-0.15, 0.1), (0.25, -0.75), (0.35, -0.15), (0.75, -0.95))
    elif name == "engineer":
        poly((-0.65, 0.45), (-0.65, -0.45), (0.65, -0.45), (0.65, 0.45))
        poly((0, -0.45), (0, 0.45))
    elif name == "supply":
        poly((-1, 0.45), (1, 0.45))
    elif name in ("rifle", "lmg", "hmg"):           # weapon arrow; one bar for light, two for a machine gun
        poly((0, 0.9), (0, -0.9))
        poly((-0.25, -0.5), (0, -0.9), (0.25, -0.5))
        for i in range({"rifle": 0, "lmg": 1, "hmg": 2}[name]):
            poly((-0.35, 0.1 + 0.35 * i), (0.35, 0.1 + 0.35 * i))
    elif name == "swimmer":
        dot(0.45, -0.55, 0.24)
        poly((-0.7, -0.15), (-0.2, -0.45), (0.15, -0.05), (0.65, 0.05))
        for y in (0.45, 0.85):
            line.moveTo(pt(-0.9, y))
            line.cubicTo(pt(-0.45, y - 0.4), pt(-0.45, y + 0.3), pt(0, y))
            line.cubicTo(pt(0.45, y - 0.4), pt(0.45, y + 0.3), pt(0.9, y))
    elif name == "parachute":
        line.moveTo(pt(-0.8, 0.3))
        line.quadTo(pt(-0.4, -1.1), pt(0, 0.3))
        line.quadTo(pt(0.4, -1.1), pt(0.8, 0.3))
    elif name == "anchor":
        poly((0, -0.6), (0, 0.9))
        poly((-0.35, -0.3), (0.35, -0.3))
        dot(0, -0.78, 0.2, line)
        line.moveTo(pt(-0.6, 0.3))
        line.quadTo(pt(0, 1.5), pt(0.6, 0.3))
    elif name == "rotary":
        poly((0, 0), (-0.9, -0.6), (-0.9, 0.6), path=solid, close=True)
        poly((0, 0), (0.9, -0.6), (0.9, 0.6), path=solid, close=True)
    elif name == "plane":
        poly((0, -0.95), (0, 0.85))
        poly((-0.9, 0.15), (0, -0.3), (0.9, 0.15))
        poly((-0.45, 0.9), (0, 0.55), (0.45, 0.9))
    return line, solid


MODIFIERS = ("parachute", "anchor", "wheels", "towed", "tracks")     # drawn small, under the main icon


def draw_symbol(p: QPainter, mark: Mark, aff: str, s: float, fill: QColor, pen: QPen) -> None:
    """Draw the whole symbol centred on (0, 0); ``s`` is the frame half-size, ``pen`` draws the frame."""
    p.save()
    frame = frame_path(aff, mark.dim, s)
    p.setBrush(QBrush(fill))
    p.setPen(pen)
    p.drawPath(frame)
    box = icon_box(aff, mark.dim, s)
    modifiers = MODIFIERS if "infantry" not in mark.icons else ("parachute", "anchor")
    main = [n for n in mark.icons if n not in modifiers]
    low = [n for n in mark.icons if n in modifiers]
    upper, lower = box, None
    if main and (low or mark.text):                # icons above, modifier icon or letters below
        upper = QRectF(box.left(), box.top(), box.width(), box.height() * 0.6)
        lower = QRectF(box.left(), upper.bottom() + 0.6, box.width(), box.bottom() - upper.bottom() - 0.6)
    ink = QPen(QColor("#000000"), max(1.0, s * 0.12))
    ink.setCapStyle(Qt.PenCapStyle.RoundCap)

    def put(names, rect):
        for n in names:
            line, solid = _icon(n, rect)
            p.strokePath(line, ink)
            p.fillPath(solid, QColor("#000000"))

    put(main, upper)
    if lower is not None:
        put(low, QRectF(lower.center().x() - lower.height(), lower.top(), 2 * lower.height(), lower.height()))
    if mark.text:
        room = lower if lower is not None else box.adjusted(box.width() * 0.08, box.height() * 0.08,
                                                            -box.width() * 0.08, -box.height() * 0.08)
        p.fillPath(text_path(mark.text, room), QColor("#000000"))
    top = frame.boundingRect().top()
    if mark.installation:
        p.setBrush(QColor("#000000"))
        p.setPen(QPen(QColor("#ffffff"), 0.8))      # the outline keeps it visible on a dark map
        p.drawRect(QRectF(-0.55 * s, top - 0.32 * s, 1.1 * s, 0.3 * s))
    if mark.echelon:
        _echelon(p, mark.echelon, top - (0.6 if mark.installation else 0.32) * s, s)
    p.restore()


def _echelon(p: QPainter, code: str, y: float, s: float) -> None:
    """Dots (section, platoon), bars (company, battalion, regiment) or crosses (brigade, division) on a white plate,
    so they read on the dark map as well as on paper."""
    n, step, k = len(code), 0.5 * s, 0.2 * s
    path = QPainterPath()
    for i in range(n):
        x = (i - (n - 1) / 2) * step
        if code[0] == ".":
            path.addEllipse(QPointF(x, y), k * 0.9, k * 0.9)
        elif code[0] == "|":
            path.addRect(QRectF(x - k * 0.4, y - k * 1.2, k * 0.8, k * 2.4))
        else:
            for dx in (-1, 1):
                path.moveTo(x - dx * k, y - k)
                path.lineTo(x + dx * k, y + k)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ffffff"))
    p.drawRoundedRect(path.boundingRect().adjusted(-1.5, -1, 1.5, 1), 2, 2)
    if code[0] == "X":
        p.strokePath(path, QPen(QColor("#000000"), 1.4))
    else:
        p.fillPath(path, QColor("#000000"))
