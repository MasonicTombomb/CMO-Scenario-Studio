"""The Order of battle page's force comparison and deployment history tabs."""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QHBoxLayout, QHeaderView, QLabel, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ...model import compare
from ...model.project import Deployment
from ..widgets import IdCombo, PickerDialog, hint_label
from .orbat_tabs import _button

_ID = Qt.ItemDataRole.UserRole


def _table(headers: list[str]) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    t.horizontalHeader().setStretchLastSection(True)
    return t


class CompareTab(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self._analyst = compare.Analyst()
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.a, self.b = IdCombo(), IdCombo()
        for label, box in (("Side A:", self.a), ("Side B:", self.b)):
            row.addWidget(QLabel(label))
            row.addWidget(box)
            box.currentIndexChanged.connect(lambda *_: self.refresh())
        self.believed = QCheckBox("Side B as A believes it")
        self.believed.setToolTip("Count side B from side A's intelligence reports instead of the truth")
        self.believed.clicked.connect(lambda *_: self.refresh())
        row.addWidget(self.believed)
        self.reserves = QCheckBox("Include reinforcements")
        self.reserves.clicked.connect(lambda *_: self.refresh())
        row.addWidget(self.reserves)
        row.addStretch()
        lay.addLayout(row)
        self.note = hint_label("")
        lay.addWidget(self.note)
        self.table = _table(["Capability", "Side A", "Side B", "A : B"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(False)
        lay.addWidget(self.table)

    def refresh(self) -> None:
        p = self.page.project
        items = [(s.name, s.id) for s in p.sides]
        fresh = not self.a.count()
        self.a.set_items(items)
        self.b.set_items(items)
        if fresh and len(items) > 1:
            self.b.set_current_id(items[1][1])
        if self.page.tabs.currentWidget() is not self:      # database queries only when it is looked at
            return
        if self._analyst.db is not self.page.ctx.db:
            self._analyst = compare.Analyst(self.page.ctx.db)
        a, b, more = self.a.current_id(), self.b.current_id(), self.reserves.isChecked()
        believed = self.believed.isChecked()
        left = compare.actual(p, a) + (compare.actual(p, a, True) if more else [])
        right = compare.believed(p, a, b) if believed else \
            compare.actual(p, b) + (compare.actual(p, b, True) if more else [])
        try:
            (ta, ua, _), (tb, ub, assumed) = self._analyst.tally(left), self._analyst.tally(right)
        except sqlite3.Error as exc:
            self.note.setText(f"The database could not be read: {exc}")
            return
        notes = [] if self.page.ctx.db else ["No database loaded: platforms only."]
        if self.page.ctx.db and (ua or ub):
            notes.append(f"Weapons and sensors unknown for {ua} platform(s) of A and {ub} of B.")
        if assumed:
            notes.append(f"{assumed} reported aircraft had no loadout reported: a typical one for the class is assumed.")
        notes.append("Expected hits are the number carried times the database hit chance; they ignore jamming, crew skill and "
                     "tactics. A weapon that can hit several kinds of target is "
                     "counted in each of those rows.")
        self.note.setText(" ".join(notes))
        self.table.setRowCount(0)
        if believed and not right:
            self.note.setText("Side A has no intelligence reports about side B: add some on the Intelligence tab.")
            return
        for r, values in enumerate(compare.balance(ta, tb)):
            self.table.insertRow(r)
            for c, v in enumerate(values):
                item = QTableWidgetItem(v if isinstance(v, str) else f"{v:,.0f}" if v == int(v) else f"{v:,.1f}")
                if c:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.setColumnWidth(0, 320)


class HistoryTab(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        row.addWidget(QLabel("Side:"))
        self.side = IdCombo()
        self.side.currentIndexChanged.connect(lambda *_: self.refresh())
        row.addWidget(self.side)
        _button(row, "Add entry...", "Record when a unit arrives, departs, relocates or becomes operational", self.add)
        _button(row, "Remove", "Remove the selected entries that you added", self.remove)
        row.addStretch()
        lay.addLayout(row)
        lay.addWidget(hint_label("Rows from spawn events and courses follow the scenario. Entries you add are planning "
                                 "notes only: they do not move or create anything. This is the truth, so it never "
                                 "goes into briefings."))
        self.table = _table(["Minutes after start", "Side", "Unit", "What", "Detail"])
        self.table.itemChanged.connect(self._cell)
        lay.addWidget(self.table)

    def refresh(self) -> None:
        p = self.page.project
        self.side.set_items([(s.name, s.id) for s in p.sides], blank="All sides")
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for r, e in enumerate(compare.history(p, self.side.current_id())):
            self.table.insertRow(r)
            values = ["" if e.minutes is None else str(e.minutes), p.side_name(e.side), e.unit, e.what, e.detail]
            for c, v in enumerate(values):
                item = QTableWidgetItem(v)
                if not (e.manual and c in (0, 4)):
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 0:
                    item.setData(_ID, e.manual)
                self.table.setItem(r, c, item)
            if e.manual:
                box = QComboBox()
                box.addItems(compare.KINDS)
                box.setCurrentText(e.what)
                box.textActivated.connect(lambda text, i=e.manual: self._set(i, "what", text))
                self.table.item(r, 3).setText("")
                self.table.setCellWidget(r, 3, box)
        self.table.resizeColumnsToContents()
        for c, width in ((1, 110), (2, 220), (3, 190)):
            self.table.setColumnWidth(c, width)
        self.table.blockSignals(False)

    def _set(self, ident: str, field: str, value) -> None:
        d = next((x for x in self.page.project.deployments if x.id == ident), None)
        if d is not None and getattr(d, field) != value:
            with self.page.edit("Edit deployment entry", "orbat"):
                setattr(d, field, value)
        QTimer.singleShot(0, self.refresh)          # not now: may be inside a signal of the table being rebuilt

    def _cell(self, item: QTableWidgetItem) -> None:
        ident = self.table.item(item.row(), 0).data(_ID)
        text = item.text().strip()
        if item.column() == 4:
            d = next((x for x in self.page.project.deployments if x.id == ident), None)
            if d is not None and text != " - ".join(x for x in (d.place, d.notes) if x):
                with self.page.edit("Edit deployment entry", "orbat"):
                    d.place, d.notes = text, ""
        elif item.column() == 0:
            try:
                self._set(ident, "minutes", int(text) if text else None)
            except ValueError:
                self.page.ctx.status(f"'{text}' is not a whole number of minutes.")
                QTimer.singleShot(0, self.refresh)

    def add(self):
        p, sid = self.page.project, self.side.current_id()
        items = [(f"{p.side_name(u.side)}: {u.name}  ({u.db_name})", u.id)
                 for u in p.units if not sid or u.side == sid]
        dlg = PickerDialog("Add deployment entry for", items, parent=self)
        if dlg.exec() and dlg.selected_ids():
            with self.page.edit("Add deployment entry", "orbat"):
                p.deployments.extend(Deployment(unit=i) for i in dlg.selected_ids())
            self.refresh()

    def remove(self):
        ids = {self.table.item(i.row(), 0).data(_ID) for i in self.table.selectionModel().selectedRows()} - {""}
        if ids:
            with self.page.edit("Remove deployment entries", "orbat"):
                self.page.project.deployments = [d for d in self.page.project.deployments if d.id not in ids]
            self.refresh()
