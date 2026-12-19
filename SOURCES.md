# 素材与署名

本仓库整理了 Milla 制作《太阳系 · 小步舞曲》时使用的程序、轨道表、镜头和图层。公开版保留了原片的画面编排，将一处私人字幕改成中秋介绍。请按各自的来源、作者和许可使用第三方资料。仓库未给原创代码及美术另行指定开源许可。

## 轨道和星图

- **NASA / JPL Solar System Dynamics**　[行星近似位置](https://ssd.jpl.nasa.gov/planets/approx_pos.html)、[行星物理量](https://ssd.jpl.nasa.gov/planets/phys_par.html)、[卫星平均根数](https://ssd.jpl.nasa.gov/sats/elem/)、[卫星物理量](https://ssd.jpl.nasa.gov/sats/phys_par/)和 [NAIF 行星常数](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc)。[本片轨道表](data/Milla_Orbits.csv) 记录了来源、单位和近似方法。数量以项目采用的数据快照为准。
- **XHIP**　Anderson & Francis (2012)，[Extended Hipparcos Compilation](https://cdsarc.cds.unistra.fr/viz-bin/cat/V/137D)。星点及星座连线来自 Olaf Frohn 的 [D3-Celestial](https://github.com/ofrohn/d3-celestial)，保留[原始许可](licenses/D3-Celestial.txt)。[星表](data/sky/stars.json) 和 [星座连线](data/sky/lines.json) 随库提供。
- **Gaia EDR3**　[ESA / Gaia / DPAC](https://doi.org/10.5270/esa-1ugzkg7)。HiPS 星数密度数据由 T. Boch（CDS）制作，© CNRS / Université de Strasbourg，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。[数据源](https://alasky.cds.unistra.fr/ancillary/GaiaEDR3/density-map/) 与[原始说明](data/sky/gaia/properties)。随库保留 12 个原始 FITS 分区。

## 表面纹理

逐文件地址、大小、SHA-256、来源及是否随仓库分发，见 [textures.json](data/textures.json)。原始纹理文件保持原样，渲染时会做投影、光照和调色。

- **[Solar System Scope](https://www.solarsystemscope.com/textures/)**　INOVE，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。包括太阳、行星、地球云层与夜景、土星环和月面。仓库内的 `moon.jpg` 对应原始 `8k_moon.jpg`。
- **[Celestia Project](https://github.com/CelestiaProject/CelestiaContent/tree/85134337e37480251055615bc1a3ead763c64312)**　素材锁定在上述版本。随库提供的 13 份纹理逐一保留了[署名与许可文件](licenses/)，可按纹理文件名加 `.license` 查阅。涉及 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)、[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 和 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。
- 另有 8 份 Celestia 纹理由 [materials.py](src/materials.py) 直接从上游读取。分别为木卫二、木卫四、土卫五、土卫二、海卫八、火星和水星法线图、金星云层。作者和各项说明见 [Celestia 原始资料](https://github.com/CelestiaProject/CelestiaContent/blob/85134337e37480251055615bc1a3ead763c64312/README)。无法联网时，可按清单的 URL 和文件名自行放入 `textures/`，再用 `python render.py check` 校验。

## 文字与音乐

片名、章节与字幕提供已排版的 PNG 和生成代码。字体文件、商业录音、影片片段以及引用这些内容的终剪工程均未上传。音乐署名沿用原片，默认输出静音。原片使用陈绮贞《小步舞曲》、卢广仲《刻在我心底的名字》、The Macarons Project《Fly Me to the Moon》。如需配乐，请自行准备可使用的音频。
