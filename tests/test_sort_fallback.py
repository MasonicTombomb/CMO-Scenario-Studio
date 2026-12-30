import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")


def test_table_items_with_non_numeric_text_sort_by_text_and_do_not_recurse():
    from cmo_studio.ui.db_browser import _NumItem
    from cmo_studio.ui.loadout_viewer import _Num
    assert (_NumItem("abc") < _NumItem("abd")) is True
    assert (_NumItem("12") < _NumItem("9")) is False          # numbers still compare as numbers
    assert (_Num("x") < _Num("y")) is True
    assert (_Num(2) < _Num(10)) is True
