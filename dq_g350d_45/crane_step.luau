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

local function read_joint(name)
    if not machine or not machine.joint then return 0 end
    local ok, v = safe_call(machine.joint, name)
    if ok then return finite(v, 0) end
    return 0
end

local function ask_ram(ram, value)
    if not ram or not ram.ask then return end
    safe_call(ram.ask, ram, clamp(value, -1, 1))
end

local function safe_toast(text)
    if not machine or not machine.toast then return end
    safe_call(machine.toast, text)
end

-- 1) Hood, cab doors and side tool locker (replicated via [[value]]).
local DOOR_SPEED = 1.8
local DOOR_PAIRS = {
    { "hood_open", "hood_pos" },
    { "door_l_open", "door_l_pos" },
    { "door_r_open", "door_r_pos" },
    { "door_rear_open", "door_rear_pos" }
}

local doors = {}
for i = 1, #DOOR_PAIRS do
    local val = optional_value(DOOR_PAIRS[i][2])
    if val then
        doors[#doors + 1] = {
            ctrl = DOOR_PAIRS[i][1],
            val = val
        }
    end
end

local function step_doors(step_dt)
    local max_delta = DOOR_SPEED * step_dt
    for i = 1, #doors do
        local d = doors[i]
        local pos = 0
        if d.val.get then
            local ok_g, cur = safe_call(d.val.get, d.val)
            if ok_g then
                pos = clamp(cur, 0, 1)
            end
        end

        local target = 0
        if read_lever(d.ctrl) > 0.5 then
            target = 1
        end

        local diff = target - pos
        if diff > max_delta then
            pos = pos + max_delta
        elseif diff < -max_delta then
            pos = pos - max_delta
        else
            pos = target
        end
        pos = clamp(pos, 0, 1)
        d.val:set(pos)
    end
end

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

local function read_vec_y(v)
    local y = v.y
    if y ~= nil then return y end
    return v[2]
end

local function pad_vertical_force(pad)
    if not pad or not pad.contacts then return 0 end
    local ok, list = safe_call(pad.contacts, pad)
    if not ok or (type ~= nil and type(list) ~= "table") then return 0 end
    local sum = 0
    for i = 1, #list do
        local hit = list[i]
        if hit ~= nil then
            local f = finite(hit.force, 0)
            local ny = 0
            local n = hit.normal
            if n ~= nil then
                local ok_y, yv = safe_call(read_vec_y, n)
                if ok_y then
                    ny = finite(yv, 0)
                end
            elseif hit.normal_y ~= nil then
                ny = finite(hit.normal_y, 0)
            end
            local fy = f * ny
            if fy > 0 then
                sum = sum + fy
            end
        end
    end
    return sum
end

local JACK_PRELOAD_M = 0.035
local PAD_REST_L = (vector and vector.create) and vector.create(0.92, 0.765, -0.68) or nil
local PAD_REST_R = (vector and vector.create) and vector.create(-0.92, 0.765, -0.68) or nil
local jack_target_l = nil
local jack_target_r = nil

local function pad_grounded(pad, rest_bottom)
    if not pad then return false end
    if pad.bears then
        local ok, res
        if rest_bottom ~= nil then
            ok, res = safe_call(pad.bears, pad, rest_bottom, 0.14, 0.15)
            if not ok then
                ok, res = safe_call(pad.bears, pad)
            end
        else
            ok, res = safe_call(pad.bears, pad)
        end
        if ok and res then
            return true
        end
    end
    return pad_vertical_force(pad) > PAD_FORCE_N
end

local function step_outriggers()
    local ask = clamp(read_lever("crane_legs"), -1, 1)
    local pos_bl = read_joint("outrigger_l")
    local pos_br = read_joint("outrigger_r")
    local pos_jl = read_joint("jack_l")
    local pos_jr = read_joint("jack_r")

    if ask > 0.05 then
        ask_ram(ram_out_l, soft_brake(ask, BEAM_MAX - pos_bl, BEAM_BRAKE_SPAN))
        ask_ram(ram_out_r, soft_brake(ask, BEAM_MAX - pos_br, BEAM_BRAKE_SPAN))
        if pos_bl > BEAM_READY and pos_br > BEAM_READY then
            local force_l = pad_vertical_force(body_jack_l)
            if force_l > PAD_FORCE_N or pos_jl >= JACK_MAX - 0.005 then
                ask_ram(ram_jack_l, 0)
            else
                if jack_target_l == nil and pad_grounded(body_jack_l, PAD_REST_L) then
                    jack_target_l = math.min(JACK_MAX, pos_jl + JACK_PRELOAD_M)
                end
                if jack_target_l ~= nil then
                    if pos_jl >= jack_target_l - 0.002 then
                        ask_ram(ram_jack_l, 0)
                    else
                        ask_ram(ram_jack_l, soft_brake(ask * 0.5, jack_target_l - pos_jl, JACK_PRELOAD_M))
                    end
                else
                    ask_ram(ram_jack_l, soft_brake(ask, JACK_MAX - pos_jl, JACK_BRAKE_SPAN))
                end
            end

            local force_r = pad_vertical_force(body_jack_r)
            if force_r > PAD_FORCE_N or pos_jr >= JACK_MAX - 0.005 then
                ask_ram(ram_jack_r, 0)
            else
                if jack_target_r == nil and pad_grounded(body_jack_r, PAD_REST_R) then
                    jack_target_r = math.min(JACK_MAX, pos_jr + JACK_PRELOAD_M)
                end
                if jack_target_r ~= nil then
                    if pos_jr >= jack_target_r - 0.002 then
                        ask_ram(ram_jack_r, 0)
                    else
                        ask_ram(ram_jack_r, soft_brake(ask * 0.5, jack_target_r - pos_jr, JACK_PRELOAD_M))
                    end
                else
                    ask_ram(ram_jack_r, soft_brake(ask, JACK_MAX - pos_jr, JACK_BRAKE_SPAN))
                end
            end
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

local function ease_axis(key, target, step_dt)
    local cur = eased[key] or 0
    if step_dt <= 0 then
        return cur
    end
    local max_step = step_dt / CRANE_EASE_S
    local diff = clamp(target, -1, 1) - cur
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

    -- Rear-pointing boom (-Z): negate slew so Left (+1) swings boom toward +X (truck left in chase view).
    local slew = -ease_axis("slew", read_lever("crane_slew"), step_dt)
    local boom = ease_axis("boom", read_lever("crane_boom"), step_dt)
    local tele = ease_axis("tele", read_lever("crane_tele"), step_dt)
    -- crane_hoist slider axis is [0, -1, 0]: negate so raise (+1, I) retracts toward 0 and lower (-1, K) pays out toward 5.20.
    local hoist = -ease_axis("hoist", read_lever("crane_hook"), step_dt)

    -- Soft deceleration near both mechanical limits to prevent load swing.
    local pos_slew = read_joint("crane_slew")
    if slew > 0 and pos_slew > 167.0 then
        slew = soft_brake(slew, 175.0 - pos_slew, 8.0)
    elseif slew < 0 and pos_slew < -167.0 then
        slew = soft_brake(slew, 175.0 + pos_slew, 8.0)
    end

    local pos_boom = read_joint("crane_boom")
    if boom > 0 and pos_boom > 65.0 then
        boom = soft_brake(boom, 70.0 - pos_boom, 5.0)
    elseif boom < 0 and pos_boom < 5.0 then
        boom = soft_brake(boom, pos_boom, 5.0)
    end

    local pos_tele = read_joint("crane_tele")
    if tele > 0 and pos_tele > 2.00 then
        tele = soft_brake(tele, 2.15 - pos_tele, 0.15)
    elseif tele < 0 and pos_tele < 0.15 then
        tele = soft_brake(tele, pos_tele, 0.15)
    end

    local pos_hoist = read_joint("crane_hoist")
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
    if not machine or not machine.chain_pull then return 0 end
    -- Query recovery point #5 ('crane hook') directly so bumper recovery eyes #1..#4 never fake crane overload.
    local ok, v = safe_call(machine.chain_pull, CRANE_HOOK_RECOVERY_INDEX)
    if ok and (type == nil or type(v) == "number") then
        return math.abs(finite(v, 0))
    end
    local ok_all, v_all = safe_call(machine.chain_pull)
    if ok_all and (type == nil or type(v_all) == "number") then
        return math.abs(finite(v_all, 0))
    end
    return 0
end

local function step_telemetry(step_dt)
    elapsed_time = elapsed_time + step_dt
    local pull_n = read_chain_pull_n()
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

    step_doors(step_dt)
    step_outriggers()
    step_crane(step_dt)
    step_telemetry(step_dt)
end
