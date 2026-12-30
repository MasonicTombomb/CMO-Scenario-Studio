"""1.11.2: long-bracket strings ending in ']' and apostrophes/backslashes in folder names and titles."""
import re

import pytest

from cmo_studio.export import Exporter
from cmo_studio.export.lua_writer import lua_comment_safe, lua_long_str, lua_sq

LONG_CASES = [
    "", "abc", "abc]", "abc]=", "abc]==", "a]]b", "a]=]b", "a]]", "a]=]", "a]==]", "]", "]]", "]=]]",
    "line1\nline2\n", "x\ny]", "caf\u00e9 \u2192 ]", "[[x]]]", "a]=\n", "]=]=",
]


@pytest.mark.parametrize("s", LONG_CASES)
def test_long_str_pure(s):
    lit = lua_long_str(s)
    eq = lit[1:lit.index("[", 1)]
    close = "]" + eq + "]"
    body = lit[len(eq) + 3:]            # after '[' eq '[' and the newline
    assert lit.startswith("[" + eq + "[\n")
    assert body == s + close
    assert body.find(close) == len(body) - len(close)   # the first closer found is the real one


def test_long_str_unchanged_for_valid_inputs():
    assert lua_long_str("abc") == "[[\nabc]]"
    assert lua_long_str("a]]b") == "[=[\na]]b]=]"
    assert lua_long_str("a]=]b") == "[[\na]=]b]]"
    assert lua_long_str("a]]") == "[=[\na]]]=]"
    assert lua_long_str("abc]") == "[=[\nabc]]=]"


@pytest.mark.parametrize("s", LONG_CASES)
def test_long_str_round_trips_in_lua(s, lua_dll):
    from cmo_studio.tools.lua_engine import LuaState
    with LuaState(lua_dll) as L:
        assert L.run(f"x = {lua_long_str(s)}", "t") is None
        assert L.get_string("x") == s


def test_lua_sq_and_comment_safe():
    assert lua_sq("/Plain Name/") == "/Plain Name/"
    assert lua_sq("/O'Brien's/") == "/O\\'Brien\\'s/"
    assert lua_sq("C:\\a\\b") == "C:\\\\a\\\\b"
    assert lua_comment_safe("A ]] B") == "A ] ] B"
    assert lua_comment_safe("Plain") == "Plain"
    # runs of three or more ']' must not leave a ']]' behind (a naive one-pass replace leaves one behind)
    for t in ("]]]", "]]]]", "Op [A]]]", "a]]]]]b", "]] ]]"):
        assert "]]" not in lua_comment_safe(t), t


def _tricky(sample):
    sample.meta.title = "O'Brien's Sortie ]] \\x"
    sample.meta.folder_name = "O'Brien's Sortie"
    return sample


def test_exported_files_with_apostrophe_are_valid_lua(sample, lua_dll):
    from cmo_studio.tools.lua_engine import check_syntax
    files = Exporter(_tricky(sample)).build_files()
    lua = {k: v for k, v in files.items() if k.endswith(".lua")}
    assert lua
    assert check_syntax(lua_dll, lua) == {}


@pytest.mark.parametrize("path", ["/O'Brien's Sortie/", "C:\\Users\\X\\Scenarios\\Foo\\", "/Plain Name/"])
def test_boot_line_evaluates_to_path(sample, lua_dll, path):
    from cmo_studio.tools.lua_engine import LuaState
    builder = Exporter(sample).build_scenario_lua().replace("\r\n", "\n")
    helper = re.search(r"local SQ_ESC.*?\nend\n", builder, re.S).group(0)
    line = next(ln for ln in builder.splitlines() if ln.startswith("local BOOT"))
    src = f"local D = {{CFG = {{PATH = {lua_long_str(path)}}}}}\n{helper}{line}\nBOOT_TEXT = BOOT\n"
    with LuaState(lua_dll) as L:
        assert L.run(src, "boot") is None
        script = L.get_string("BOOT_TEXT")
        # the generated event script must itself compile and call RunScript with the real path
        assert L.run("function ScenEdit_RunScript(p) GOT = p end\nSTUDIO_LUAINIT_LOADED = nil\n" + script,
                     "ev") is None
        assert L.get_string("GOT") == path + "LuaInit.lua"


def test_ordinary_names_unchanged(sample):
    ex = Exporter(sample)
    assert ex.sqfolder == ex.folder
    txt = ex.build_files()[f"{ex.lua_dir}/Build_Scenario.lua"]
    assert f"ScenEdit_RunScript('/{ex.folder}/Build_Scenario.lua')" in txt


def test_pure_python_text_escaped(sample):
    ex = Exporter(_tricky(sample))
    txt = ex.build_files()[f"{ex.lua_dir}/Build_Scenario.lua"]
    assert "ScenEdit_RunScript('/O\\'Brien\\'s Sortie/Build_Scenario.lua')" in txt
    assert "]]" not in txt.split("============================================================================]]")[0][4:]
