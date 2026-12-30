"""Updater hardening: checksum download errors, download size cap, optional publisher thumbprint pin (no network)."""
import hashlib
import io

import pytest

from cmo_studio import updater
from cmo_studio.updater import Signature, UpdateError, release_from_json

BASE = "https://github.com/MasonicTombomb/CMO-Scenario-Studio/releases/download/v9.1.0/"
NAME = "CMO-Scenario-Studio-9.1.0-setup.exe"


def _release(size=12):
    return release_from_json({"tag_name": "v9.1.0", "assets": [
        {"name": NAME, "size": size, "browser_download_url": BASE + NAME},
        {"name": NAME + ".sha256", "size": 90, "browser_download_url": BASE + NAME + ".sha256"}]})


class Resp(io.BytesIO):
    def __init__(self, data, length=None):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data) if length is None else length)}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake(sha_body, payload, sha_raises=None):
    def fake_open(url, timeout, accept="application/octet-stream"):
        if url.endswith(".sha256"):
            if sha_raises:
                raise sha_raises
            return Resp(sha_body)
        return Resp(payload)
    return fake_open


@pytest.mark.parametrize("body", [b"", b"   \n", b"garbage not a digest", b"abc123  " + NAME.encode()])
def test_bad_checksum_file_is_update_error(tmp_path, monkeypatch, body):
    monkeypatch.setattr(updater, "_open", _fake(body, b"x"))
    with pytest.raises(UpdateError, match="checksum"):
        updater.prepare_update(_release(), folder=tmp_path)
    assert not list(tmp_path.iterdir())


def test_failed_checksum_download_is_update_error(tmp_path, monkeypatch):
    monkeypatch.setattr(updater, "_open", _fake(b"", b"x", sha_raises=OSError("boom")))
    with pytest.raises(UpdateError, match="checksum"):
        updater.prepare_update(_release(), folder=tmp_path)


def test_download_size_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(updater, "_open", lambda url, timeout, accept="x": Resp(b"a" * 5000))
    dest = tmp_path / "f.exe"
    with pytest.raises(UpdateError, match="larger than expected"):
        updater.download("https://github.com/x", dest, max_bytes=1000)
    assert not list(tmp_path.iterdir())
    assert updater.download("https://github.com/x", dest, max_bytes=5000).read_bytes() == b"a" * 5000


def test_prepare_update_caps_at_advertised_size_plus_margin(tmp_path, monkeypatch):
    payload = b"z" * 100
    digest = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(updater, "_open", _fake(f"{digest}  {NAME}".encode(), payload))
    monkeypatch.setattr(updater, "authenticode", lambda p: Signature("NotSigned"))
    monkeypatch.setattr(updater, "DOWNLOAD_MARGIN", 10)
    with pytest.raises(UpdateError, match="larger than expected"):
        updater.prepare_update(_release(size=50), folder=tmp_path)
    assert not list(tmp_path.iterdir())
    path, _ = updater.prepare_update(_release(size=95), folder=tmp_path)
    assert path.read_bytes() == payload


def test_unknown_size_uses_absolute_cap(tmp_path, monkeypatch):
    payload = b"z" * 100
    digest = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(updater, "_open", _fake(f"{digest}  {NAME}".encode(), payload))
    monkeypatch.setattr(updater, "authenticode", lambda p: Signature("NotSigned"))
    monkeypatch.setattr(updater, "MAX_DOWNLOAD_BYTES", 50)
    with pytest.raises(UpdateError, match="larger than expected"):
        updater.prepare_update(_release(size=0), folder=tmp_path)


# ------------------------------------------------------------------ publisher pin
@pytest.fixture
def installer(tmp_path):
    f = tmp_path / NAME
    f.write_bytes(b"setup")
    return f, f"{hashlib.sha256(b'setup').hexdigest()}  {NAME}"


def test_empty_pin_changes_nothing(installer, monkeypatch):
    f, sha = installer
    assert updater.PINNED_PUBLISHER_THUMBPRINTS == ()
    monkeypatch.setattr(updater, "authenticode", lambda p: Signature("NotSigned"))
    assert updater.verify_installer(f, sha).status == "NotSigned"


def test_pin_accepts_listed_thumbprint(installer, monkeypatch):
    f, sha = installer
    monkeypatch.setattr(updater, "PINNED_PUBLISHER_THUMBPRINTS", ("AB12CD",))
    monkeypatch.setattr(updater, "authenticode", lambda p: Signature("Valid", "CN=S", "ab12cd"))
    assert updater.verify_installer(f, sha).valid


def test_pin_rejects_other_thumbprint_and_unsigned(installer, monkeypatch):
    f, sha = installer
    monkeypatch.setattr(updater, "PINNED_PUBLISHER_THUMBPRINTS", ("AB12CD",))
    monkeypatch.setattr(updater, "authenticode", lambda p: Signature("Valid", "CN=S", "FFFF"))
    with pytest.raises(UpdateError, match="pinned"):
        updater.verify_installer(f, sha)
    monkeypatch.setattr(updater, "authenticode", lambda p: Signature("NotSigned"))
    with pytest.raises(UpdateError, match="not signed"):
        updater.verify_installer(f, sha)
    monkeypatch.setattr(updater, "authenticode", lambda p: Signature("HashMismatch", "CN=S", "AB12CD"))
    with pytest.raises(UpdateError):
        updater.verify_installer(f, sha)
