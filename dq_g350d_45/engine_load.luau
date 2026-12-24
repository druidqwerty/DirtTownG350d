-- Adjust only the native engine mix. No physics, timers, random pitch or extra loops.
local diesel = machine.voice("six")
local demand = 0
local function unit(x)
    if x ~= x then return 0 end
    return math.min(1, math.max(0, x))
end

function render(dt)
    if not machine.running() or machine.stream_held() then
        demand = 0
        diesel:load(0)
        return
    end

    local pull = unit(machine.drive_load())
    local revs = unit((machine.rpm() - 680) / 3120)
    local pedal = unit(math.abs(machine.throttle()))
    local speed = unit(math.abs(machine.forward_speed()) / 4)
    -- A short pedal response, then torque takes over. On overrun, let the
    -- driveline be heard without the full combustion bark of a loaded climb.
    local target = math.max(0.93 * pull, pedal * (0.64 - 0.10 * revs))
    if machine.is_copy() then
        target = math.min(target, pull + 0.06)
    elseif pedal < 0.035 then
        target = math.min(target, 0.09 + 0.16 * revs) + 0.055 * speed * revs
    end

    -- Quicker on tip-in, softer on lift and gear changes. Independent of FPS.
    local tau = 0.105
    if target < demand then tau = 0.225 end
    local elapsed = math.min(0.25, unit(dt))
    demand = demand + (target - demand) * (1 - math.exp(-elapsed / tau))
    diesel:load(unit(demand))
end
