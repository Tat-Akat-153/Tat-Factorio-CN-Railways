-- Applies the generated sprite sheets through yi_railway's own entitySetup helper.
local trainUtil = require("__yi_railway__.prototypes.z_balancing_types")

local entityData = require("prototypes.sprites")
entityData.modname = "cn_railway"

trainUtil.entitySetup(entityData)

trainUtil.itemSetup({
  large = {
    "cn_qj", "cn_js", "cn_tender",
    "cn_df4b", "cn_df4d", "cn_df5", "cn_df8b", "cn_df11g",
    "cn_ss3", "cn_ss4g", "cn_ss9g", "cn_hxd1", "cn_hxd3", "cn_hxd3d",
    "cn_c64k", "cn_p70", "cn_nx70", "cn_g70", "cn_g70b",
  },
}, { large = "metal_large" })

-- engine sounds from yi_railway's balancing tables
local steamSound = trainUtil.balancingTypes.stats1.steam3.working_sound
local dieselSound = trainUtil.balancingTypes.stats1.diesel3.working_sound

local function setSound(names, sound)
  for _, name in ipairs(names) do
    local lok = data.raw["locomotive"][name]
    if lok then
      lok.working_sound = sound
    end
  end
end

setSound({ "cn_qj", "cn_js" }, steamSound)
setSound({
  "cn_df4b", "cn_df4d", "cn_df5", "cn_df8b", "cn_df11g",
  "cn_ss3", "cn_ss4g", "cn_ss9g", "cn_hxd1", "cn_hxd3", "cn_hxd3d",
}, dieselSound)
