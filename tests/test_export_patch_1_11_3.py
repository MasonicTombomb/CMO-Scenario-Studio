"""1.11.3 export fixes: EXP-4 (trailing Lua comment in a condition) and EXP-9 (StudioSpawn retry)."""
from importlib import resources

from cmo_studio.export.compiler import compile_event, condition_lua
from cmo_studio.model.project import Action, Condition, Event, Project, Trigger
from cmo_studio.tools.lua_engine import LuaState


def _lua_file(name):
    return resources.files("cmo_studio.export").joinpath("lua", name).read_text(encoding="utf-8")


# ---------------------------------------------------------------- EXP-4
def test_expression_wrapped_with_newlines():
    p = Project()
    out = condition_lua(p, Condition("LuaExpression", {"Expression": "x > 1 -- note"}))
    assert out == "(\nx > 1 -- note\n)"
    assert condition_lua(p, Condition("LuaExpression", {})) == "(\ntrue\n)"


def test_event_script_keeps_closing_paren_on_own_line():
    p = Project()
    ev = Event(name="E", triggers=[Trigger("StudioAfterDelay", {"Minutes": 0})],
               conditions=[Condition("LuaExpression", {"Expression": "x > 1 -- note"})],
               actions=[Action("LuaScript", {"Code": "y = 1"})])
    script = compile_event(p, ev)["script"]
    assert "x > 1 -- note\n)" in script
    assert "-- note))" not in script


def test_comment_expression_runs_in_real_engine(lua_dll):
    p = Project()
    ev = Event(name="E", triggers=[Trigger("StudioAfterDelay", {"Minutes": 0})],
               conditions=[Condition("LuaExpression", {"Expression": "x > 1 -- note"})],
               actions=[Action("LuaScript", {"Code": "hit = true"})])
    script = compile_event(p, ev)["script"]
    with LuaState(lua_dll) as L:
        L.run("StudioFlag = function() return false end StudioSetFlag = function() end ScenEdit_CurrentTime = function() return 9e15 end", "pre")
        # wrap in a function: the script uses top-level 'return'
        assert L.run("x = 5\nlocal function f()\n" + script + "\nend\nf()\nOK1 = hit and 'yes' or 'no'", "t") is None
        assert L.get_string("OK1") == "yes"
        assert L.run("hit = nil x = 0\nlocal function f()\n" + script + "\nend\nf()\nOK2 = hit and 'yes' or 'no'",
                     "t") is None
        assert L.get_string("OK2") == "no"


# ---------------------------------------------------------------- EXP-9
def _harness(lua_dll, setup, body):
    """Load mock + runtime, run `setup` then `body`; return what the script printed."""
    with LuaState(lua_dll) as L:
        pre = ("MOCK_START = 1893456000\nSTUDIO_OUT = {}\n"
               "print = function(...) STUDIO_OUT[#STUDIO_OUT+1] = table.concat({...}, ' ') end\n")
        assert L.run(pre + _lua_file("Studio_Mock.lua"), "mock") is None
        assert L.run(_lua_file("Studio_Runtime.lua"), "runtime") is None
        err = L.run(setup + "\n" + body + "\nRESULT = table.concat(STUDIO_OUT, '\\n')", "t")
        assert err is None, err
        return L.get_string("RESULT")


SETUP = """
ScenEdit_AddSide({ name = 'Blue' })
STUDIO.RESERVES = { r1 = { side = 'Blue', type = 'Facility', dbid = 1, name = 'Reinf', count = 2, lat = 1, lon = 1 } }
CALLS = 0
FAIL_UNTIL = 0
local real = ScenEdit_AddUnit
function ScenEdit_AddUnit(s)
  CALLS = CALLS + 1
  if CALLS <= FAIL_UNTIL then error('boom') end
  return real(s)
end
"""


def test_spawn_that_adds_units_is_not_repeated(lua_dll):
    out = _harness(lua_dll, SETUP, "local a = StudioSpawn('r1'); local b = StudioSpawn('r1')\n"
                   "print('N', #a, #b, CALLS)")
    assert "N 2 0 2" in out


def test_failed_spawn_is_retried_then_succeeds(lua_dll):
    out = _harness(lua_dll, SETUP, "FAIL_UNTIL = 2\n"       # first attempt (2 units) fails entirely
                   "local a = StudioSpawn('r1'); local b = StudioSpawn('r1'); local c = StudioSpawn('r1')\n"
                   "print('N', #a, #b, #c, CALLS)")
    assert "N 0 2 0 4" in out


def test_permanently_failing_spawn_gives_up_with_one_warning(lua_dll):
    out = _harness(lua_dll, SETUP, "FAIL_UNTIL = 1000\n"
                   "for i = 1, 20 do StudioSpawn('r1') end\nprint('CALLS', CALLS)")
    assert out.count("Giving up") == 1
    calls = int(out.split("CALLS ")[1].split()[0])
    assert calls <= 2 * 5       # bounded attempts, nowhere near 20 x 2
