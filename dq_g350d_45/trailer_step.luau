-- Step controller for G 350 d | Expedition Ramp Trailer:
-- automatically retracts landing support jack when coupled to a tow vehicle,
-- while yielding immediately to manual crank input from the walk-up side panel.
-- Pure Lua 5.1-compatible Luau so offline lupa.lua51 tests execute it directly.

local function safe_call(fn, ...)
    if not fn then return false, nil end
    if pcall then
        return pcall(fn, ...)
    end
    return true, fn(...)
end

local jack_ram = nil
if machine and machine.ram then
    local ok, r = safe_call(machine.ram, "jack_ram")
    if ok then
        jack_ram = r
    elseif print then
        print("trailer_step: ram(jack_ram): " .. tostring(r))
    end
end

local was_coupled = false
local auto_retract = false

local function finite(v)
    return type(v) == "number" and math.abs(v) < math.huge
end

function step(dt)
    if not machine or not jack_ram or not jack_ram.ask then return end
    -- An unavailable sample is not a detach: preserve the manual override.
    local ok, coupled = safe_call(machine.coupled)
    if not ok or coupled == nil then return end
    coupled = not not coupled
    if coupled ~= was_coupled then
        auto_retract = coupled
        was_coupled = coupled
    end
    if not auto_retract then return end

    -- Leave the native leg.value binding alone when telemetry is unavailable.
    local ok_m, manual = safe_call(machine.lever, "leg")
    if not ok_m or not finite(manual) then return end
    if math.abs(manual) > 0.05 then
        auto_retract = false
        return
    end

    local ok_j, at = safe_call(machine.joint, "jack")
    if not ok_j or not finite(at) then return end
    if at > 0.002 then
        safe_call(jack_ram.ask, jack_ram, -1.0)
    else
        auto_retract = false
        safe_call(jack_ram.ask, jack_ram, 0.0)
    end
end
