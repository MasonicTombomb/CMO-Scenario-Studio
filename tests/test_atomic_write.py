"""Durable atomic text writes (model/fileio.py)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from cmo_studio.model import fileio
from cmo_studio.model.callsigns import Library, default_library
from cmo_studio.model.project import Project
from cmo_studio.model.templates import TemplateLibrary


def test_content_written(tmp_path):
    p = tmp_path / "x.json"
    fileio.atomic_write_text(p, "hello\nworld")
    assert p.read_bytes() == Path(str(p)).read_bytes()
    assert p.read_text(encoding="utf-8") == "hello\nworld"
    assert list(tmp_path.iterdir()) == [p]


def test_temp_removed_and_original_kept_on_failure(tmp_path, monkeypatch):
    p = tmp_path / "x.json"
    p.write_text("old", encoding="utf-8")

    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(fileio.os, "replace", boom)
    with pytest.raises(OSError, match="disk full"):
        fileio.atomic_write_text(p, "new")
    assert p.read_text(encoding="utf-8") == "old"
    assert [q.name for q in tmp_path.iterdir()] == ["x.json"]


def test_temp_removed_when_fsync_fails(tmp_path, monkeypatch):
    p = tmp_path / "x.json"

    def boom(fd):
        raise OSError("fsync")

    monkeypatch.setattr(fileio.os, "fsync", boom)
    with pytest.raises(OSError, match="fsync"):
        fileio.atomic_write_text(p, "new")
    assert list(tmp_path.iterdir()) == []


def test_extension_only_difference_no_collision(tmp_path, monkeypatch):
    seen = []
    real = fileio.os.replace

    def spy(src, dst):
        seen.append(Path(src).name)
        real(src, dst)

    monkeypatch.setattr(fileio.os, "replace", spy)
    fileio.atomic_write_text(tmp_path / "x.json", "a")
    fileio.atomic_write_text(tmp_path / "x.csv", "b")
    assert len(set(seen)) == 2
    assert (tmp_path / "x.json").read_text() == "a"
    assert (tmp_path / "x.csv").read_text() == "b"


def test_replace_retries_after_permission_error(tmp_path, monkeypatch):
    real = fileio.os.replace
    calls = []

    def flaky(src, dst):
        calls.append(1)
        if len(calls) == 1:
            raise PermissionError("locked")
        real(src, dst)

    monkeypatch.setattr(fileio.os, "replace", flaky)
    monkeypatch.setattr(fileio.time, "sleep", lambda s: None)
    p = tmp_path / "a.json"
    fileio.atomic_write_text(p, "ok")
    assert len(calls) == 2
    assert p.read_text() == "ok"


def test_replace_gives_up_after_n(tmp_path, monkeypatch):
    calls = []

    def locked(src, dst):
        calls.append(1)
        raise PermissionError("locked")

    monkeypatch.setattr(fileio.os, "replace", locked)
    monkeypatch.setattr(fileio.time, "sleep", lambda s: None)
    with pytest.raises(PermissionError):
        fileio.atomic_write_text(tmp_path / "a.json", "ok")
    assert len(calls) == fileio.REPLACE_ATTEMPTS
    assert list(tmp_path.iterdir()) == []


def test_project_bytes_identical_to_old_writer(tmp_path):
    proj = Project()
    new = tmp_path / "new.cmoproj"
    old = tmp_path / "old.cmoproj"
    proj.save(new)
    old.write_text(proj.to_json(), encoding="utf-8")  # the pre-1.11.3 writer
    assert new.read_bytes() == old.read_bytes()
    assert not any(q.name.endswith(".tmp") for q in tmp_path.iterdir())


@pytest.mark.parametrize("cls", [Library, TemplateLibrary])
def test_library_bytes_identical_to_old_writer(tmp_path, cls):
    lib = default_library() if cls is Library else cls([])
    new = tmp_path / "n" / "lib.json"
    lib.save(new)
    old = tmp_path / "old.json"
    old.write_text(json.dumps(lib.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    assert new.read_bytes() == old.read_bytes()
    assert os.listdir(new.parent) == ["lib.json"]
