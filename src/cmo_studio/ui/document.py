"""The open project plus undo/redo, dirty state and the shared selection.

Every edit goes through :meth:`ProjectDocument.modify`, which snapshots the
project first (so it can be undone) and emits :attr:`changed` afterwards.
Editors keep object *ids*, never object references, because undo replaces the
whole project.
"""

from __future__ import annotations

import copy
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional

from PyQt6.QtCore import QObject, pyqtSignal

from ..model.project import FORMAT_VERSION, PROJECT_SUFFIX, Project

AUTOSAVE_SUFFIX = ".autosave"
UNTITLED_DIRNAME = "untitled_autosave"
UNTITLED_FILE = "untitled" + PROJECT_SUFFIX + AUTOSAVE_SUFFIX
CLEAN_EXIT_MARKER = "clean_exit"


# ------------------------------------------------------------------ autosave decisions (no Qt widgets, testable)
def autosave_path(path: str | Path) -> Path:
    """The ``.autosave`` sibling of a project file."""
    return Path(path).with_suffix(PROJECT_SUFFIX + AUTOSAVE_SUFFIX)


def newer_autosave(path: str | Path) -> Optional[Path]:
    """The sibling autosave if it exists and is newer than the project file (or the project file is gone)."""
    a = autosave_path(path)
    try:
        if not a.is_file():
            return None
        if not Path(path).is_file():
            return a
        return a if a.stat().st_mtime > Path(path).stat().st_mtime else None
    except OSError:
        return None


def file_stamp(path: str | Path) -> Optional[tuple[int, int]]:
    """(mtime_ns, size) of a file, or None if it is missing. Identifies "the autosave this window wrote"."""
    try:
        st = Path(path).stat()
        return st.st_mtime_ns, st.st_size
    except OSError:
        return None


def remove_file(path: Optional[str | Path]) -> None:
    """Delete a file, ignoring a missing file or a permission problem."""
    try:
        if path:
            Path(path).unlink(missing_ok=True)
    except OSError:
        pass


def untitled_dir(base: str | Path) -> Path:
    """Where autosaves of never-saved projects live, under the app data/cache folder ``base``."""
    return Path(base) / UNTITLED_DIRNAME


def untitled_autosave_path(base: str | Path) -> Path:
    return untitled_dir(base) / UNTITLED_FILE


def mark_clean_exit(base: str | Path) -> None:
    """Record a clean exit: remove the untitled autosave and stamp the marker."""
    remove_file(untitled_autosave_path(base))
    try:
        d = untitled_dir(base)
        d.mkdir(parents=True, exist_ok=True)
        (d / CLEAN_EXIT_MARKER).write_text(str(time.time()), encoding="utf-8")
    except OSError:
        pass


def recoverable_untitled(base: str | Path) -> Optional[Path]:
    """The untitled autosave, if it exists and is newer than the last clean exit."""
    a = untitled_autosave_path(base)
    try:
        if not a.is_file():
            return None
        m = untitled_dir(base) / CLEAN_EXIT_MARKER
        if m.is_file() and m.stat().st_mtime >= a.stat().st_mtime:
            return None
        return a
    except OSError:
        return None

MAX_UNDO = 200
MERGE_SECONDS = 1.5


class ProjectDocument(QObject):
    #: (kind, source) - kind is a hint like 'units', 'zones', 'meta'; source is the editor that made the change
    changed = pyqtSignal(str, object)
    #: the whole project was replaced (open, new, undo, redo)
    reset = pyqtSignal()
    #: an object id was selected somewhere (map, list, issue); '' clears
    selected = pyqtSignal(str, object)
    dirtyChanged = pyqtSignal(bool)
    pathChanged = pyqtSignal(str)

    def __init__(self, project: Optional[Project] = None, parent=None):
        super().__init__(parent)
        self.project = project or Project()
        self.path: Optional[Path] = None
        self._dirty = False
        self._undo: list[tuple[str, dict]] = []
        self._redo: list[tuple[str, dict]] = []
        self._merge_key: Optional[str] = None
        self._merge_time = 0.0
        self._depth = 0
        self.selection = ""

    # ------------------------------------------------------------------ state
    @property
    def dirty(self) -> bool:
        return self._dirty

    def set_dirty(self, value: bool) -> None:
        if value != self._dirty:
            self._dirty = value
            self.dirtyChanged.emit(value)

    def load(self, project: Project, path: Optional[Path] = None) -> None:
        self.project = project
        self.path = Path(path) if path else None
        self._undo.clear()
        self._redo.clear()
        self._merge_key = None
        self.selection = ""
        self.set_dirty(False)
        self.pathChanged.emit(str(self.path or ""))
        self.reset.emit()

    def save(self, path: Optional[Path] = None) -> Path:
        path = Path(path or self.path)
        proj = self.project
        old_newer, old_version = proj.loaded_from_newer_version, proj.version
        if old_newer and (self.path is None or path.resolve() != Path(self.path).resolve()):
            # Written somewhere new: it becomes a normal file, but only if the write succeeds.
            proj.loaded_from_newer_version = 0
            proj.version = FORMAT_VERSION
        try:
            proj.save(path)
        except BaseException:
            proj.loaded_from_newer_version = old_newer
            proj.version = old_version
            raise
        self.path = path
        self.set_dirty(False)
        self.pathChanged.emit(str(path))
        return path

    # ------------------------------------------------------------------ editing
    @contextmanager
    def modify(self, label: str, kind: str = "", source: Any = None, merge: Optional[str] = None):
        """Snapshot, let the caller edit ``self.project``, then announce the change.

        ``merge``: edits with the same key within 1.5 s share one undo step (typing in a field).
        """
        outer = self._depth == 0
        if outer:
            now = time.monotonic()
            if not (merge and merge == self._merge_key and now - self._merge_time < MERGE_SECONDS):
                self._undo.append((label, copy.deepcopy(self.project.to_dict())))
                del self._undo[:-MAX_UNDO]
                self._redo.clear()
            self._merge_key, self._merge_time = merge, now
        self._depth += 1
        try:
            yield self.project
        finally:
            self._depth -= 1
        if outer:
            self.set_dirty(True)
            self.changed.emit(kind, source)

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo_label(self) -> str:
        return self._undo[-1][0] if self._undo else ""

    def redo_label(self) -> str:
        return self._redo[-1][0] if self._redo else ""

    def undo(self) -> None:
        if not self._undo:
            return
        label, snap = self._undo.pop()
        self._redo.append((label, self.project.to_dict()))
        self._restore(snap)

    def redo(self) -> None:
        if not self._redo:
            return
        label, snap = self._redo.pop()
        self._undo.append((label, self.project.to_dict()))
        self._restore(snap)

    def _restore(self, snap: dict) -> None:
        newer = self.project.loaded_from_newer_version
        self.project = Project.from_dict(snap)
        if newer:   # an undo must not hide that the file came from a newer Studio
            self.project.loaded_from_newer_version = newer
            self.project.version = newer
        elif self.project.loaded_from_newer_version:
            self.project.loaded_from_newer_version = 0
            self.project.version = FORMAT_VERSION
        self._merge_key = None
        self.set_dirty(True)
        self.reset.emit()

    # ------------------------------------------------------------------ selection
    def select(self, oid: str, source: Any = None) -> None:
        self.selection = oid or ""
        self.selected.emit(self.selection, source)
