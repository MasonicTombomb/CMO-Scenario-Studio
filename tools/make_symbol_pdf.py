"""Write docs/NATO-symbols.pdf: every map symbol, from the database types and class-name rules.

Run from the repository root:  python tools/make_symbol_pdf.py
The list of database types is tests/data_db3k_types.tsv (DB3K_520).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QMarginsF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from cmo_studio.model.symbology import Mark, resolve  # noqa: E402
from cmo_studio.ui.map import symbols  # noqa: E402

# units told apart by class name, not by a database type: (unit type, category, type, example name, label)
BY_NAME = [("GroundUnit", "Infantry", "", n, n) for n in (
    "Rifleman", "Automatic Rifleman", "MG Team", "AT Team", "MANPADS Team", "Combat Swimmer", "SOF Trooper",
    "UAV Operator", "Fireteam Leader", "Civilian")]
BY_NAME += [("Facility", "Mobile Personnel", t, n, label) for t, n, label in (
    ("Infantry", "Inf Sec (Sniper)", "Sniper section"), ("Special Forces", "Inf Plt (SEAL)", "SEAL / SBS platoon"),
    ("Recon", "Inf Sec (Forward Air Controller)", "Forward air controller"),
    ("Recon", "Inf Sec (Observation Post)", "Observation post"))]
BY_NAME += [("Facility", "Building (Surface)", "None", n, n) for n in (
    "Airfield", "Runway", "Helipad", "Hangar", "Pier", "Bridge", "Command Post", "Antenna Tower",
    "Bottom Fixed Array", "Minefield", "Coastal Fort", "Bunker", "Building", "Structure")]
SECTIONS = [("Aircraft", ("Aircraft",)), ("Ground units", ("GroundUnit",)), ("Facilities and bases", ("Facility",)),
            ("Ships", ("Ship",)), ("Submarines", ("Submarine",)), ("Satellites", ("Satellite",))]


def catalogue(utypes):
    """{mark: [labels]} for one section of the document."""
    out: dict = {}
    text = (ROOT / "tests" / "data_db3k_types.tsv").read_text(encoding="utf-8")
    rows = [(*line.split("\t"), "", "") for line in text.splitlines()]
    for utype, category, subtype, name, label in rows + BY_NAME:
        if utype not in utypes:
            continue
        if not label:
            label = category if utype == "GroundUnit" else " ".join(subtype.split())
            if utype == "Facility" and label == "None":
                label = category
            if utype == "Aircraft" and category in ("Helicopter", "Tiltrotor"):
                label = f"{category}: {label}"
        mark = resolve(utype, category, subtype, name)
        if utype == "Facility" and mark.installation:
            label += " (fixed site)"
        labels = out.setdefault(mark, [])
        if label not in labels:
            labels.append(label)
    return out


def main() -> None:
    app = QApplication.instance() or QApplication([])
    w = QPdfWriter(str(ROOT / "docs" / "NATO-symbols.pdf"))
    w.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    w.setPageMargins(QMarginsF(14, 14, 14, 14), QPageLayout.Unit.Millimeter)
    w.setResolution(96)
    w.setTitle("CMO Scenario Studio: NATO / APP-6 style map symbols")
    p = QPainter(w)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    width, height = w.width(), w.height()
    columns = [width - 215 + 58 * i for i in range(4)]
    y = 0

    def text(rect, t, size=9, bold=False):
        f = QFont("Segoe UI")
        f.setPointSize(size)
        f.setBold(bold)
        p.setFont(f)
        p.setPen(QColor("#000000"))
        flags = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap
        p.drawText(rect, flags, t)

    def header(title):
        nonlocal y
        if y > height - 130:
            w.newPage()
            y = 0
        text(QRectF(0, y + 8, width, 26), title, 13, True)
        for x, name in zip(columns, ("Friendly", "Hostile", "Neutral", "Unknown")):
            text(QRectF(x - 22, y + 34, 60, 18), name, 8, True)
        y += 56

    def row(mark, label, title):
        nonlocal y
        if y > height - 46:
            w.newPage()
            y = 0
            header(title + " (continued)")
        text(QRectF(0, y, columns[0] - 40, 46), label)
        for x, aff in zip(columns, "FHNU"):
            p.save()
            p.translate(x, y + 26)
            symbols.draw_symbol(p, mark, aff, 14, QColor(symbols.FILL[aff]), QPen(QColor("#000000"), 1.4))
            p.restore()
        y += 48

    text(QRectF(0, 0, width, 30), "NATO / APP-6 style map symbols", 16, True)
    text(QRectF(0, 32, width, 60), "Turn on in Settings > Map symbols. Frame colour and shape say who the unit belongs "
         "to and where it operates. The symbol comes from the unit's database category and type, or its class name. "
         "Drawn in the APP-6 style, not checked against the standard's drawings.")
    y = 96
    header("Echelon and installation marks")
    for code, label in [("..", "Section"), ("...", "Platoon, troop, flight"), ("|", "Company, battery"),
                        ("||", "Battalion"), ("|||", "Regiment"), ("X", "Brigade"), ("XX", "Division")]:
        row(Mark("ground", ("infantry",), echelon=code), label + " (from the class name)", "Echelon marks")
    row(Mark("ground", ("radar",), installation=True), "Fixed installation", "Echelon marks")
    for title, utypes in SECTIONS:
        header(title)
        for mark, labels in catalogue(utypes).items():
            row(mark, ", ".join(labels), title)
    p.end()
    print(f"docs/NATO-symbols.pdf written ({app.applicationName() or 'ok'})")


if __name__ == "__main__":
    main()
