-- Bogie sprites (`wheels`) for every cn_railway vehicle, plus the wheel
-- overlay animations that control.lua drives.
--
-- The engine draws the `wheels` sprite at both joints and only ever picks a
-- frame from the rail direction, so the sheet carries the bogie frame alone
-- and the turning wheels are drawn by control.lua from the overlay animations.

local sprites = require("prototypes.bogie_sprites")
local gears = require("prototypes.gear_sprites")

local function sprite(file, w, h, rows, shift, directions)
  return {
    filename = "__cn_railway__/graphics/" .. file .. ".png",
    direction_count = directions,
    line_length = 8,
    lines_per_file = rows,
    width = w,
    height = h,
    scale = 0.5,
    shift = shift,
    usage = "train",
  }
end

-- One row per heading, one frame per spin phase inside the row.  An animation
-- caps at 255 frames, so the headings are split over several sheets.
local function overlay(name, frame, shift, count, phases, scale)
  return {
    type = "animation",
    name = name,
    filename = "__cn_railway__/graphics/" .. name .. ".png",
    line_length = phases,
    frame_count = count,
    width = frame[1],
    height = frame[2],
    scale = scale or 0.5,
    shift = shift,
  }
end

local animations = {}
for key, b in pairs(sprites.bogies) do
  local w = b.wheel
  local group = w.dirs / w.groups
  for g = 1, w.groups do
    animations[#animations + 1] = overlay("cn_wheels_" .. key .. "_spin_" .. g, w.frame,
                                          w.shift, group * w.phases, w.phases)
  end
  for h = 1, 4 do
    animations[#animations + 1] = overlay("cn_wheels_" .. key .. "_spinslope_" .. h,
                                          w.slopeFrame, w.slopeShift,
                                          w.slopeSteps * w.phases, w.phases)
  end
end
for name, g in pairs(gears) do
  for f = 1, g.files do
    animations[#animations + 1] = overlay("cn_gear_" .. name .. "_" .. f, g.frame, g.shift,
                                          g.rows * g.phases, g.phases, 1)
  end
  for f = 1, g.slopeFiles do
    animations[#animations + 1] = overlay("cn_gearsl_" .. name .. "_" .. f, g.slopeFrame,
                                          g.slopeShift, g.slopeRows * g.phases, g.phases, 1)
  end
end
data:extend(animations)

local attached = 0
for name, v in pairs(sprites.vehicles) do
  local proto = data.raw[v.type] and data.raw[v.type][name]
  local b = sprites.bogies[v.bogie]
  if proto and b then
    proto.wheels = {
      rotated = sprite("cn_wheels_" .. v.bogie .. "_sheet", b.frame[1], b.frame[2],
                       b.directions / 8, b.shift, b.directions),
      slope_angle_between_frames = 1.25,
      sloped = sprite("cn_wheels_" .. v.bogie .. "_sloped", b.slopeFrame[1], b.slopeFrame[2],
                      b.slopeRows, b.slopeShift, 8 * b.slopeRows),
    }
    proto.joint_distance = v.joint
    proto.connection_distance = v.conn
    attached = attached + 1
  end
end

log("[cn_railway] bogie sprites attached to " .. attached .. " vehicles")
