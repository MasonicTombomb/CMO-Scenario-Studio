"""PySide6 port checks for the editor pages and widgets (behaviour that differs from PyQt6)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")
ROOT = Path(__file__).resolve().parents[1]

_WIZARD_SCRIPT = """
import sys
sys.path.insert(0, sys.argv[1])
from PySide6.QtWidgets import QApplication
app = QApplication([])
from cmo_studio.ui.scenario_wizard import ScenarioWizard
w = ScenarioWizard(["DB3K_519.db3"], "DB3K_519.db3")
print(w.start.text(), w.spec().start.isoformat())
"""


@pytest.mark.parametrize("tz", ["UTC", "EST5EDT", "CET-1CEST"])
def test_wizard_default_start_is_zulu_in_any_local_timezone(tz):
    env = dict(os.environ, TZ=tz, QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", _WIZARD_SCRIPT, str(ROOT / "src")], env=env,
                         capture_output=True, text=True, check=True).stdout.strip()
    assert out == "2030-03-01 06:00 Z 2030-03-01T06:00:00"


@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_menu_addaction_default_arg_lambda_gets_its_default(app):
    """QMenu.addAction(text, lambda c=code: ...) must not receive the 'checked' bool in c."""
    from cmo_studio.ui.pages.scripts_page import SNIPPETS, snippet_menu
    from cmo_studio.ui.widgets import CodeEditor
    ed = CodeEditor()
    menu = snippet_menu(None, ed)
    menu.actions()[0].trigger()
    assert ed.toPlainText() == list(SNIPPETS.values())[0] + "\n"


def test_item_data_roundtrips_tuples_and_objects(app):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QListWidgetItem
    it = QListWidgetItem("x")
    for v in (("side", "s_1"), {"a": 1}, "", None):
        it.setData(Qt.ItemDataRole.UserRole, v)
        assert it.data(Qt.ItemDataRole.UserRole) == v
