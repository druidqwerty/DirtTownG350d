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

-- Initially armed so a trailer loaded while hitched still raises its leg.
-- Only an observed uncoupled state can re-arm after a manual override.
local armed = true

local function finite(v)
    return type(v) == "number" and math.abs(v) < math.huge
end

function step(dt)
    if not machine or not jack_ram or not jack_ram.ask then return end
    -- An unavailable sample is not a detach. Still honour a manual crank
    -- during a dropout, or the automatic request would resume on recovery.
    local ok, coupled = safe_call(machine.coupled)
    local known = ok and type(coupled) == "boolean"
    if known and not coupled then
        armed = true
        return
    end
    if not armed then return end

    -- Leave the native leg.value binding alone if either reading is missing.
    local ok_m, manual = safe_call(machine.lever, "leg")
    if not ok_m or not finite(manual) then return end
    if math.abs(manual) > 0.05 then
        armed = false
        return
    end
    if not known or not finite(dt) or dt <= 0 then return end

    local ok_j, at = safe_call(machine.joint, "jack")
    if not ok_j or not finite(at) or at < -0.001 or at > 0.451 then return end
    if at > 0.002 then
        -- Ease the final 40 mm instead of hitting the stop at full speed.
        safe_call(jack_ram.ask, jack_ram, -math.min(1, math.max(0.12, at / 0.040)))
    else
        armed = false
        safe_call(jack_ram.ask, jack_ram, 0.0)
    end
end
