"""Exercise the Luau render controller (engine_load.luau) with mock machines.

Requires lupa (lupa.lua51). Tests diesel demand response (including HQ towing
and wading), replicated opening panels (hood/doors/tool_box via smoothstep),
engine-off / coop / stream_held behaviour and bad-input resilience.
No game, speakers or network required.
"""
from importlib import import_module
from math import exp, isclose, isfinite
from pathlib import Path
from typing import Callable

# Lupa exposes the selected VM dynamically. Its generic stub doesn't declare
# register_eval/register_builtins nor the function returned by a Lua chunk.
LuaRuntime = import_module('lupa.lua51').LuaRuntime

SCRIPT = Path(__file__).resolve().parents[1] / 'dq_g350d_45' / 'engine_load.luau'


def smoothstep(p: float) -> float:
    p = min(1.0, max(0.0, p))
    return p * p * (3.0 - 2.0 * p)


def fixture(with_doors=False, crane_variant=False, with_extras=True):
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    # The script is intentionally a Lua 5.1-compatible subset of Luau.
    sandbox = lua.execute('''
        return function(with_doors, crane_variant, with_extras)
            local state = {
                on=true, held=false, copy=false,
                pedal=0, pull=0, rpm=680, speed=0,
                towing=false, pin_load=0, wet=0,
                hood_pos=0, door_l_pos=0, door_r_pos=0, door_rear_pos=0,
                writes=0, door_writes=0, level=0
            }
            local poses = {}
            local function read(key)
                return function(...)
                    assert(select('#', ...) == 0, key .. ' takes 0 args')
                    return state[key]
                end
            end
            local api = {
                running=read('on'), stream_held=read('held'), is_copy=read('copy'),
                throttle=read('pedal'), drive_load=read('pull'), rpm=read('rpm'),
                forward_speed=read('speed'),
                voice=function(id)
                    assert(id == 'six')
                    return {
                        load=function(self, level)
                            assert(level == level and level >= 0 and level <= 1, 'bad voice load')
                            state.level = level
                            state.writes = state.writes + 1
                        end
                    }
                end
            }
            if with_extras then
                api.towing = read('towing')
                api.pin_load = read('pin_load')
                api.wet = read('wet')
            end
            if with_doors then
                local valid_values = {
                    hood_pos=true, door_l_pos=true, door_r_pos=true, door_rear_pos=true
                }
                local valid_parts = {
                    hood=true, door_fl=true, door_fr=true,
                    door_rear=(not crane_variant),
                    tool_box=crane_variant
                }
                api.value = function(...)
                    assert(select('#', ...) == 1, 'value takes 1 arg')
                    local name = ...
                    if not valid_values[name] then
                        error('names no [[value]]: ' .. tostring(name))
                    end
                    return {
                        get=function(...) assert(select('#', ...) == 1); return state[name] end
                    }
                end
                api.part = function(...)
                    assert(select('#', ...) == 1, 'part takes 1 arg')
                    local name = ...
                    if not valid_parts[name] then
                        error('names no part: ' .. tostring(name))
                    end
                    return {
                        turn=function(...)
                            assert(select('#', ...) == 2)
                            local _, deg = ...
                            assert(deg == deg and deg ~= math.huge and deg ~= -math.huge, 'non-finite angle')
                            poses[name] = deg
                            state.door_writes = state.door_writes + 1
                        end
                    }
                end
            end
            local env = {
                machine=api, math=math, pcall=pcall, type=type, tostring=tostring
            }
            return function(code)
                setfenv(assert(loadstring(code)), env)()
                return function(dt, values)
                    for k, v in pairs(values) do state[k] = v end
                    state.writes = 0
                    state.door_writes = 0
                    env.render(dt)
                    assert(state.writes == 1)
                    return state.level, poses, state.door_writes
                end
            end
        end
    ''')(with_doors, crane_variant, with_extras)
    step: Callable[[float, object], tuple] = sandbox(SCRIPT.read_text(encoding='utf8'))

    def run(dt, **vals):
        y, poses, dw = step(dt, lua.table_from(vals))
        assert isfinite(y) and 0 <= y <= 1
        return y, dict(poses), dw

    return run


def check_baseline():
    # Minimal API (no towing/pin_load/wet/value/part) must stay 100% compatible.
    for with_extras in (False, True):
        for fps in (15, 30, 60, 120, 240):
            tick = fixture(with_doors=False, with_extras=with_extras)
            dt = 1 / fps
            assert tick(dt)[0] == 0
            levels = [tick(dt, rpm=1850, speed=4, pedal=.86, pull=.91)[0] for _ in range(fps)]
            assert all(a < b for a, b in zip(levels, levels[1:]))
            assert isclose(levels[-1], .93 * .91 * (1 - exp(-1 / .105)), abs_tol=1e-7)
            assert tick(0, pedal=0, pull=0)[0] == levels[-1]
            assert tick(-1)[0] == levels[-1]
            coast = [tick(dt, rpm=1650, speed=8, pedal=0, pull=.4)[0] for _ in range(fps)]
            assert all(a > b for a, b in zip(coast, coast[1:])) and 0.1 < coast[-1] < .19
            assert tick(dt, held=True)[0] == 0
            assert tick(dt, held=False, on=False, rpm=1950, pedal=1, pull=1)[0] == 0
            assert 0 < tick(dt, on=True)[0] < .5
            assert tick(dt, on=False)[0] == 0
            assert tick(.25, on=True, copy=True, pedal=1, pull=.02)[0] <= .08
            if with_extras:
                print(f'PASS {fps:3d} fps: pull {levels[-1]:.4f}, coast {coast[-1]:.4f}, pause, reset, remote')

    fwd, rev = fixture(), fixture()
    for _ in range(75):
        assert fwd(1 / 60, speed=6, pedal=.8, pull=.33)[0] == rev(1 / 60, speed=-6, pedal=-.8, pull=.33)[0]
    light, tow = fixture(), fixture()
    assert tow(.1, pedal=.55, pull=.94)[0] > light(.1, pedal=.55, pull=.20)[0]


def check_towing_and_wading():
    # HQ trailer load (towing + pin_load) raises diesel mix under effort, never at idle.
    solo, hq_light, hq_heavy = fixture(), fixture(), fixture()
    for _ in range(60):
        y_solo = solo(1 / 60, rpm=1900, speed=5, pedal=.60, pull=.50, towing=False, pin_load=0)[0]
        y_hq_l = hq_light(1 / 60, rpm=1900, speed=5, pedal=.60, pull=.50, towing=True, pin_load=0)[0]
        y_hq_h = hq_heavy(1 / 60, rpm=1900, speed=5, pedal=.60, pull=.50, towing=True, pin_load=2800)[0]
    assert y_solo < y_hq_l < y_hq_h <= 1.0

    # At idle (pedal=0, pull=0), towing an HQ trailer does not rev the mix.
    idle_tow = fixture()
    for _ in range(30):
        y_idle = idle_tow(1 / 60, rpm=680, speed=0, pedal=0, pull=0, towing=True, pin_load=3000)[0]
    assert y_idle == 0

    # Wading (wet > 0) softly increases load under throttle/motion.
    dry, wet = fixture(), fixture()
    for _ in range(60):
        y_dry = dry(1 / 60, rpm=1800, speed=3, pedal=.55, pull=.45, wet=0.0)[0]
        y_wet = wet(1 / 60, rpm=1800, speed=3, pedal=.55, pull=.45, wet=0.75)[0]
    assert y_dry < y_wet <= 1.0
    print(f'PASS HQ towing ({y_solo:.4f} -> {y_hq_l:.4f} -> {y_hq_h:.4f}) & wading ({y_dry:.4f} -> {y_wet:.4f})')


def check_doors_and_resilience():
    # Standard station wagon body: hood, door_fl, door_fr, door_rear
    wagon = fixture(with_doors=True, crane_variant=False)
    for p in (0.0, 0.25, 0.5, 0.75, 1.0):
        s = smoothstep(p)
        y, poses, dw = wagon(
            1 / 60, on=True, held=False, copy=False,
            hood_pos=p, door_l_pos=p, door_r_pos=1.0 - p, door_rear_pos=p
        )
        assert dw == 4
        assert isclose(poses['hood'], 58.0 * s, abs_tol=1e-9)
        assert isclose(poses['door_fl'], 62.0 * s, abs_tol=1e-9)
        assert isclose(poses['door_fr'], 62.0 * smoothstep(1.0 - p), abs_tol=1e-9)
        assert isclose(poses['door_rear'], 85.0 * s, abs_tol=1e-9)
        assert 'tool_box' not in poses

    # Doors MUST still animate when the engine is off (running == false)!
    y_off, poses_off, dw_off = wagon(
        1 / 60, on=False, held=False, copy=False,
        hood_pos=0.5, door_l_pos=1.0, door_r_pos=0.0, door_rear_pos=0.25
    )
    assert y_off == 0 and dw_off == 4
    assert isclose(poses_off['hood'], 58.0 * smoothstep(0.5), abs_tol=1e-9)
    assert isclose(poses_off['door_fl'], 62.0, abs_tol=1e-9)
    assert isclose(poses_off['door_fr'], 0.0, abs_tol=1e-9)
    assert isclose(poses_off['door_rear'], 85.0 * smoothstep(0.25), abs_tol=1e-9)

    # Doors MUST still animate on remote coop copies (is_copy == true)!
    y_copy, poses_copy, dw_copy = wagon(
        1 / 60, on=False, held=False, copy=True,
        hood_pos=1.0, door_l_pos=0.5, door_r_pos=0.5, door_rear_pos=1.0
    )
    assert y_copy == 0 and dw_copy == 4
    assert isclose(poses_copy['hood'], 58.0, abs_tol=1e-9)
    assert isclose(poses_copy['door_rear'], 85.0, abs_tol=1e-9)

    # stream_held pauses BOTH diesel mix and door writes.
    y_held, _, dw_held = wagon(
        1 / 60, on=True, held=True, copy=True,
        hood_pos=0.0, door_l_pos=0.0, door_r_pos=0.0, door_rear_pos=0.0
    )
    assert y_held == 0 and dw_held == 0

    # Crane variant: door_rear does not exist -> falls back cleanly to tool_box!
    crane = fixture(with_doors=True, crane_variant=True)
    _, poses_crane, dw_crane = crane(
        1 / 60, on=False, held=False,
        hood_pos=1.0, door_l_pos=0.5, door_r_pos=0.0, door_rear_pos=1.0
    )
    assert dw_crane == 4
    assert 'door_rear' not in poses_crane
    assert isclose(poses_crane['tool_box'], 85.0, abs_tol=1e-9)
    assert isclose(poses_crane['hood'], 58.0, abs_tol=1e-9)
    assert isclose(poses_crane['door_fl'], 62.0 * smoothstep(0.5), abs_tol=1e-9)

    # Bad inputs (NaN, inf, out-of-range) never break diesel or doors.
    for x in (float('nan'), float('inf'), float('-inf'), -10.0, 200.0):
        y, poses, _ = wagon(
            x, on=True, held=False, copy=False,
            rpm=x, speed=x, pedal=x, pull=x, pin_load=x, wet=x,
            hood_pos=x, door_l_pos=x, door_r_pos=x, door_rear_pos=x
        )
        assert isfinite(y) and 0.0 <= y <= 1.0
        for name, limit in (('hood', 58.0), ('door_fl', 62.0), ('door_fr', 62.0), ('door_rear', 85.0)):
            assert isfinite(poses[name]) and 0.0 <= poses[name] <= limit
    print('PASS doors smoothstep (engine-off, coop is_copy, crane tool_box, stream_held, bad inputs)')


def check():
    check_baseline()
    check_towing_and_wading()
    check_doors_and_resilience()
    print('PASS all engine_load.luau checks')


if __name__ == '__main__':
    check()
