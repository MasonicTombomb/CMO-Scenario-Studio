"""Small shared helpers that make the editor pages self-explanatory.

``attach_empty_hint`` shows a short "what to do first" message over a list or table while it has no rows.
``explain_disabled`` swaps a widget's tooltip for the reason it is greyed out while it is disabled.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QAbstractItemView, QLabel, QWidget


class _EmptyHint(QObject):
    def __init__(self, view: QAbstractItemView, text: str):
        super().__init__(view)
        self.view = view
        self.label = QLabel(text, view.viewport())
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.label.setStyleSheet("color: #8b8f99; background: transparent; padding: 12px;")
        view.viewport().installEventFilter(self)
        m = view.model()
        for sig in (m.rowsInserted, m.rowsRemoved, m.modelReset, m.layoutChanged):
            sig.connect(self.update)
        self.update()

    def eventFilter(self, obj, ev):  # noqa: N802
        if ev.type() == QEvent.Type.Resize:
            self.update()
        return False

    def update(self, *_):
        try:
            self.label.setGeometry(self.view.viewport().rect())
            self.label.setVisible(self.view.model().rowCount() == 0)
            self.label.raise_()
        except RuntimeError:   # the view is being destroyed: its model still emits rowsRemoved during teardown
            pass


def attach_empty_hint(view: QAbstractItemView, text: str) -> QLabel:
    """Show ``text`` centred over ``view`` whenever it has no rows. Returns the label (set its text to change it)."""
    return _EmptyHint(view, text).label


class _WhyDisabled(QObject):
    def __init__(self, w: QWidget, why: str):
        super().__init__(w)
        self.w, self.why, self.base = w, why, w.toolTip()
        w.installEventFilter(self)
        self._apply()

    def _apply(self):
        self.w.setToolTip(self.base if self.w.isEnabled() else self.why)

    def eventFilter(self, obj, ev):  # noqa: N802
        if ev.type() == QEvent.Type.EnabledChange:
            self._apply()
        return False


def explain_disabled(w: QWidget, why: str) -> None:
    """While ``w`` is disabled its tooltip reads ``why``; when enabled it goes back to its normal tooltip."""
    _WhyDisabled(w, why)
