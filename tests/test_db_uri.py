"""The read-only SQLite URI must survive folder names containing '#', '%' or '?'."""
import os
import sqlite3
from pathlib import PurePosixPath, PureWindowsPath

import pytest

from cmo_studio.db.database import readonly_uri

# Windows cannot create a folder with "?" in its name, so the real-file tests drop it there.
ODD = "x#y%z" if os.name == "nt" else "x#y%z?w"
URI_ODD = "x#y%z?w"


def test_uri_plain_path_unchanged():
    assert readonly_uri(PurePosixPath("/a/b/DB3K_519.db3")) == "file:/a/b/DB3K_519.db3?mode=ro"


def test_uri_windows_drive_path_unchanged():
    assert readonly_uri(PureWindowsPath("C:/Games/CMO/DB/DB3K_519.db3")) == \
        "file:C:/Games/CMO/DB/DB3K_519.db3?mode=ro"


def test_uri_escapes_reserved_characters():
    uri = readonly_uri(PurePosixPath(f"/a/{URI_ODD}/d.db3"))
    assert uri.endswith("?mode=ro") and uri.count("?") == 1 and "#" not in uri
    assert "x%23y%25z%3Fw" in uri


def test_odd_folder_opens_read_only_without_stray_files(tmp_path):
    folder = tmp_path / ODD
    folder.mkdir()
    db = folder / "t.db3"
    c = sqlite3.connect(db)
    c.execute("create table DataAircraft (ID integer)")
    c.commit()
    c.close()
    before = {p.name for p in tmp_path.iterdir()}

    ro = sqlite3.connect(readonly_uri(db), uri=True)
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        ro.execute("insert into DataAircraft values (1)")
    ro.close()
    assert {p.name for p in tmp_path.iterdir()} == before
    assert "x" not in {p.name for p in tmp_path.iterdir()}


def test_database_class_uses_it(tmp_path):
    from cmo_studio.db import Database
    folder = tmp_path / ODD
    folder.mkdir()
    db = folder / "t.db3"
    c = sqlite3.connect(db)
    c.execute("create table DataAircraft (ID integer)")
    c.commit()
    c.close()
    d = Database(db)
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        d.conn.execute("insert into DataAircraft values (1)")
    d.close()
    assert {p.name for p in tmp_path.iterdir()} == {ODD}
