"""Exercise only the Luau mix controller with a mock machine. Requires lupa.

Tests demand values, not audio samples. No game, speakers or network required.
"""
from math import exp, isclose, isfinite
from pathlib import Path
from importlib import import_module
from typing import Callable

# Lupa exposes the selected VM dynamically. Its generic stub doesn't declare
# register_eval/register_builtins nor the function returned by a Lua chunk.
LuaRuntime = import_module('lupa.lua51').LuaRuntime


SCRIPT = Path(__file__).resolve().parents[1] / 'dq_g350d_45' / 'engine_load.luau'


def fixture():
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    # The script is intentionally a Lua 5.1-compatible subset of Luau.
    sandbox = lua.execute('''
        local state = {on=true, held=false, copy=false, pedal=0, pull=0, rpm=680, speed=0, writes=0}
        local function read(key) return function() return state[key] end end
        local api = {
            running=read('on'), stream_held=read('held'), is_copy=read('copy'),
            throttle=read('pedal'), drive_load=read('pull'), rpm=read('rpm'),
            forward_speed=read('speed'), voice=function(id)
                assert(id=='six')
                return {load=function(self,level)
                    assert(level >= 0 and level <= 1)
                    state.level=level; state.writes=state.writes+1
                end}
            end
        }
        local env = {machine=api, math=math}
        return function(code)
            setfenv(assert(loadstring(code)),env)()
            return function(dt,values)
                for k,v in pairs(values) do state[k]=v end
                state.writes=0
                env.render(dt)
                assert(state.writes==1)
                return state.level
            end
        end
    ''')
    step: Callable[[float, object], float] = sandbox(SCRIPT.read_text(encoding='utf8'))

    def run(dt, **vals):
        y = step(dt, lua.table_from(vals))
        assert isfinite(y) and 0 <= y <= 1
        return y
    return run


def check():
    for fps in (15, 30, 60, 120, 240):
        tick = fixture()
        dt = 1 / fps
        assert tick(dt) == 0
        levels = [tick(dt, rpm=1850, speed=4, pedal=.86, pull=.91) for _ in range(fps)]
        assert all(a < b for a, b in zip(levels, levels[1:]))
        assert isclose(levels[-1], .93*.91*(1-exp(-1/.105)), abs_tol=1e-7)
        assert tick(0, pedal=0, pull=0) == levels[-1]
        assert tick(-1) == levels[-1]
        coast = [tick(dt, rpm=1650, speed=8, pedal=0, pull=.4) for _ in range(fps)]
        assert all(a > b for a,b in zip(coast,coast[1:])) and 0.1 < coast[-1] < .19
        assert tick(dt, held=True) == 0
        assert tick(dt, held=False, on=False, rpm=1950, pedal=1, pull=1) == 0
        assert 0 < tick(dt, on=True) < .5
        assert tick(dt, on=False) == 0
        assert tick(.25, on=True, copy=True, pedal=1, pull=.02) <= .08
        print(f'PASS {fps:3d} fps: pull {levels[-1]:.4f}, coast {coast[-1]:.4f}, pause, reset, remote')
    fwd, rev = fixture(), fixture()
    for _ in range(75):
        assert fwd(1/60, speed=6, pedal=.8, pull=.33) == rev(1/60, speed=-6, pedal=-.8, pull=.33)
    light, tow = fixture(), fixture()
    assert tow(.1, pedal=.55, pull=.94) > light(.1, pedal=.55, pull=.20)
    for x in (float('nan'), float('inf'), -10.0, 200.0):
        fwd(x, rpm=x, speed=x, pedal=x, pull=x)
    print('PASS reverse symmetry, HQ load response and bounded output for bad inputs')


if __name__ == '__main__':
    check()
