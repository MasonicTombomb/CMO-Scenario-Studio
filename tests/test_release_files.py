"""Guards on the CI / release files: pinned actions, pinned build requirements, parseable workflows. No network."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)", re.M)
PIN = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def test_workflows_exist():
    assert {w.name for w in WORKFLOWS} >= {"ci.yml", "release.yml"}


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_every_action_pinned_to_a_full_sha(wf):
    refs = USES.findall(wf.read_text(encoding="utf-8"))
    assert refs, "no 'uses:' found"
    for ref in refs:
        if ref.startswith("./"):
            continue
        assert PIN.match(ref), f"{wf.name}: {ref} is not pinned to a 40-hex commit SHA"


def test_build_requirements_are_exact_pins():
    p = ROOT / "requirements-build.txt"
    assert p.is_file()
    names = []
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("--hash=") or s.startswith("--"):
            continue
        s = s.removesuffix("\\").strip()  # hashed pins continue on the next line
        m = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][\w.!+-]*)", s)
        assert m, f"not a name==version pin: {line!r}"
        names.append(m.group(1).lower().replace("_", "-"))
    for need in ("pyqt6", "pyqt6-qt6", "pyqt6-sip", "pyinstaller", "pytest", "markdown"):
        assert need in names, f"{need} missing from requirements-build.txt"
    assert not any(n.startswith("cmo") for n in names), "the project itself must not be pinned"


def test_release_installs_from_build_requirements():
    t = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "requirements-build.txt" in t


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_workflows_parse_as_yaml(wf):
    yaml = pytest.importorskip("yaml")
    doc = yaml.safe_load(wf.read_text(encoding="utf-8"))
    assert "jobs" in doc and (True in doc or "on" in doc)


def test_release_permissions_least_privilege():
    yaml = pytest.importorskip("yaml")
    doc = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
    assert doc["permissions"] == {"contents": "read"}
    assert doc["jobs"]["build"]["permissions"]["contents"] == "write"
