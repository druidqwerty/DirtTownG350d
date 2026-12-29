-- Step controller for G 350 d 6x6 Recovery Crane:
-- opening hood/doors/tool locker, sequenced outriggers, eased knuckle-boom
-- crane, free-hanging hook and chain load telemetry / overload protection.
-- Pure Lua 5.1-compatible Luau so offline lupa.lua51 tests execute it directly.

local function finite(x, fallback)
    if type ~= nil and type(x) ~= "number" then
        return fallback or 0
    end
    if x ~= x or x == math.huge or x == -math.huge then
        return fallback or 0
    end
    return x
end

local function clamp(x, lo, hi)
    local v = finite(x, lo)
    if v < lo then return lo end
    if v > hi then return hi end
    return v
end

local function safe_call(fn, ...)
    if not fn then return false, nil end
    if pcall then
        return pcall(fn, ...)
    end
    return true, fn(...)
end

local function log_error(tag, err)
    if print then
        print("crane_step: " .. tag .. ": " .. tostring(err))
    end
end

local function optional_value(name)
    if not machine or not machine.value then return nil end
    local ok, v = safe_call(machine.value, name)
    if ok then return v end
    log_error("value(" .. tostring(name) .. ")", v)
    return nil
end

local function optional_ram(name)
    if not machine or not machine.ram then return nil end
    local ok, r = safe_call(machine.ram, name)
    if ok then return r end
    log_error("ram(" .. tostring(name) .. ")", r)
    return nil
end

local function optional_body(name)
    if not machine or not machine.body then return nil end
    local ok, b = safe_call(machine.body, name)
    if ok then return b end
    log_error("body(" .. tostring(name) .. ")", b)
    return nil
end

local function read_lever(name)
    if not machine or not machine.lever then return 0 end
    local ok, v = safe_call(machine.lever, name)
    if ok then return finite(v, 0) end
    return 0
end

local function read_pressed(name)
    if not machine or not machine.pressed then return false end
    local ok, v = safe_call(machine.pressed, name)
    if ok and v then return true end
    return false
end

local function valid_sample(v)
    return v ~= nil and (not type or type(v) == "number") and v == v and v ~= math.huge and v ~= -math.huge
end

local function read_joint(name, lo, hi, tolerance)
    if not machine or not machine.joint then return nil end
    local ok, v = safe_call(machine.joint, name)
    if not ok or not valid_sample(v) then return nil end
    -- Allow minor overshoot at physics stops, not impossible travel.
    if v < lo - tolerance or v > hi + tolerance then return nil end
    return clamp(v, lo, hi)
end

local function ask_ram(ram, value)
    if not ram or not ram.ask then return end
    safe_call(ram.ask, ram, clamp(value, -1, 1))
end

local function safe_toast(text)
    if not machine or not machine.toast then return end
    safe_call(machine.toast, text)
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

-- 2) Recovery crane rams and bodies.
local ram_out_l = optional_ram("outrigger_l_ram")
local ram_out_r = optional_ram("outrigger_r_ram")
local ram_jack_l = optional_ram("jack_l_ram")
local ram_jack_r = optional_ram("jack_r_ram")
local ram_slew = optional_ram("slew_ram")
local ram_boom = optional_ram("boom_ram")
local ram_tele = optional_ram("tele_ram")
local ram_hang_x = optional_ram("hang_x_ram")
local ram_hang_z = optional_ram("hang_z_ram")
local ram_hoist = optional_ram("hoist_ram")

local body_jack_l = optional_body("jack_l")
local body_jack_r = optional_body("jack_r")
local body_frame = optional_body("frame")

-- Keep reference to chassis body for potential diagnostics/API parity.
local _ = body_frame

local BEAM_MAX = 0.85
local BEAM_READY = 0.82
local JACK_MAX = 0.95
local JACK_STOWED = 0.02
local BEAM_BRAKE_SPAN = 0.12
local JACK_BRAKE_SPAN = 0.08
local PAD_FORCE_N = 2500.0
local CRANE_EASE_S = 0.18
local OVERLOAD_KG = 2800.0
local OVERLOAD_COOLDOWN_S = 4.0
local GRAVITY = 9.81

local eased = {
    slew = 0,
    boom = 0,
    tele = 0,
    hoist = 0
}

local elapsed_time = 0
local last_overload_toast = -10.0

local function soft_brake(ask, remaining, span)
    if remaining <= 0.001 then
        return 0
    end
    local factor = clamp(math.sqrt(2.0 * remaining / span), 0.12, 1.0)
    return ask * factor
end

-- Read once per pad under safe_call: malformed contacts are not an unloaded foot.
local function sample_pad(pad, rest_bottom)
    if not pad or not pad.contacts then return nil end
    local list = pad:contacts()
    if not list or (type and type(list) ~= "table") then return nil end
    local sum = 0
    for i = 1, #list do
        local hit = list[i]
        if not hit then return nil end
        local f, n = hit.force, hit.normal
        local ny
        if n ~= nil then
            ny = n.y or n[2]
        else
            ny = hit.normal_y
        end
        if not valid_sample(f) or f < 0 or not valid_sample(ny) then return nil end
        if ny > 0 then sum = sum + f * ny end
    end
    -- Older builds expose contacts alone. A present but broken bears is not false.
    local grounded = false
    if pad.bears then
        if rest_bottom then
            grounded = pad:bears(rest_bottom, 0.14, 0.15)
        else
            grounded = pad:bears()
        end
        if grounded ~= true and grounded ~= false then return nil end
    end
    return sum, grounded
end

local JACK_PRELOAD_M = 0.035
local PAD_REST_L = (vector and vector.create) and vector.create(0.92, 0.765, -0.68) or nil
local PAD_REST_R = (vector and vector.create) and vector.create(-0.92, 0.765, -0.68) or nil
local jack_target_l = nil
local jack_target_r = nil

local function lower_jack(ram, pad, rest, pos, target, ask)
    local ok, force, grounded = safe_call(sample_pad, pad, rest)
    local command = 0
    if ok and force ~= nil and force <= PAD_FORCE_N and pos < JACK_MAX - 0.005 then
        if target == nil and grounded then
            target = math.min(JACK_MAX, pos + JACK_PRELOAD_M)
        end
        if target == nil then
            command = soft_brake(ask, JACK_MAX - pos, JACK_BRAKE_SPAN)
        elseif pos < target - 0.002 then
            command = soft_brake(ask * 0.5, target - pos, JACK_PRELOAD_M)
        end
    end
    ask_ram(ram, command)
    return target
end

local function step_outriggers(step_dt)
    local ask = step_dt > 0 and clamp(read_lever("crane_legs"), -1, 1) or 0
    local pos_bl = read_joint("outrigger_l", 0, BEAM_MAX, 0.002)
    local pos_br = read_joint("outrigger_r", 0, BEAM_MAX, 0.002)
    local pos_jl = read_joint("jack_l", 0, JACK_MAX, 0.002)
    local pos_jr = read_joint("jack_r", 0, JACK_MAX, 0.002)

    -- Never infer stowed jacks or extended beams from missing/out-of-travel samples.
    if not (pos_bl and pos_br and pos_jl and pos_jr) then ask = 0 end
    if ask > 0.05 then
        ask_ram(ram_out_l, soft_brake(ask, BEAM_MAX - pos_bl, BEAM_BRAKE_SPAN))
        ask_ram(ram_out_r, soft_brake(ask, BEAM_MAX - pos_br, BEAM_BRAKE_SPAN))
        if pos_bl > BEAM_READY and pos_br > BEAM_READY then
            jack_target_l = lower_jack(ram_jack_l, body_jack_l, PAD_REST_L, pos_jl, jack_target_l, ask)
            jack_target_r = lower_jack(ram_jack_r, body_jack_r, PAD_REST_R, pos_jr, jack_target_r, ask)
        else
            ask_ram(ram_jack_l, 0)
            ask_ram(ram_jack_r, 0)
        end
    elseif ask < -0.05 then
        jack_target_l = nil
        jack_target_r = nil
        ask_ram(ram_jack_l, soft_brake(ask, pos_jl, JACK_BRAKE_SPAN))
        ask_ram(ram_jack_r, soft_brake(ask, pos_jr, JACK_BRAKE_SPAN))
        if pos_jl <= JACK_STOWED and pos_jr <= JACK_STOWED then
            ask_ram(ram_out_l, soft_brake(ask, pos_bl, BEAM_BRAKE_SPAN))
            ask_ram(ram_out_r, soft_brake(ask, pos_br, BEAM_BRAKE_SPAN))
        else
            ask_ram(ram_out_l, 0)
            ask_ram(ram_out_r, 0)
        end
    else
        ask_ram(ram_out_l, 0)
        ask_ram(ram_out_r, 0)
        ask_ram(ram_jack_l, 0)
        ask_ram(ram_jack_r, 0)
    end
end

local function ease_axis(key, lever, position, scale, step_dt)
    -- Ease the scaled target, not the output: Y cannot jump a running ram.
    local target = clamp(read_lever(lever), -1, 1) * scale
    if not position or target == 0 then
        eased[key] = 0
        return 0
    end
    local cur = eased[key] or 0
    if step_dt <= 0 then
        return cur
    end
    local max_step = step_dt / CRANE_EASE_S
    local diff = target - cur
    if diff > max_step then
        cur = cur + max_step
    elseif diff < -max_step then
        cur = cur - max_step
    else
        cur = cur + diff
    end
    cur = clamp(cur, -1, 1)
    eased[key] = cur
    return cur
end

local function step_crane(step_dt)
    -- Keep hook gimbal floating freely so the load hangs vertically under gravity.
    if ram_hang_x and ram_hang_x.float then
        safe_call(ram_hang_x.float, ram_hang_x)
    end
    if ram_hang_z and ram_hang_z.float then
        safe_call(ram_hang_z.float, ram_hang_z)
    end

    -- A lost Y sample must never turn a precise movement into full demand.
    local ok, fine = safe_call(machine.lever, "fine_work")
    local scale = 0
    if step_dt > 0 and ok and valid_sample(fine) and fine >= 0 and fine <= 1 then
        scale = fine > 0.5 and 0.30 or 1.0
    end
    local pos_slew = read_joint("crane_slew", -175, 175, 0.25)
    local pos_boom = read_joint("crane_boom", 0, 70, 0.25)
    local pos_tele = read_joint("crane_tele", 0, 2.15, 0.005)
    local pos_hoist = read_joint("crane_hoist", 0, 5.20, 0.005)
    -- Rear-pointing boom: left swings toward +X; raising the hook retracts its downward slider.
    local slew = -ease_axis("slew", "crane_slew", pos_slew, scale, step_dt)
    local boom = ease_axis("boom", "crane_boom", pos_boom, scale, step_dt)
    local tele = ease_axis("tele", "crane_tele", pos_tele, scale, step_dt)
    local hoist = -ease_axis("hoist", "crane_hook", pos_hoist, scale, step_dt)

    -- Soft deceleration near both mechanical limits to prevent load swing.
    if slew > 0 and pos_slew > 167.0 then
        slew = soft_brake(slew, 175.0 - pos_slew, 8.0)
    elseif slew < 0 and pos_slew < -167.0 then
        slew = soft_brake(slew, 175.0 + pos_slew, 8.0)
    end

    if boom > 0 and pos_boom > 65.0 then
        boom = soft_brake(boom, 70.0 - pos_boom, 5.0)
    elseif boom < 0 and pos_boom < 5.0 then
        boom = soft_brake(boom, pos_boom, 5.0)
    end

    if tele > 0 and pos_tele > 2.00 then
        tele = soft_brake(tele, 2.15 - pos_tele, 0.15)
    elseif tele < 0 and pos_tele < 0.15 then
        tele = soft_brake(tele, pos_tele, 0.15)
    end

    if hoist > 0 and pos_hoist > 4.95 then
        hoist = soft_brake(hoist, 5.20 - pos_hoist, 0.25)
    elseif hoist < 0 and pos_hoist < 0.25 then
        hoist = soft_brake(hoist, pos_hoist, 0.25)
    end

    ask_ram(ram_slew, slew)
    ask_ram(ram_boom, boom)
    ask_ram(ram_tele, tele)
    ask_ram(ram_hoist, hoist)
end

local CRANE_HOOK_RECOVERY_INDEX = 5

local function read_chain_pull_n()
    if not machine or not machine.chain_pull then return nil end
    -- No aggregate fallback: it would include bumper recovery eyes #1..#4.
    local ok, v = safe_call(machine.chain_pull, CRANE_HOOK_RECOVERY_INDEX)
    if ok and valid_sample(v) then return math.abs(v) end
    return nil
end

local function step_telemetry(step_dt)
    elapsed_time = elapsed_time + step_dt
    local pull_n = read_chain_pull_n()
    if pull_n == nil then
        if read_pressed("crane_load") then safe_toast("Crane hook load: unavailable") end
        return
    end
    local kg = pull_n / GRAVITY

    if read_pressed("crane_load") then
        safe_toast(string.format("Crane hook load: %.2f t (%.0f kg)", kg / 1000.0, kg))
        return
    end

    if kg > OVERLOAD_KG and (elapsed_time - last_overload_toast) >= OVERLOAD_COOLDOWN_S then
        last_overload_toast = elapsed_time
        safe_toast(string.format("Crane overload: %.2f t (%.0f kg) - limit 2.80 t", kg / 1000.0, kg))
    end
end

function step(dt)
    local step_dt = finite(dt, 0)
    if step_dt < 0 then step_dt = 0 end
    if step_dt > 0.25 then step_dt = 0.25 end

    if step_dt > 0 then step_doors(step_dt) end
    step_outriggers(step_dt)
    step_crane(step_dt)
    if step_dt > 0 then step_telemetry(step_dt) end
end
