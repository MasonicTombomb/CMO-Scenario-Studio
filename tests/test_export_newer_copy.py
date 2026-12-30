"""Exporting a project from a newer Studio must not mislabel the copy."""
import json

from cmo_studio.export.exporter import Exporter
from cmo_studio.model.project import FORMAT_VERSION, Project


def _newer(sample):
    d = sample.to_dict()
    d["version"] = FORMAT_VERSION + 1
    d["future_field"] = {"x": 1}
    return Project.from_dict(d)


def _copy(root, p):
    return json.loads((root / "Lua" / p.meta.folder() / "project.cmoproj").read_text(encoding="utf-8"))


def test_normal_export_unchanged(sample, tmp_path):
    res = Exporter(sample).write(tmp_path)
    assert res.warnings == []
    assert _copy(tmp_path, sample)["version"] == FORMAT_VERSION
    assert Exporter(sample).build_files()[f"Lua/{sample.meta.folder()}/project.cmoproj"] == sample.to_json() + "\n"


def test_newer_project_copy_stamped_current_and_warns(sample, tmp_path):
    p = _newer(sample)
    res = Exporter(p).write(tmp_path)
    assert _copy(tmp_path, p)["version"] == FORMAT_VERSION
    assert any("keep the original project file" in w for w in res.warnings)
    assert p.version == FORMAT_VERSION + 1
    assert p.loaded_from_newer_version == FORMAT_VERSION + 1


def test_newer_project_zip_copy_stamped_current(sample, tmp_path):
    import zipfile
    p = _newer(sample)
    z = Exporter(p).write_zip(tmp_path / "x.zip")
    with zipfile.ZipFile(z) as zf:
        name = [n for n in zf.namelist() if n.endswith("project.cmoproj")][0]
        assert json.loads(zf.read(name))["version"] == FORMAT_VERSION
    assert p.version == FORMAT_VERSION + 1
