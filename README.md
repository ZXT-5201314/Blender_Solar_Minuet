# Solar Minuet　太阳系 · 小步舞曲

**V14　|　太阳系轨道计算与离线渲染　|　Python · NumPy · Blender · OpenGL**

基于 JPL 行星近似根数与卫星平均根数计算 8 颗行星和 456 颗天然卫星的三维位置，统一到 J2000 黄道坐标系。Blender 生成场景和双相机轨迹，ModernGL 逐帧投影、着色与合成，FFmpeg 编码输出。

[数据来源与字段定义](SOURCES.md) · [算法与渲染管线](docs/technical.md) · [464 条轨道记录](data/Milla_Orbits.csv) · [数值验证](#数值验证) · [本地渲染](#本地渲染) · [源码 ZIP](https://github.com/ZXT-5201314/Blender_Solar_Minuet/archive/refs/heads/main.zip)

| 子系统 | V14 规格 | 代码入口 |
| --- | --- | --- |
| 轨道传播 | 固定平均椭圆，按各自历元推进平近点角，7 次牛顿迭代求偏近点角 | [voyage.py](src/voyage.py) |
| 时间与摄影 | 32,970 帧，60 fps，549.5 s，48 个章节，主相机与日心参考相机 | [tenth.py](src/tenth.py) · [blender_scene.py](src/blender_scene.py) |
| 群卫投影 | 6 个卫星系统，15 个正交比例尺镜头，远景采用非线性尺度映射 | [families14.py](src/families14.py) · [cinema.py](src/cinema.py) |
| 星空 | 118,216 条恒星记录，743 段星座连线，12 个 Gaia EDR3 密度分区 | [movement6.py](src/movement6.py) · [starfield10.py](src/starfield10.py) |
| 图形与编码 | OpenGL 3.3，RGBA16F 中间缓冲，3840 × 2160 或 1920 × 1080，H.264 / YUV 4:2:0 | [cinema.py](src/cinema.py) · [render.py](render.py) |

## 数据来源

| 输入 | 上游数据 | 仓库内的处理 |
| --- | --- | --- |
| 行星轨道 | [JPL Approximate Positions · Table 1](https://ssd.jpl.nasa.gov/planets/approx_pos.html) | [TABLE](src/orbits.py) 取 J2000 的六个根数，以平黄经与近日点黄经的变化率之差推进相位。地球采用地月质心近似。 |
| 卫星轨道 | [JPL 平均根数](https://ssd.jpl.nasa.gov/sats/elem/) · [月球参数](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html) · [土星 B 环观测](https://arxiv.org/abs/0912.3489) | [moons.csv](data/moons.csv) 收录 454 条 JPL 记录、1 条月球平均轨道和 1 条环内小卫星圆轨道近似。 |
| 参考面与半径 | [NAIF PCK00011](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc) · [行星物理量](https://ssd.jpl.nasa.gov/planets/phys_par.html) · [卫星物理量](https://ssd.jpl.nasa.gov/sats/phys_par/) | 按黄道面、当地拉普拉斯面、母星赤道面分别变换 393、48、15 条轨道。41 颗卫星有平均半径，另 415 条保留空值。 |
| 恒星与星座 | [XHIP](https://arxiv.org/abs/1108.4971) · [D3-Celestial](https://github.com/ofrohn/d3-celestial/tree/master/data) | 由[赤经、赤纬、视星等和 B−V 色指数](data/sky/stars.json)生成点光源。独立解析 [88 个星座的连线](data/sky/lines.json)。 |
| 银河背景 | [CDS Gaia EDR3 HiPS](https://alasky.cds.unistra.fr/ancillary/GaiaEDR3/density-map/properties) | [12 个 FITS 文件](data/sky/gaia/)提供天球面密度。常规镜头采样 196,608 个单元，片尾星空使用 3,145,728 个单元。 |
| 环系与表面 | [NASA PDS 环系表](https://pds-rings.seti.org/uranus/uranus_rings_table.html) · [Solar System Scope](https://www.solarsystemscope.com/textures/) · [Celestia](https://github.com/CelestiaProject/CelestiaContent) | [天王星 13 条环带](src/uranus.py)按像素覆盖率积分。[33 份纹理清单](data/textures.json)记录原始 URL、字节数、SHA-256 与许可。 |

数量均指仓库中的数据快照。[数据说明](SOURCES.md)列出字段、单位、历元、去重规则、缺失值与逐项出处。[Milla_Orbits.csv](data/Milla_Orbits.csv) 是计算结果汇总表。修改轨道时应编辑 [orbits.py](src/orbits.py) 或 [moons.csv](data/moons.csv)。

## 投影与尺度

| 正交投影 · 02:49.000 · `k = 10140` | 群卫合景 · 06:56.400 · `k = 24984` |
| :---: | :---: |
| [![木星系统正交投影与木卫一比例尺](docs/io.png)](docs/io.png) | [![太阳系远景与非线性展开的卫星群](docs/ensemble.png)](docs/ensemble.png) |
| 主图位置与标尺同尺度，左下特写独立放大 113 倍 | 保留轨道朝向与相位，对行星间距、群卫半径和点光源可见度做显示映射 |

若以海王星轨道长轴作为 4K 画面宽度，木卫一的轨道半长轴只占 `3840 × 421800 / (2 × 30.06992276 × 149597870.7) ≈ 0.18 px`。远景按母星分组展开卫星轨道，比例尺镜头关闭该映射。

模型采用变速时间轴，忽略多体摄动与轨道进动。星点曝光、日珥和银河系外观含程序化处理。绝对位置预测和测光分析超出本模型的适用范围。

## 数值验证

下载并解压[源码 ZIP](https://github.com/ZXT-5201314/Blender_Solar_Minuet/archive/refs/heads/main.zip)，从仓库根目录运行 [trace_frame.py](docs/trace_frame.py)。仅需 Python 和 NumPy，无需显卡、Blender 或外部纹理。

```bash
python -m pip install "numpy>=2.0,<3"
python docs/trace_frame.py --at 169 --width 3840
```

以木卫一 `Io / 501` 为例，程序读取对应帧的模拟时刻和相机矩阵，求解 `E − e sin E = M`，再用 `r = a(1 − e cos E)` 校验三维位置向量的模长。

| 轨道半长轴 | 该帧中心距 | 投影面中心距 | 视场宽度 | 4K 中心间距 |
| ---: | ---: | ---: | ---: | ---: |
| 421,800 km | 420,549.7 km | 192,145.6 km | 3,715,130.0 km | **198.60 px** |

将 `--width` 改为 `1920`，结果为 **99.30 px**，可与[原始帧](docs/io.png)对照。计算过程及相机数组定义见[技术文档](docs/technical.md)。

## 本地渲染

验证环境为 Windows、Python 3.12、OpenGL 3.3 或更高版本。仓库包含 [Blender 导出的逐帧相机数据](data/camera.npz)，默认渲染无需安装 Blender。以下命令使用 PowerShell。

```powershell
git clone https://github.com/ZXT-5201314/Blender_Solar_Minuet.git
Set-Location -LiteralPath Blender_Solar_Minuet
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py render.py fetch
& $py render.py check
& $py render.py preview --at 169 416.4 --offline
```

使用 ZIP 时，解压后在根目录执行 `python -m venv .venv` 及后续命令。`fetch` 补齐 8 份外部纹理，校验全部 33 份纹理。预览输出到 `build/frame_10140_1080p.png` 和 `build/frame_24984_1080p.png`。

```powershell
# 编码测试与采样检查
& $py tests/smoke.py

# 火星至木星的 11 秒转场
& $py render.py clip --start 136 --duration 11 --resolution 1080p

# 全片，默认 3840 × 2160 / 60 fps
& $py render.py film
```

全片按 30 秒分段编码。重新执行同一命令可复用已完成的分段，`--restart` 强制重算。`--resolution 1080p` 指定较低分辨率。合并阶段需同时容纳分段和最终文件。

仓库提供代码、数据、材质清单与预排版字卡。成片、配乐及字体文件不随库分发。默认输出静音并保留章节，可用 `--audio "my-mix.wav"` 封装已对齐时间线的本地音轨。具体署名及第三方许可见 [SOURCES.md](SOURCES.md)。

## 重建 Blender 工程

在完成纹理校验后，使用 Blender 5.3.1 重建场景与相机缓存。若 Blender 未加入 PATH，请指定本机可执行文件路径。

```powershell
blender --background --factory-startup --python-exit-code 1 --python src/blender_scene.py
& $py render.py preview --camera build/camera.npz --at 169 416.4 --offline
```

脚本生成 `build/Solar_Minuet.blend` 和 `build/camera.npz`，重复执行会重写两者。修改相机生成逻辑后需重新导出缓存。仅保存 `.blend` 文件不会更新 `.npz`。群卫、星空、日珥、曳尾和字卡由 [OpenGL 合成器](src/cinema.py) 绘制，完整输出通过 `render.py` 生成。
