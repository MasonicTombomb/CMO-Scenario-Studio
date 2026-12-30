"""Durable atomic file writes (Qt-free)."""
from __future__ import annotations

import os
import time
from pathlib import Path

REPLACE_ATTEMPTS = 5
REPLACE_DELAY = 0.1


def atomic_write_text(path: str | Path, text: str, encoding: str = "utf-8") -> None:
    """Write text to path via a same-folder temp file: flush, fsync, os.replace.

    The temp name keeps the full file name ('x.json' -> '.x.json.<pid>.tmp') so
    files differing only by extension never share one.  os.replace is retried
    on PermissionError (antivirus / OneDrive locks).  The temp file is always
    removed on failure and the original error re-raised; the target is then
    untouched.  Newline translation is the platform default, as with
    Path.write_text.
    """
    path = Path(path)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding=encoding) as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(REPLACE_ATTEMPTS):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if attempt == REPLACE_ATTEMPTS - 1:
                    raise
                time.sleep(REPLACE_DELAY * (attempt + 1))
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            pass
