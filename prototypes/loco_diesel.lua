-- Diesel locomotives: DF series. Burn yi_railway diesel (yr_diesel).
local common = require("prototypes.common")

data:extend({
  common.locomotive({
    name = "cn_df4b",
    health = 1200,
    weight = 1800,
    speed = 0.51,          -- ~110 km/h
    power = "700kW",
    fuel = "yr_diesel",
    fuel_slots = 2,
  }),
  common.locomotive({
    name = "cn_df4d",
    health = 1300,
    weight = 1800,
    speed = 0.67,          -- ~145 km/h
    power = "800kW",
    fuel = "yr_diesel",
    fuel_slots = 2,
    air = 0.0035,
    light = 0.8,
  }),
  common.locomotive({
    name = "cn_df5",       -- shunter, short 6 tile slot
    health = 1000,
    weight = 1200,
    speed = 0.37,          -- ~80 km/h
    power = "450kW",
    fuel = "yr_diesel",
    effectivity = 1.2,
    fuel_slots = 2,
    reverse = 1.0,
    braking = 15,
    friction = 0.0015,
    air = 0.005,
    collision = { { -0.6, -1.8 }, { 0.6, 1.8 } },
    selection = { { -0.9, -2.4 }, { 0.9, 2.4 } },
    connection = 4,
    joint = 2,
    light = 0.5,
  }),
  common.locomotive({
    name = "cn_df8b",
    health = 1600,
    weight = 2200,
    speed = 0.51,          -- ~110 km/h
    power = "1000kW",
    fuel = "yr_diesel",
    fuel_slots = 3,
    reverse = 0.5,
    braking = 15,
    light = 0.8,
  }),
  common.locomotive({
    name = "cn_df11g",
    health = 1500,
    weight = 2000,
    speed = 0.79,          -- ~170 km/h
    power = "1200kW",
    fuel = "yr_diesel",
    effectivity = 1.1,
    fuel_slots = 3,
    reverse = 0.5,
    friction = 0.002,
    air = 0.003,
    light = 0.9,
  }),
})
