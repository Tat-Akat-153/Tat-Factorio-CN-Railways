-- Technology tree, chained onto yi_railway's own tiers
local function unlocks(...)
  local effects = {}
  for _, name in ipairs({ ... }) do
    table.insert(effects, { type = "unlock-recipe", recipe = name })
  end
  return effects
end

local function arrow(shift)
  return {
    icon = "__base__/graphics/icons/arrows/up-arrow.png",
    icon_size = 64,
    scale = 1,
    shift = shift,
    draw_background = true,
    tint = { r = 0, g = 0.776, b = 0.34, a = 1 },
  }
end

data:extend({
  {
    type = "technology",
    name = "cn_railway_steam",
    icons = {
      { icon = "__cn_railway__/graphics/icons/cn_tech_steam.png", icon_size = 256 },
      {
        icon = "__base__/graphics/icons/fluid/steam.png",
        icon_size = 64,
        scale = 1.5,
        shift = { 0, -16 },
        draw_background = true,
      },
    },
    effects = unlocks("cn_qj", "cn_js", "cn_tender", "cn_c64k", "cn_p70", "cn_g70"),
    research_trigger = { type = "craft-item", item = "yir_frame_loco_steam", count = 20 },
    prerequisites = { "yir_railway_steam" },
  },
  {
    type = "technology",
    name = "cn_railway_diesel",
    icons = {
      { icon = "__cn_railway__/graphics/icons/cn_tech_diesel.png", icon_size = 256 },
      {
        icon = "__base__/graphics/icons/fluid/light-oil.png",
        icon_size = 64,
        scale = 1.5,
        shift = { 0, -16 },
        draw_background = true,
      },
    },
    effects = unlocks("cn_df4b", "cn_df4d", "cn_df5"),
    research_trigger = { type = "craft-item", item = "yir_frame_loco_diesel", count = 20 },
    prerequisites = { "cn_railway_steam", "yir_railway_diesel" },
  },
  {
    type = "technology",
    name = "cn_railway_diesel_advanced",
    icons = {
      { icon = "__cn_railway__/graphics/icons/cn_tech_diesel.png", icon_size = 256 },
      arrow({ 0, -5 }),
    },
    effects = unlocks("cn_df8b", "cn_df11g", "cn_nx70"),
    research_trigger = { type = "craft-item", item = "yir_frame_loco_diesel", count = 50 },
    prerequisites = { "cn_railway_diesel", "yir_railway_diesel_better" },
  },
  {
    type = "technology",
    name = "cn_railway_electric",
    icons = {
      { icon = "__cn_railway__/graphics/icons/cn_tech_electric.png", icon_size = 256 },
      {
        icon = "__base__/graphics/icons/accumulator.png",
        icon_size = 64,
        scale = 1.5,
        shift = { 0, -16 },
        draw_background = true,
      },
    },
    effects = unlocks("cn_ss3", "cn_ss4g", "cn_g70b"),
    research_trigger = { type = "craft-item", item = "yir_frame_loco_future", count = 20 },
    prerequisites = { "cn_railway_diesel_advanced", "yir_railway_future" },
  },
  {
    type = "technology",
    name = "cn_railway_electric_advanced",
    icons = {
      { icon = "__cn_railway__/graphics/icons/cn_tech_electric.png", icon_size = 256 },
      arrow({ 0, -5 }),
    },
    effects = unlocks("cn_ss9g"),
    research_trigger = { type = "craft-item", item = "yir_frame_loco_future", count = 50 },
    prerequisites = { "cn_railway_electric" },
  },
  {
    type = "technology",
    name = "cn_railway_hxd",
    icons = {
      { icon = "__cn_railway__/graphics/icons/cn_tech_hxd.png", icon_size = 256 },
    },
    effects = unlocks("cn_hxd1", "cn_hxd3", "cn_hxd3d"),
    research_trigger = { type = "craft-item", item = "yir_frame_loco_future", count = 100 },
    prerequisites = { "cn_railway_electric_advanced", "production-science-pack" },
  },
})
