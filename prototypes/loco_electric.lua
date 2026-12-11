-- Electric locomotives: SS and HXD series. Run on yi_railway energy cells (yr_future).
local common = require("prototypes.common")

data:extend({
  common.locomotive({
    name = "cn_ss3",
    health = 1500,
    weight = 2000,
    speed = 0.55,          -- ~120 km/h
    power = "1500kW",
    fuel = "yr_future",
    effectivity = 0.95,
    fuel_slots = 2,
    light = 0.8,
  }),
  common.locomotive({
    name = "cn_ss4g",
    health = 1900,
    weight = 2600,
    speed = 0.46,          -- ~100 km/h
    power = "2400kW",
    fuel = "yr_future",
    effectivity = 0.95,
    fuel_slots = 2,
    braking = 15,
    light = 0.8,
  }),
  common.locomotive({
    name = "cn_ss9g",
    health = 1600,
    weight = 2100,
    speed = 0.79,          -- ~170 km/h
    power = "2000kW",
    fuel = "yr_future",
    effectivity = 0.95,
    fuel_slots = 2,
    friction = 0.002,
    air = 0.003,
    light = 0.9,
  }),
  common.locomotive({
    name = "cn_hxd1",
    health = 2200,
    weight = 3000,
    speed = 0.55,          -- ~120 km/h
    power = "3000kW",
    fuel = "yr_future",
    effectivity = 0.95,
    fuel_slots = 2,
    braking = 18,
    light = 0.9,
  }),
  common.locomotive({
    name = "cn_hxd3",
    health = 1800,
    weight = 2400,
    speed = 0.69,          -- ~150 km/h
    power = "2500kW",
    fuel = "yr_future",
    effectivity = 0.95,
    fuel_slots = 2,
    braking = 15,
    light = 0.9,
  }),
  common.locomotive({
    name = "cn_hxd3d",
    health = 1800,
    weight = 2400,
    speed = 0.79,          -- ~170 km/h
    power = "2800kW",
    fuel = "yr_future",
    effectivity = 0.95,
    fuel_slots = 2,
    friction = 0.002,
    air = 0.003,
    light = 1.0,
  }),
})
