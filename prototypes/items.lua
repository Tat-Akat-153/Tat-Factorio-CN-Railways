-- Items for all rolling stock
local common = require("prototypes.common")

local locomotives = {
  { name = "cn_qj", order = "a" },
  { name = "cn_js", order = "b" },
  { name = "cn_df4b", order = "c" },
  { name = "cn_df4d", order = "d" },
  { name = "cn_df5", order = "e" },
  { name = "cn_df8b", order = "f" },
  { name = "cn_df11g", order = "g" },
  { name = "cn_ss3", order = "h" },
  { name = "cn_ss4g", order = "i" },
  { name = "cn_ss9g", order = "j" },
  { name = "cn_hxd1", order = "k" },
  { name = "cn_hxd3", order = "l" },
  { name = "cn_hxd3d", order = "m" },
}

local wagons = {
  { name = "cn_tender", order = "a" },
  { name = "cn_c64k", order = "b" },
  { name = "cn_p70", order = "c" },
  { name = "cn_nx70", order = "d" },
  { name = "cn_g70", order = "f" },
  { name = "cn_g70b", order = "g" },
}

local items = {}

for _, v in ipairs(locomotives) do
  table.insert(items, {
    type = "item-with-entity-data",
    name = v.name,
    icon = common.icon(v.name),
    icon_size = 64,
    subgroup = "cn_locomotives",
    order = "a[" .. v.order .. "]",
    stack_size = 5,
    place_result = v.name,
    weight = 500000,
  })
end

for _, v in ipairs(wagons) do
  table.insert(items, {
    type = "item-with-entity-data",
    name = v.name,
    icon = common.icon(v.name),
    icon_size = 64,
    subgroup = "cn_wagons",
    order = "b[" .. v.order .. "]",
    stack_size = 5,
    place_result = v.name,
    weight = 400000,
  })
end

data:extend(items)
