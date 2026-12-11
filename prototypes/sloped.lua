-- Sloped sprites for elevated rails (Space Age).
--
-- Rolling stock uses RollingStockRotatedSlopedGraphics: `rotated` for flat track
-- and `sloped` for ramps.  Without a `sloped` entry the vehicle stays level on
-- a ramp, which is what happened before this file existed.
--
-- The sloped sheets follow the vanilla layout: 4 headings (N, E, S, W) x 40
-- pitch steps for 360 degree vehicles, 2 headings x 40 steps for 180 degree
-- ones (with slope_back_equals_front), 1.25 degrees per step.  A sheet taller
-- than the engine's 8192 px limit is written as several files.

local sprites = require("prototypes.sprites")
local STEP = 1.25

local function files(base, count, shadow)
  local out = {}
  for i = 1, count do
    out[#out + 1] = "__cn_railway__/graphics/" .. base ..
        (count > 1 and ("_" .. i) or "") .. (shadow and "_shadow" or "") .. ".png"
  end
  return out
end

local function layer(base, d, shadow, back_equals_front)
  local l = {
    filenames = files(base, d.slopeFiles, shadow),
    direction_count = 8 * d.slopeRows * d.slopeFiles,
    line_length = 8,
    lines_per_file = d.slopeRows,
    width = d.slopeSize[1],
    height = d.slopeSize[2],
    scale = 0.5,
    shift = d.slopeShift,
    back_equals_front = back_equals_front,
    dice = 4,
    usage = "train",
  }
  if shadow then
    l.draw_as_shadow = true
  end
  return l
end

for _, kind in ipairs({ "locomotive", "cargo-wagon", "fluid-wagon" }) do
  for name, d in pairs(sprites[kind] or {}) do
    local proto = data.raw[kind] and data.raw[kind][name]
    if proto and d.slopeSize then
      local rotated = proto.pictures
      if rotated and rotated.rotated then
        rotated = rotated.rotated
      end
      local bef = (kind ~= "locomotive")
      proto.pictures = {
        rotated = rotated,
        slope_angle_between_frames = STEP,
        slope_back_equals_front = bef,
        sloped = {
          layers = {
            layer(name .. "_sloped", d, false, bef),
            layer(name .. "_sloped", d, true, bef),
          },
        },
      }
    end
  end
end
