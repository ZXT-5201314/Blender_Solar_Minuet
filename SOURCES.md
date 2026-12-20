# V14 数据来源、字段与处理规则

[项目首页](README.md) · [轨道计算与渲染](docs/technical.md) · [逐天体参数表](data/Milla_Orbits.csv) · [纹理清单](data/textures.json)

本文的记录数、历元和缺失值统计均取自本仓库快照。上游目录会随轨道解和发现记录的更新而变化。复现 V14 应使用同一次提交中的代码、输入表与相机缓存。

<details>
<summary>V14 输入快照与 SHA-256</summary>

以下文件与 [v14 标签](https://github.com/ZXT-5201314/Blender_Solar_Minuet/tree/v14)中的对应文件逐字节一致。可在仓库根目录执行 `Get-FileHash -Algorithm SHA256 data/moons.csv` 检查单个文件。

```text
f58b17f9a8eeed2ae7c90484dbf3b80304426078105b53d6978bdc8557869ea1  data/moons.csv
ce2397ffcf4588ac6b80eff18198f15fb474dfe86528fbefff5baa177c5d19de  data/Milla_Orbits.csv
8e76cd774d38f8d232cfccfb0b72d6fba5832d36eeff1f514e46c25423e2ecb8  data/sky/stars.json
294f66bef5d5cf50b1e17f16d2efa1d97a15131612c68dd935adef6e7373e13c  data/sky/lines.json
7f64e49871cf9fae492762fab863535b4c2f75481f7f067c75c48d7398fc9fb0  data/camera.npz
e15bb0476cc5b104318b391db3006068d73c2908111b6abb5dd3b1626c11688b  data/textures.json
e23015cfde7dd04656b6a15e3c0dfc8a89ac8221189b22d15a379d9928bbcad3  src/orbits.py
```

</details>

## 1. 轨道数据的组织

| 文件 | 内容 | 用途 |
| --- | --- | --- |
| [src/orbits.py](src/orbits.py) | `TABLE` 形状 `(8, 2, 6)`，另有 `AU`、`RADII` | 行星初始根数、变化率与半径 |
| [data/moons.csv](data/moons.csv) | 456 行，16 列，`code` 唯一 | [voyage.py](src/voyage.py) 的卫星传播输入。加载时按 `planet`、`a_km` 数值升序排列 |
| [data/base_moons.csv](data/base_moons.csv) | 456 行，12 列 | 供早期模块 [choreo3.py](src/choreo3.py) 的 `catalogue()` 使用，缺少参考面极向和物理半径字段 |
| [data/Milla_Orbits.csv](data/Milla_Orbits.csv) | 464 行，19 列 | 8 颗行星与 456 颗卫星的派生结果，含近远心距、椭圆周长、黄道倾角、建模说明及来源 URL |

以 `code` 作为卫星标识符并按字符串读入。`planet` 为母星顺序编号，例如 `5` 代表木星。`name` 保留英文名或临时编号。`S09S1` 是项目为一颗环内小卫星设置的本地标识。程序内部的数组下标取决于排序，不能跨表充当天体编号。

## 2. 行星与坐标基准

[JPL Solar System Dynamics · Approximate Positions of the Planets](https://ssd.jpl.nasa.gov/planets/approx_pos.html) 的 Table 1 以 J2000 平黄道和平春分点为基准。`TABLE[j, 0]` 保存历元值，`TABLE[j, 1]` 保存每儒略世纪的变化率。行星按水星至海王星排列，数组从 0 开始计数。

| 列 | 物理量 | 单位 | 在 `voyage.planets()` 中的作用 |
| --- | --- | --- | --- |
| `a`、`e` | 半长轴、偏心率 | AU、无量纲 | `a` 乘 149,597,870.7 转为 km。二者决定椭圆长短轴与焦点偏移 |
| `I`、`Ω` | 轨道倾角、升交点黄经 | ° | 确定轨道平面方向 |
| `ϖ` | 近日点黄经 | ° | `ω = ϖ − Ω` 给出轨道面内的近日点方向 |
| `L` | 平黄经 | ° | `M₀ = L − ϖ`，以 `(L̇ − ϖ̇) / 36525` 得到每日相位增量 |

V14 固定 J2000 椭圆的形状和朝向，只推进平近点角。JPL 网页给出的完整近似位置算法还会更新其他根数，其精度表不适用于这里的简化传播。第三行对应地月质心，程序以此近似地球位置，再叠加月球的相对位移。行星半径依据 [JPL Planetary Physical Parameters](https://ssd.jpl.nasa.gov/planets/phys_par.html) 的平均半径列。

母星极向采用 [NAIF 通用行星常数核 `pck00011.tpc`](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc) 的 J2000 极向常数，固化在 [`POLES`](src/voyage.py)。代码以 `23.4392911°` 为黄赤交角，将 ICRF 赤道方向转换到黄道基底。天王星的 5 条赤道面记录采用反向极 `(77.311°, 15.175°)` 作为轨道基准。运行时无需安装 SPICE，亦未逐帧读取 SPK 星历。

## 3. 天然卫星

[发现目录](https://ssd.jpl.nasa.gov/sats/discovery.html)用于核对卫星名录。[JPL Planetary Satellite Mean Elements](https://ssd.jpl.nasa.gov/sats/elem/) 给出平均轨道参数及其参考面。[JPL Planetary Satellite Physical Parameters](https://ssd.jpl.nasa.gov/sats/phys_par/)提供平均半径。三张表的覆盖范围不同。

| 母星 | 黄道面 | 当地拉普拉斯面 | 母星赤道面 | 轨道合计 | 已填平均半径 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 地球 | 1 | 0 | 0 | 1 | 1 |
| 火星 | 0 | 2 | 0 | 2 | 2 |
| 木星 | 107 | 8 | 0 | 115 | 9 |
| 土星 | 267 | 24 | 2 | 293 | 16 |
| 天王星 | 10 | 14 | 5 | 29 | 5 |
| 海王星 | 8 | 0 | 8 | 16 | 8 |
| **合计** | **393** | **48** | **15** | **456** | **41** |

水星与金星在本表中均无天然卫星。415 个空白半径表示这份快照缺少该值。程序读入时以零作占位，绘制这类目标时采用位置标记。标记的像素直径不能用于估算天体直径。

### 字段与单位

| `moons.csv` | 上游列或定义 | 处理方式 |
| --- | --- | --- |
| `plane` | Frame | `ecliptic` 使用单位变换，`equatorial` 使用母星极向，`Laplace` 使用该行的参考面极向 |
| `epoch` | Epoch | 起算历元。日字段可含小数，例如 `2000-01-01.5`。以 2000 年 1 月 1 日 12 时为模型日零点 |
| `a_km`、`e` | a、e | 半长轴以 km 表示，偏心率无量纲 |
| `peri_deg`、`M_deg` | ω、M | 初始近心点幅角、历元平近点角，单位 ° |
| `i_deg`、`node_deg` | i、node | 相对该行参考面的倾角和升交点经度，单位 ° |
| `P_days` | P | 周期以日表示。相位增量为 `2π / P_days` 弧度每天，轨道基底决定空间运行方向 |
| `ref_ra`、`ref_dec` | R.A.、Dec. | 拉普拉斯面极轴在 ICRF 下的赤经与赤纬，单位 °。48 条拉普拉斯面记录均有值 |
| `laplace_tilt` | Tilt | 拉普拉斯面与母星赤道面的夹角，单位 °。用于查表，程序已用极向建立基底，无需再旋转一次 |
| `mean_radius_km` | Mean Radius | 平均半径，单位 km。与轨道半长轴分开记录 |

五个历元分别为 `2000-01-01.5`（422 条）、`2009-02-26.03`（1 条）、`2009-07-26`（1 条）、`2020-01-01.0`（18 条）和 `2025-01-01.0`（14 条）。`epoch()` 按日历差计算相对日数。模型不处理闰秒、光行时和时间尺度之间的精密转换。

### 数据选择与近似

- **454 条 JPL 平均根数**　原表的 `P_apsis`、`P_node` 分别描述近心点和升交点的进动周期。当前模型省略两项进动，按固定平均椭圆传播。以天卫十五 Puck（`715`）为例，JPL 同时列有 URA182 与 URA184 两组解。仓库选用 URA184 的 `2025-01-01.0` 拉普拉斯面记录，半长轴 86,007 km，保留一条。
- **月球**　采用 [NASA Moon Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) 的平均轨道参数。仓库取 `a = 384400 km`、`e = 0.0549`、`i = 5.145°`、`P = 27.32166 d`。角位置初值见 `code = 301` 行。该近似省略月球轨道的长期变化。
- **S/2009 S 1**　汇总表保留[原始整理时的资料链接](https://en.wikipedia.org/wiki/S/2009_S_1)。Spitale 与 Porco 的[观测论文第 7 节](https://arxiv.org/pdf/0912.3489#page=17)给出距土星中心约 116,914 km 的观测结果。项目把该距离近似为赤道面圆轨道半径，取 `P = 0.47214 d`、`M₀ = 85°`。初相仅供示意，不能由这次距离测量单独确定。

### 逐行核对示例

[木卫一的 JPL 条目](https://ssd.jpl.nasa.gov/sats/elem/)对应 `Io / 501 / JUP365`。原表倾角为 `0.0°`，参考面极向为 `(268.1°, 64.5°)`。将轨道法向量转到 J2000 黄道基底后，用 `acos(n_z)` 得到 `2.205632°`。两种倾角分别保存在汇总表的「原倾角」与「相对黄道倾角」列。木卫一的平均半径 `1,821.49 km` 取自物理量表，轨道半长轴 `421,800 km` 取自根数表。

## 4. 恒星、星座与银河

### 恒星点源与星座连线

[Anderson & Francis (2012) · XHIP](https://arxiv.org/abs/1108.4971) 是扩展的 Hipparcos 星表，可在 [VizieR V/137D](https://vizier.cds.unistra.fr/local/viz-bin/VizieR-3?-source=V%2F137D%2FXHIP) 查阅。仓库的直接输入来自 Olaf Frohn 的 [D3-Celestial](https://github.com/ofrohn/d3-celestial)，保留其 [BSD 许可](licenses/D3-Celestial.txt)。

| D3-Celestial 文件 | 本地文件 | 本地统计 |
| --- | --- | --- |
| [stars.14.json](https://github.com/ofrohn/d3-celestial/blob/master/data/stars.14.json) | [stars.json](data/sky/stars.json) | 118,216 个不同 ID，视星等范围 −1.44 至 13.78，1,279 条 B−V 缺失 |
| [constellations.lines.json](https://github.com/ofrohn/d3-celestial/blob/master/data/constellations.lines.json) | [lines.json](data/sky/lines.json) | 89 条 GeoJSON 要素，88 个不同星座 ID。巨蛇座 `Ser` 分为两条要素。全表解析出 743 段连线 |

恒星数量按 `stars.14.json` 的 `features` 计数。上游星表的不同版本与派生文件可能有不同的记录数。星座线采用 D3-Celestial 整理的连线约定，独立于恒星点源与星座边界。

[`movement6.skycatalog()`](src/movement6.py) 将 `geometry.coordinates` 中以度表示的赤经、赤纬转为单位向量。负赤经与加上 360° 后的方向等价。`properties.mag` 控制点光源的基础强度，`properties.bv` 控制着色参数。缺失的色指数取 0.55。

```python
from pathlib import Path
import json
import numpy as np

features = json.loads(Path("data/sky/stars.json").read_bytes())["features"]
ra, dec = np.deg2rad([f["geometry"]["coordinates"] for f in features]).T
mag = np.array([f["properties"]["mag"] for f in features])
bv = np.array([float(f["properties"]["bv"] or 0.55) for f in features])
points = np.column_stack((
    np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec),
    np.minimum(2.9, 10 ** (-0.167 * (mag - 3.5))),
    np.clip(0.32 + 0.46 * bv, 0, 1),
)).astype("f4")
assert points.shape == (118216, 5)
```

最终亮度还受点扩散、镜头曝光和群卫区域的背景衰减影响。该层保存天球方向，不传播恒星自行、视差或径向速度。输出像素值不能反推标定光通量。

### Gaia EDR3 天球面密度

数据来自 [ESA / Gaia / DPAC](https://doi.org/10.5270/esa-1ugzkg7) 的 EDR3 星表。T. Boch（CDS）制作了 [HiPS density map](https://alasky.cds.unistra.fr/ancillary/GaiaEDR3/density-map/)，标识符为 `ivo://CDS/P/DM/I/350/gaiaedr3`。密度图版权归 CNRS / Université de Strasbourg，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。[上游元数据](https://alasky.cds.unistra.fr/ancillary/GaiaEDR3/density-map/properties)及[随库元数据](data/sky/gaia/properties)包含坐标系、单位和署名。

1. 上游提供至 `hips_order = 7`。本项目仅取 [Norder0/Dir0](https://alasky.cds.unistra.fr/ancillary/GaiaEDR3/density-map/Norder0/Dir0/) 下的 `Npix0.fits` 至 `Npix11.fits`，每块 512 × 512，赤道坐标系，单位 `sr⁻¹`。
2. [`starfield10.points()`](src/starfield10.py) 按 FITS 头的 `CRPIX1`、`CRPIX2` 恢复像素中心方向，按大端 float32 读取密度。常规模式对 4 × 4 邻域取平均，得到 `12 × 128² = 196608` 个采样单元。精细模式保留 `12 × 512² = 3145728` 个单元。
3. 着色器将密度映射为 `max(density / 8500, 0)^0.67`，按视场和深度调整高斯核宽度。上述数字是密度网格的采样量，与 XHIP 的恒星条数分开统计。

### 银河系外部视角

[`galactic10.flock(seed=27)`](src/galactic10.py) 用 6 组、共 474,000 个程序化粒子构造旋臂、核球、恒星形成区等结构。空间单位为 50,000 光年，太阳的参考轨道半径取 `0.52` 个单位，约 26,000 光年。粒子没有逐星对应的 Gaia 源编号。镜头中的一周绕行经过独立的时间压缩。

## 5. 天王星环与太阳活动

- **天王星环**　[NASA PDS Ring-Moon Systems Node](https://pds-rings.seti.org/uranus/uranus_rings_table.html) 列出各环的距离、宽度、法向光学厚度和结构特征。[uranus.py](src/uranus.py) 分别以 `a`、`wd`、`tau` 存储 13 组名义半径、径向宽度和近似光学厚度。以 ε 环为例，名义半径 51,149 km，宽度 58.1 km，程序在表列的 0.5 至 2.3 范围内取 1.2。亚像素宽度由投影覆盖率处理。
- **太阳**　基础表面纹理见第 6 节。[solar9.py](src/solar9.py) 生成活动区与黑子，[filament13.py](src/filament13.py) 在太阳正面构造随球体旋转的三维等离子体结构，沿观察射线积分发射和吸收。该层属于程序化特效，未使用特定日期的太阳观测序列或磁流体数值解。

## 6. 纹理来源与许可

共 33 份纹理，随库分发 25 份，按需下载 8 份。逐文件地址、大小、SHA-256、来源及分发方式见 [textures.json](data/textures.json)。原始纹理文件保持原样，渲染时会做投影、光照和调色。

- **[Solar System Scope](https://www.solarsystemscope.com/textures/)**　INOVE，随库提供 12 份，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。包括太阳、行星、地球云层与夜景、土星环和月面。仓库内的 `moon.jpg` 对应原始 `8k_moon.jpg`。
- **[Celestia Project](https://github.com/CelestiaProject/CelestiaContent/tree/85134337e37480251055615bc1a3ead763c64312)**　素材锁定在上述版本。随库提供的 13 份纹理逐一保留了[署名与许可文件](licenses/)，可按纹理文件名加 `.license` 查阅。涉及 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)、[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 和 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。
- 另有 8 份 Celestia 纹理由 [materials.py](src/materials.py) 直接从上游读取。分别为木卫二、木卫四、土卫五、土卫二、海卫八、火星和水星法线图、金星云层。作者和各项说明见 [Celestia 原始资料](https://github.com/CelestiaProject/CelestiaContent/blob/85134337e37480251055615bc1a3ead763c64312/README)。无法联网时，可按清单的 URL 和文件名自行放入 `textures/`，再用 `python render.py check` 校验。

## 7. 字卡、音轨与项目署名

《太阳系 · 小步舞曲》由 Milla 制作。公开版采用中秋主题字幕。片名、章节与字幕包含 [163 张预排版 PNG](data/titles/) 和[生成代码](src/plates10.py)。字体文件、商业录音、影片片段以及引用这些内容的终剪工程均未上传。音乐署名沿用原片，默认输出静音。原片使用陈绮贞《小步舞曲》、卢广仲《刻在我心底的名字》、The Macarons Project《Fly Me to the Moon》。如需配乐，请自行准备可使用的音频。

仓库未对原创代码及美术另行指定开源许可。第三方数据、纹理和星图的适用条款见各自来源与[许可目录](licenses/)。
