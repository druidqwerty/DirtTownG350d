-- Step controller for G 350 d | Expedition Ramp Trailer:
-- automatically retracts landing support jack when coupled to a tow vehicle,
-- while yielding immediately to manual crank input from the walk-up side panel.
-- Pure Lua 5.1-compatible Luau so offline lupa.lua51 tests execute it directly.

local function safe_call(fn, a, b)
    if not fn then return false, nil end
    if pcall then
        return pcall(fn, a, b)
    end
    return true, fn(a, b)
end

local jack_ram = nil
if machine and machine.ram then
    local ok, r = safe_call(machine.ram, "jack_ram")
    if ok then jack_ram = r end
end

local was_coupled = false
local auto_retract = false

function step(dt)
    local _ = dt
    local coupled = false
    if machine and machine.coupled then
        local ok, c = safe_call(machine.coupled)
        if ok and c then coupled = true end
    end
    if coupled ~= was_coupled then
        auto_retract = coupled
        was_coupled = coupled
    end

    local manual = 0
    if machine and machine.lever then
        local ok, v = safe_call(machine.lever, "leg")
        if ok and type(v) == "number" and v == v then
            manual = v
        end
    end
    if math.abs(manual) > 0.05 then
        auto_retract = false
    end

    if auto_retract and jack_ram and jack_ram.ask then
        safe_call(jack_ram.ask, jack_ram, -1.0)
    end
end
