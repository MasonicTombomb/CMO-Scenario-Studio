"""PySide6 port checks for the map, tile loader, PDF fallback and settings."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_qt_pdf_fallback_writes_pdf(app, tmp_path):
    """The no-browser path must print: PySide6 names QTextDocument.print_, not print."""
    from cmo_studio.export.pdf import _qt_pdf
    out = tmp_path / "a.pdf"
    assert _qt_pdf("<h1>Hi</h1><p>text</p>", out) == "qt"
    assert out.read_bytes().startswith(b"%PDF")


@pytest.fixture
def map_widget(app, tmp_path, sample):
    from cmo_studio.ui.map.map_widget import MapWidget
    from cmo_studio.ui.map.tiles import TileCache
    tc = TileCache(tmp_path / "tiles")
    tc.set_source("")
    m = MapWidget(tc)
    m.resize(900, 600)
    m.set_project(sample)
    m.fit_project()
    m.show()
    yield m
    m.close()


def test_map_wheel_zoom_and_keys(map_widget):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtTest import QTest
    m = map_widget
    z = m.zoom
    pos = QPointF(300, 200)
    up = QWheelEvent(pos, pos, QPoint(0, 0), QPoint(0, 120), Qt.MouseButton.NoButton,
                     Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QtWidgets.QApplication.sendEvent(m, up)
    assert m.zoom == z + 1
    QTest.keyClick(m, Qt.Key.Key_Minus)
    assert m.zoom == z
    QTest.keyClick(m, Qt.Key.Key_Equal)
    assert m.zoom == z + 1
    QTest.keyClick(m, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    assert len(m.multi) >= 1


def test_map_paints_every_symbology_and_tool(map_widget):
    from PySide6.QtCore import QPointF
    from cmo_studio.ui.map.map_widget import Tool
    m = map_widget
    for sym in ("studio", "nato"):
        m.symbology = sym
        m.show_grid = True
        m.attribution = "x"
        m.set_tool(Tool.MEASURE)
        m._measure = [(59, 25), (60, 26), (60, 27)]
        assert not m.grab().isNull()
        m.set_tool(Tool.ZONE)
        m._draft = [[59, 25], [60, 26]]
        m._mouse = QPointF(100, 100)
        assert not m.grab().isNull()


def test_tile_loader_http(app, tmp_path):
    """Real HTTP: user agent sent, tile cached, 404 and junk bodies recorded as failures, no stuck slots."""
    import http.server
    import threading
    import time
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QColor, QImage
    from cmo_studio.ui.map.tiles import USER_AGENT, TileCache
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("User-Agent"))
            if self.path.startswith("/bad"):
                self.send_response(404)
                self.end_headers()
                return
            if self.path.startswith("/junk"):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"not an image")
                return
            im = QImage(256, 256, QImage.Format.Format_RGB32)
            im.fill(QColor("red"))
            ba = QByteArray()
            buf = QBuffer(ba)
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            im.save(buf, "PNG")
            self.send_response(200)
            self.end_headers()
            self.wfile.write(bytes(ba))

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def run(path):
        tc = TileCache(tmp_path / path.strip("/"))
        tc.set_source(base + path + "/{z}/{x}/{y}.png")
        tc.tile(1, 0, 0)
        end = time.time() + 5
        while (tc._active or tc._pending) and time.time() < end:
            app.processEvents()
            time.sleep(0.01)
        return tc

    try:
        ok = run("/ok")
        assert ok.tile(1, 0, 0) is not None and ok.tile(1, 0, 0).width() == 256
        assert seen[0] == USER_AGENT
        for bad in ("/bad", "/junk"):
            tc = run(bad)
            assert tc.tile(1, 0, 0) is None and len(tc._failed) == 1 and tc._active == 0
    finally:
        srv.shutdown()
        srv.server_close()
