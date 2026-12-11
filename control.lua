-- Draws the turning wheels of every cn_railway vehicle.
--
-- The engine picks `wheels` frames from the rail direction alone, so the bogie
-- sprite carries only the frame and the wheels are drawn here as an overlay
-- under the train: one rendering per joint, its frame picked from the heading
-- of the rail at that joint and the distance the vehicle has travelled.

local sprites = require("prototypes.bogie_sprites")
local gears = require("prototypes.gear_sprites")

local HEIGHT_SHIFT = 0.72   -- screen tiles per tile of rail height
local GEAR_RADIUS = 27 / 64 -- steam driver radius in tiles
local SCAN_TICKS = 60
local ROLLING_STOCK = {"locomotive", "cargo-wagon", "fluid-wagon"}

local function wheel_radius(key)
  return tonumber(key:match("(%d+)$")) / 64.0
end

-- The overlay sheets hold one row per heading and one frame per spin phase.
-- An animation caps at 255 frames, so the headings are split over several
-- animations and the sheet is picked here together with the frame inside it.
-- On a ramp the pitch belongs to the vehicle's own facing, on level track the
-- wheelset is symmetric and the rail direction at the joint is used.
local function pick(key, b, facing, heading, slope, phase)
  local w = b.wheel
  if math.abs(slope) < 1e-4 then
    local dir = math.floor(heading * w.dirs + 0.5) % w.dirs
    local group = w.dirs / w.groups
    return "cn_wheels_" .. key .. "_spin_" .. (math.floor(dir / group) + 1),
           (dir % group) * w.phases + phase
  end
  local head = math.floor(facing * 4 + 0.5) % 4
  local step = 40.0 * 1.25 / w.slopeSteps
  local k = math.floor(w.slopeSteps / 2.0 - 0.5 - math.deg(slope) / step + 0.5)
  k = math.max(0, math.min(w.slopeSteps - 1, k))
  return "cn_wheels_" .. key .. "_spinslope_" .. (head + 1), k * w.phases + phase
end

local function entry_of(car, v)
  local entry = storage.wheels[car.unit_number]
  if not entry then
    entry = {key = v.bogie, ids = {}, turn = 0, gear_turn = 0,
             x = car.position.x, y = car.position.y}
    storage.wheels[car.unit_number] = entry
  end
  -- roll the wheels by the distance this vehicle moved since the last tick
  local mx, my = car.position.x - entry.x, car.position.y - entry.y
  local dist = math.sqrt(mx * mx + my * my)
  local d = car.draw_data
  local a = d.orientation * 2 * math.pi
  if dist > 1e-6 and dist < 1 then
    local forward = (mx * math.sin(a) - my * math.cos(a)) > 0
    entry.turn = entry.turn + (forward and -1 or 1) * dist
                   / (2 * math.pi * wheel_radius(v.bogie))
    entry.gear_turn = entry.gear_turn + (forward and -1 or 1) * dist
                        / (2 * math.pi * GEAR_RADIUS)
  end
  entry.x, entry.y = car.position.x, car.position.y
  return entry, d, a
end

-- Steam running gear: wheels, crank pins and rods of one locomotive, drawn
-- from the body frame with the crank phase.
local function update_gear(car, entry, d, layer)
  local g = gears[car.name]
  if not g then return end
  local phase = math.floor(entry.gear_turn * 4 * g.phases) % g.phases
  local name, frame
  if math.abs(d.slope) < 1e-4 then
    local dir = math.floor(d.orientation * g.dirs + 0.5) % g.dirs
    name = "cn_gear_" .. car.name .. "_" .. (math.floor(dir / g.rows) + 1)
    frame = (dir % g.rows) * g.phases + phase
  else
    local head = math.floor(d.orientation * 4 + 0.5) % 4
    local k = math.floor(19.5 - math.deg(d.slope) / 1.25 + 0.5)
    local row = head * 40 + math.max(0, math.min(39, k))
    name = "cn_gearsl_" .. car.name .. "_" .. (math.floor(row / g.slopeRows) + 1)
    frame = (row % g.slopeRows) * g.phases + phase
  end
  local pos = {x = d.position.x, y = d.position.y - d.height * HEIGHT_SHIFT}
  local obj = entry.gear and rendering.get_object_by_id(entry.gear)
  if not obj or not obj.valid then
    obj = rendering.draw_animation{
      animation = name,
      target = pos,
      surface = car.surface,
      render_layer = layer,
      animation_speed = 0,
      animation_frame = frame,
    }
    entry.gear = obj.id
  else
    obj.animation = name
    obj.render_layer = layer
    obj.target = pos
    obj.animation_frame = frame
  end
end

local function update_car(car, entry, d, joints, headings)
  local b = sprites.bogies[entry.key]
  local phase = math.floor(entry.turn * 4 * b.wheel.phases) % b.wheel.phases
  local layer = d.height > 0.01 and "elevated-lower-object" or "object-under"
  for i = 1, 2 do
    local pos = {x = joints[i].x, y = joints[i].y - d.height * HEIGHT_SHIFT}
    local name, frame = pick(entry.key, b, d.orientation, headings[i], d.slope, phase)
    local obj = entry.ids[i] and rendering.get_object_by_id(entry.ids[i])
    if not obj or not obj.valid then
      obj = rendering.draw_animation{
        animation = name,
        target = pos,
        surface = car.surface,
        render_layer = layer,
        animation_speed = 0,
        animation_frame = frame,
      }
      entry.ids[i] = obj.id
    else
      obj.animation = name
      obj.render_layer = layer
      obj.target = pos
      obj.animation_frame = frame
    end
  end
  update_gear(car, entry, d, layer)
end

local function joints_of(d, a, v)
  local half = v.joint / 2
  local dx, dy = math.sin(a) * half, -math.cos(a) * half
  return {x = d.position.x + dx, y = d.position.y + dy},
         {x = d.position.x - dx, y = d.position.y - dy}
end

local function update_train(train, seen)
  local cars = train.carriages
  local count = #cars
  if count == 0 then return end
  local tx = cars[1].position.x - cars[count].position.x
  local ty = cars[1].position.y - cars[count].position.y
  local list = {}
  for _, car in ipairs(cars) do
    local v = sprites.vehicles[car.name]
    if v and car.draw_data then
      local entry, d, a = entry_of(car, v)
      if seen then seen[car.unit_number] = true end
      storage.loose[car.unit_number] = nil
      -- keep both joints in train order so the neighbours are known
      local front, back = joints_of(d, a, v)
      if (math.sin(a) * tx - math.cos(a) * ty) > 0 then
        list[#list + 1] = {car = car, entry = entry, d = d, joints = {front, back}}
      else
        list[#list + 1] = {car = car, entry = entry, d = d, joints = {back, front}}
      end
    end
  end
  for k, item in ipairs(list) do
    local headings = {}
    for i = 1, 2 do
      -- the rail direction at a joint is the chord through its two neighbours
      local before, after
      if i == 1 then
        before = (k > 1) and list[k - 1].joints[2] or item.joints[1]
        after = item.joints[2]
      else
        before = item.joints[1]
        after = (k < #list) and list[k + 1].joints[1] or item.joints[2]
      end
      local hx, hy = after.x - before.x, after.y - before.y
      if hx * hx + hy * hy < 1e-9 then hx, hy = 0, -1 end
      headings[i] = (math.atan2(hx, -hy) / (2 * math.pi)) % 1
    end
    update_car(item.car, item.entry, item.d, item.joints, headings)
  end
end

-- Rolling stock that is not part of a train still needs its wheels.
local function update_loose(unit)
  local car = storage.loose[unit]
  if not car or not car.valid or car.train then
    storage.loose[unit] = nil
    return
  end
  local v = sprites.vehicles[car.name]
  if not v or not car.draw_data then return end
  local entry, d, a = entry_of(car, v)
  local front, back = joints_of(d, a, v)
  local heading = d.orientation
  update_car(car, entry, d, {front, back}, {heading, heading})
end

local function forget(unit)
  local entry = storage.wheels[unit]
  if entry then
    for i = 1, 2 do
      local obj = entry.ids[i] and rendering.get_object_by_id(entry.ids[i])
      if obj then obj.destroy() end
    end
    local gear = entry.gear and rendering.get_object_by_id(entry.gear)
    if gear then gear.destroy() end
    storage.wheels[unit] = nil
  end
  storage.loose[unit] = nil
end

local function track(entity)
  if not entity or not entity.valid then return end
  if not sprites.vehicles[entity.name] then return end
  if not entity.train then storage.loose[entity.unit_number] = entity end
end

local function scan_surfaces()
  for _, surface in pairs(game.surfaces) do
    for _, car in pairs(surface.find_entities_filtered{type = ROLLING_STOCK}) do
      track(car)
    end
  end
end

script.on_init(function()
  storage.wheels = {}
  storage.loose = {}
  scan_surfaces()
end)

script.on_configuration_changed(function()
  storage.wheels = storage.wheels or {}
  storage.loose = storage.loose or {}
  for unit in pairs(storage.wheels) do forget(unit) end
  scan_surfaces()
end)

script.on_event(defines.events.on_built_entity, function(e) track(e.entity) end)
script.on_event(defines.events.on_robot_built_entity, function(e) track(e.entity) end)
script.on_event(defines.events.on_entity_cloned, function(e) track(e.destination) end)
script.on_event(defines.events.on_entity_spawned, function(e) track(e.entity) end)

script.on_event(defines.events.on_tick, function(event)
  local scan = event.tick % SCAN_TICKS == 0
  local seen = scan and {} or nil
  for _, train in pairs(game.train_manager.get_trains{}) do
    if scan or train.speed ~= 0 then
      update_train(train, seen)
    end
  end
  for unit in pairs(storage.loose) do update_loose(unit) end
  if not scan then return end
  for unit in pairs(storage.wheels) do
    if not seen[unit] and not storage.loose[unit] then forget(unit) end
  end
end)
