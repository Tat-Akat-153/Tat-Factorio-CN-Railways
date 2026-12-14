# CN Railways — 中国铁路机车车辆（yi_railway 扩展）

给 [yi_railway](https://mods.factorio.com/mod/yi_railway) 加一套中国干线机车车辆，Factorio 2.1。

## 依赖

- Factorio 2.1
- `yi_railway >= 1.4.0`
- Space Age（可选，用到高架铁路的坡道贴图）

## 内容

- 蒸汽：QJ、JS（带煤水车）
- 内燃：DF4B、DF4D、DF5、DF8B、DF11G
- 电力：SS3、SS4G、SS9G、HXD1、HXD3、HXD3D
- 货车：C64K、P70、NX70、X70、G70、G70B

## 安装

把整个文件夹放进 Factorio 的 `mods` 目录，名字保持 `cn_railway_<版本号>`。

## 贴图

所有贴图都由 `tools/vehicles.py` 用简单的 3D 图元渲染出来，不是手绘：

```
python tools/vehicles.py            # 全部重画
python tools/vehicles.py --bogies   # 只重画转向架和车轮覆盖层
```

## 车轮转动

引擎只会按轨道方向选 `wheels` 精灵的帧，没有动画通道。所以转向架贴图只画构架，
车轮由 `control.lua` 画在列车下方的覆盖层里：每个关节一个渲染对象，帧由该处轨道
方向和车辆走过的距离决定，停车即停。

已知限制：

- 幽灵和蓝图预览里转向架没有车轮（脚本不覆盖幽灵）。
- 关节处的轨道方向用相邻关节连线近似，弯道上和构架有几度误差。
- 坡道上没有单独的关节坡度，用的是车体坡度。

## 许可

CC BY-NC-SA 4.0，见 [LICENSE](LICENSE)。
