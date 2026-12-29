-- Smooth, replicated access panels. The marked section is also embedded by
-- tools/build.py in the standalone crane and plow controllers (no require).
local function safe_call(fn, ...)
    if not fn then return false, nil end
    if pcall then return pcall(fn, ...) end
    return true, fn(...)
end

local function optional_value(name)
    local ok, value = safe_call(machine.value, name)
    if ok then return value end
    return nil
end

-- BEGIN shared access panels (source: doors_step.luau)
local doors = {
    { ctrl = "hood_open", val = optional_value("hood_pos") },
    { ctrl = "door_l_open", val = optional_value("door_l_pos") },
    { ctrl = "door_r_open", val = optional_value("door_r_pos") },
    { ctrl = "door_rear_open", val = optional_value("door_rear_pos") }
}

local function step_doors(step_dt)
    local max_delta = 1.8 * step_dt
    local ok, close = safe_call(machine.pressed, "close_panels")
    for i = 1, #doors do
        local d = doors[i]
        -- Let the normal toggle state drive the next tick too. Never release
        -- float, brakes, hydraulic controls or anything outside this list.
        if ok and close == true then safe_call(machine.release, d.ctrl) end
        if d.val then
            -- Co-op handoff: read the current replicated position every tick.
            -- A missing sample is not a closed door. Skip only that panel.
            local got, pos = safe_call(d.val.get, d.val)
            local read, lever = safe_call(machine.lever, d.ctrl)
            if got and type(pos) == "number" and pos >= 0 and pos <= 1
                and read and type(lever) == "number" and math.abs(lever) < math.huge then
                if lever > 0.5 then
                    pos = math.min(1, pos + max_delta)
                else
                    pos = math.max(0, pos - max_delta)
                end
                safe_call(d.val.set, d.val, pos)
            end
        end
    end
end
-- END shared access panels

function step(dt)
    if type(dt) ~= "number" or not (dt > 0 and dt < math.huge) then return end
    step_doors(math.min(0.25, dt))
end
