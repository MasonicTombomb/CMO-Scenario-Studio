from PyQt6.QtWidgets import QApplication, QListWidget, QPushButton

from cmo_studio.ui.hints import attach_empty_hint, explain_disabled

_app = QApplication.instance() or QApplication([])


def test_empty_hint_follows_row_count():
    lw = QListWidget()
    lw.resize(300, 200)
    lw.show()
    lab = attach_empty_hint(lw, "Nothing yet")
    assert lab.isVisible()
    lw.addItem("x")
    assert not lab.isVisible()
    lw.clear()
    assert lab.isVisible()
    assert lab.geometry() == lw.viewport().rect()


def test_explain_disabled_swaps_tooltip():
    b = QPushButton("Go")
    b.setToolTip("Runs it")
    explain_disabled(b, "Select a unit first")
    b.setEnabled(False)
    assert b.toolTip() == "Select a unit first"
    b.setEnabled(True)
    assert b.toolTip() == "Runs it"
    b.setEnabled(False)
    assert b.toolTip() == "Select a unit first"
