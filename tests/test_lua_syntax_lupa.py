"""Lua validity checks that need no CMO: lupa bundles Lua 5.4 (the version CMO uses).

Syntax only: the build scripts call CMO APIs, so they are compiled with load(), never run.
"""
from pathlib import Path

import pytest

lupa_lua54 = pytest.importorskip("lupa.lua54")

from cmo_studio.export import Exporter
from cmo_studio.export.lua_writer import lua_comment_safe, lua_long_str, lua_sq
from cmo_studio.model.project import Project

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = sorted((ROOT / "tests" / "fixtures").glob("*.cmoproj")) + [ROOT / "examples" / "Baltic Sentinel.cmoproj"]

LITERAL_CASES = [
    "", "abc", "abc]", "abc]=", "abc]==", "a]]b", "a]=]b", "a]]", "a]=]", "a]==]", "]", "]]", "]]]", "]=]]",
    "line1\nline2\n", "x\ny]", "caf\u00e9 \u2192 ]", "[[x]]]", "a]=\n", "]=]=", "it's", "O'Brien's ]]]",
    "back\\slash", "C:\\a\\b\\", "\\'", "tab\there", "\u00e9\u4e2d\u6587 ]=",
]


def _lua():
    return lupa_lua54.LuaRuntime(unpack_returned_tuples=True)


def _syntax_errors(files):
    check = _lua().eval("function(s, n) local f, e = load(s, n) return e end")
    return {name: err for name, src in files.items() if (err := check(src, "=" + name)) is not None}


def test_checker_detects_bad_syntax():
    assert _syntax_errors({"ok.lua": "x = 1", "bad.lua": "x = = 1"}).keys() == {"bad.lua"}


@pytest.mark.parametrize("path", PROJECTS, ids=lambda p: p.name)
def test_exported_lua_is_valid(path):
    files = Exporter(Project.load(path)).build_files()
    lua = {k: v for k, v in files.items() if k.endswith(".lua")}
    assert lua
    assert _syntax_errors(lua) == {}


@pytest.mark.parametrize("s", LITERAL_CASES)
def test_lua_long_str_round_trip(s):
    assert _lua().eval(lua_long_str(s)) == s


@pytest.mark.parametrize("s", LITERAL_CASES)
def test_lua_sq_round_trip(s):
    assert _lua().eval("'" + lua_sq(s) + "'") == s


@pytest.mark.parametrize("s", LITERAL_CASES)
def test_lua_comment_safe_keeps_comment_closed(s):
    # a long-bracket comment containing the text must not end early: the next statement must still run
    src = "--[[ " + lua_comment_safe(s) + " ]] return 7"
    assert _syntax_errors({"c": src}) == {}
    assert _lua().execute(src) == 7


def _lua_files(project):
    return {k: v for k, v in Exporter(project).build_files().items() if k.endswith(".lua")}


def test_apostrophe_and_bracket_title_exports_valid_lua(sample):
    sample.meta.title = "O'Brien's ]]] Sortie \\x ]=]"
    sample.meta.folder_name = "O'Brien's Sortie"
    lua = _lua_files(sample)
    assert lua
    assert _syntax_errors(lua) == {}


@pytest.mark.xfail(strict=True, reason="exporter.py puts sqfolder into --[[ header comments unsanitised "
                                       "(lines ~123/139/176/224/234); a folder name containing ']]' breaks the file")
def test_bracket_folder_name_exports_valid_lua(sample):
    sample.meta.folder_name = "O'Brien's ]]] Sortie"
    assert _syntax_errors(_lua_files(sample)) == {}
