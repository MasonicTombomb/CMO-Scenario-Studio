"""The Order of battle page's extra tabs: the force hierarchy and each side's intelligence picture."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
                               QWidget)

from ...model import orbat
from ...model.enums import UNIT_TYPES
from ...model.project import IntelReport, OrbatNode
from ..widgets import IdCombo, PickerDialog, hint_label

_ID = Qt.ItemDataRole.UserRole


def _button(row: QHBoxLayout, text: str, tip: str, fn) -> QPushButton:
    b = QPushButton(text)
    b.setToolTip(tip)
    b.clicked.connect(lambda *_: fn())
    row.addWidget(b)
    return b


class TreeTab(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        row.addWidget(QLabel("Side:"))
        self.side = IdCombo()
        self.side.currentIndexChanged.connect(lambda *_: self.refresh())
        row.addWidget(self.side)
        _button(row, "Add formation", "Add a formation under the selected one (or at the top)", self.add)
        _button(row, "Rename...", "Rename the selected formation", self.rename)
        self.level = QComboBox()
        self.level.addItems(orbat.LEVELS)
        self.level.setToolTip("Level of the selected formation")
        self.level.activated.connect(lambda *_: self.set_level())
        row.addWidget(self.level)
        _button(row, "Add units...", "Put units into the selected formation", self.assign)
        _button(row, "Move to...", "Move the selected formation or units elsewhere", self.move)
        _button(row, "Remove", "Remove the selected formation; what is in it moves up a level", self.remove)
        _button(row, "Build from groups and bases", "Make formations from unit group tags and host bases", self.build)
        row.addStretch()
        lay.addLayout(row)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Formation / unit", "Level / class", "Strength", "Status"])
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree.itemSelectionChanged.connect(self._selected)
        lay.addWidget(self.tree)

    @property
    def project(self):
        return self.page.project

    def _picked(self) -> list[str]:
        return [i.data(0, _ID) for i in self.tree.selectedItems() if i.data(0, _ID)]

    def _node(self) -> str:
        return next((x for x in self._picked() if self.project.orbat_node(x)), "")

    def _selected(self):
        n = self.project.orbat_node(self._node())
        if n:
            self.level.setCurrentText(n.level)

    def refresh(self) -> None:
        p = self.project
        self.side.set_items([(s.name, s.id) for s in p.sides])
        sid = self.side.current_id()
        keep = set(self._picked())
        self.tree.blockSignals(True)
        self.tree.clear()

        def unit_item(parent, u):
            status = "Reserve" if u.reserve else orbat.STATUS.get(u.status, u.status)
            item = QTreeWidgetItem(parent, [u.name, u.db_name, str(max(1, u.count)), status])
            item.setData(0, _ID, u.id)
            item.setSelected(u.id in keep)

        def node_item(parent, n) -> int:
            item = QTreeWidgetItem(parent, [n.name, n.level])
            item.setData(0, _ID, n.id)
            item.setSelected(n.id in keep)
            total = 0
            for child in orbat.children(p, sid, n.id):
                total += node_item(item, child)
            for u in orbat.units_in(p, sid, n.id):
                unit_item(item, u)
                total += max(1, u.count)
            item.setText(2, str(total))
            item.setExpanded(True)
            return total

        for n in orbat.children(p, sid, ""):
            node_item(self.tree, n)
        loose = orbat.units_in(p, sid, "")
        if loose:
            head = QTreeWidgetItem(self.tree, ["Unassigned", "", str(sum(max(1, u.count) for u in loose))])
            for u in loose:
                unit_item(head, u)
        self.tree.blockSignals(False)
        for c in range(3):
            self.tree.resizeColumnToContents(c)

    def _change(self, label: str, fn) -> None:
        with self.page.edit(label, "orbat"):
            fn()
        self.refresh()

    def add(self):
        sid = self.side.current_id()
        name, ok = QInputDialog.getText(self, "Add formation", "Name:")
        if sid and ok and name.strip():
            node = OrbatNode(side=sid, name=name.strip(), level=self.level.currentText(), parent=self._node())
            self._change("Add formation", lambda: self.project.orbat.append(node))

    def rename(self):
        n = self.project.orbat_node(self._node())
        if n:
            name, ok = QInputDialog.getText(self, "Rename formation", "Name:", text=n.name)
            if ok and name.strip():
                self._change("Rename formation", lambda: setattr(self.project.orbat_node(n.id), "name", name.strip()))

    def set_level(self):
        nid, level = self._node(), self.level.currentText()
        if nid:
            self._change("Set formation level", lambda: setattr(self.project.orbat_node(nid), "level", level))

    def assign(self):
        nid, sid = self._node(), self.side.current_id()
        if not nid:
            self.page.ctx.status("Select a formation first.")
            return
        items = [(f"{u.name}  ({u.db_name})", u.id) for u in self.project.units_of_side(sid) if u.orbat != nid]
        dlg = PickerDialog("Add units to formation", items, parent=self)
        if dlg.exec() and dlg.selected_ids():
            ids = dlg.selected_ids()
            self._change("Add units to formation",
                         lambda: [setattr(self.project.unit(i), "orbat", nid) for i in ids])

    def move(self):
        ids, sid = self._picked(), self.side.current_id()
        if not ids:
            return
        banned: set[str] = set()
        for i in ids:
            if self.project.orbat_node(i):
                banned |= orbat.descendants(self.project, i)
        items = [("(top level)", "")] + [(f"{n.name}  ({n.level})", n.id) for n in self.project.orbat
                                          if n.side == sid and n.id not in banned]
        dlg = PickerDialog("Move to", items, parent=self, multi=False)
        if not (dlg.exec() and dlg.list.selectedItems()):
            return
        dest = dlg.selected_ids()[0]

        def do():
            for i in ids:
                u = self.project.unit(i)
                if u:
                    u.orbat = dest
                else:
                    orbat.move_node(self.project, i, dest)
        self._change("Move in order of battle", do)

    def remove(self):
        ids = [i for i in self._picked() if self.project.orbat_node(i)]
        if ids:
            self._change("Remove formation", lambda: [orbat.remove_node(self.project, i) for i in ids])

    def build(self):
        sid = self.side.current_id()
        if sid:
            self._change("Build order of battle", lambda: orbat.build_tree(self.project, sid))


COLUMNS = ["About", "Type", "Equipment", "Count", "Confidence", "Latitude", "Longitude", "Actual unit", "As of",
           "Source", "Notes", "Show on map", "Loadout"]
_TEXT = {2: "db_name", 3: "count", 5: "lat", 6: "lon", 8: "as_of", 9: "source", 10: "notes"}


class IntelTab(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        row.addWidget(QLabel("What this side knows:"))
        self.side = IdCombo()
        self.side.currentIndexChanged.connect(lambda *_: self.refresh())
        row.addWidget(self.side)
        self.use = QCheckBox("Briefings use this picture")
        self.use.setToolTip("This side's briefing pack and enemy order of battle show these reports, not the truth. "
                            "Briefing text already saved on the Briefings page is not changed: generate it again.")
        self.use.clicked.connect(self.set_use)
        row.addWidget(self.use)
        _button(row, "Report actual units...", "Start from real units of other sides, then degrade them", self.add_real)
        _button(row, "Add false report", "Something this side believes that is not there", self.add_false)
        _button(row, "Remove", "Remove the selected reports", self.remove)
        row.addStretch()
        lay.addLayout(row)
        lay.addWidget(hint_label(
            "Anything with no report is unknown to this side. <b>Show on map</b> adds a reference point for this side "
            "only in the built scenario. It does not change what CMO's sensors and AI detect."))
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.itemChanged.connect(self._cell)
        lay.addWidget(self.table)

    @property
    def project(self):
        return self.page.project

    def _report(self, rid: str):
        return next((r for r in self.project.intel if r.id == rid), None)

    def refresh(self) -> None:
        p = self.project
        self.side.set_items([(s.name, s.id) for s in p.sides])
        sid = self.side.current_id()
        self.use.setChecked(orbat.uses_intel(p, sid))
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for row, r in enumerate(orbat.reports(p, sid)):
            self.table.insertRow(row)
            unit = p.unit(r.unit)
            values = [p.side_name(r.target), r.type, r.db_name, str(r.count), "",
                      "" if r.lat is None else f"{r.lat:g}", "" if r.lon is None else f"{r.lon:g}",
                      unit.name if unit else "(false report)", r.as_of, r.source, r.notes, ""]
            for c, v in enumerate(values):
                item = QTableWidgetItem(v)
                if c not in _TEXT:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if c == 0:
                    item.setData(_ID, r.id)
                if c == 11:
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Checked if r.mark else Qt.CheckState.Unchecked)
                self.table.setItem(row, c, item)
            db = self.page.ctx.db
            if r.type == "Aircraft" and r.dbid and db:
                names = [(0, "(not reported)")] + [(x.id, x.name) for x in db.loadouts(r.dbid)]
                self.table.setCellWidget(row, 12, self._combo(r.id, "loadout", names, r.loadout))
            self.table.setCellWidget(row, 4, self._combo(r.id, "confidence",
                                                         list(orbat.CONFIDENCE.items()), r.confidence))
            if unit is None:        # a false report: its side and type are free to choose
                for c in (0, 1):
                    self.table.item(row, c).setForeground(QBrush(Qt.GlobalColor.transparent))   # the box shows it
                self.table.setCellWidget(row, 0, self._combo(
                    r.id, "target", [(s.id, s.name) for s in p.sides if s.id != sid], r.target))
                self.table.setCellWidget(row, 1, self._combo(r.id, "type", [(t, t) for t in UNIT_TYPES], r.type))
        self.table.resizeColumnsToContents()
        for c, width in ((0, 110), (1, 120), (4, 120), (12, 260)):     # room for the drop-down boxes
            self.table.setColumnWidth(c, width)
        self.table.blockSignals(False)

    def _combo(self, rid: str, field: str, items, current: str) -> QComboBox:
        box = QComboBox()
        for value, label in items:
            box.addItem(label, value)
        box.setCurrentIndex(box.findData(current))
        box.activated.connect(lambda *_: self._set(rid, field, box.currentData()))
        return box

    def _set(self, rid: str, field: str, value) -> None:
        r = self._report(rid)
        if r is None or getattr(r, field) == value:
            return
        with self.page.edit("Edit intelligence report", "intel"):
            setattr(r, field, value)
            if field in ("db_name", "type"):        # one step, so undo cannot keep the true class's weapons
                r.dbid = self._class_id(r)
                r.loadout = 0

    def _cell(self, item: QTableWidgetItem) -> None:
        rid = self.table.item(item.row(), 0).data(_ID)
        col, text = item.column(), item.text().strip()
        if col == 11:
            self._set(rid, "mark", item.checkState() == Qt.CheckState.Checked)
            return
        field = _TEXT.get(col)
        if field is None:
            return
        value: object = text
        try:
            if field == "count":
                value = max(1, int(text))
            elif field in ("lat", "lon"):
                limit = 90 if field == "lat" else 180
                value = float(text) if text else None
                if value is not None and not -limit <= value <= limit:
                    raise ValueError
        except ValueError:
            self.page.ctx.status(f"'{text}' is not a valid {COLUMNS[col].lower()}.")
            QTimer.singleShot(0, self.refresh)      # not now: the table is still inside this item's signal
            return
        self._set(rid, field, value)

    def _class_id(self, r) -> int:
        """The database class the report names, so comparisons never use the real unit's."""
        db, name = self.page.ctx.db, r.db_name.strip().casefold()
        hits = db.search(r.type, r.db_name, include_deprecated=True) if db and name else []
        return next((e.id for e in hits if e.name.casefold() == name), 0)

    def set_use(self, on: bool):
        s = self.project.side(self.side.current_id())
        if s:
            with self.page.edit("Use intelligence picture", "intel"):
                s.use_intel = bool(on)
            if on:
                self.page.ctx.status("Briefing text already saved is unchanged: generate it again on Briefings.", 10000)

    def add_real(self):
        p, sid = self.project, self.side.current_id()
        have = {r.unit for r in orbat.reports(p, sid)}
        items = [(f"{p.side_name(u.side)}: {u.name}  ({u.db_name})", u.id)
                 for u in p.units if u.side != sid and u.id not in have]
        dlg = PickerDialog("Report actual units", items, parent=self)
        if dlg.exec() and dlg.selected_ids():
            new = [orbat.report_from_unit(p, sid, p.unit(i)) for i in dlg.selected_ids()]
            with self.page.edit("Add intelligence reports", "intel"):
                p.intel.extend(new)
            self.refresh()

    def add_false(self):
        p, sid = self.project, self.side.current_id()
        other = next((s.id for s in p.sides if s.id != sid), "")
        if sid and other:
            with self.page.edit("Add false report", "intel"):
                p.intel.append(IntelReport(observer=sid, target=other, db_name="Unidentified"))
            self.refresh()

    def remove(self):
        ids = {self.table.item(i.row(), 0).data(_ID) for i in self.table.selectionModel().selectedRows()}
        if ids:
            with self.page.edit("Remove intelligence reports", "intel"):
                self.project.intel = [r for r in self.project.intel if r.id not in ids]
            self.refresh()
