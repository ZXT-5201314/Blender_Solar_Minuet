# 轨道传播、相机投影与渲染管线

[项目首页](../README.md) · [输入数据与参考面](../SOURCES.md) · [帧级复算脚本](trace_frame.py)

## 1. 时间轴与求解器

[render.py](../render.py) 将输入秒数转换为零基帧号 `k = round(seconds × 60)`。有效帧号为 `0…32969`，Blender 对应帧为 `k + 1`。[tenth.py](../src/tenth.py) 对已有的摄影与模拟时间序列重采样。`T[k]` 表示影片秒数，`DAYS[k]` 表示相对 J2000 的模拟日数。整条时间线的模型日范围为 −4.9 至 6,150.12，局部速率随镜头改变。

### 行星

[orbits.py](../src/orbits.py) 保存原始参数，[voyage.py](../src/voyage.py) 的 `planets(days)` 负责传播。设 `d = DAYS[k]`，根数表中的角度为度，角速度为度每儒略世纪。

```math
M_p(d) = \frac{\pi}{180}\left[L_0-\varpi_0 + \frac{d}{36525}(\dot L-\dot\varpi)\right]
```

`PLANES` 以 `a, e, I, Ω, ω = ϖ − Ω` 构建固定椭圆。位置数组 `XYZ` 的形状为 `(32970, 9, 3)`。第 0 个天体为日心原点，第 1 至 8 个天体为行星，单位 km。

### 卫星

`localmoons(days, j)` 按母星 `j` 筛选轨道。每条记录单独使用历元 `d₀`、初始平近点角 `M₀` 和周期 `P`。下式的角度均为弧度。

```math
M_s(d) = M_0 + \frac{2\pi}{P}(d-d_0), \qquad M=E-e\sin E
```

`solve()` 把平近点角归一到 `[−π, π)`，设初值 `E₀ = M + e sin M`，执行 7 次牛顿迭代。

```math
E_{n+1}=E_n-\frac{E_n-e\sin E_n-M}{1-e\cos E_n}
```

令 `u` 为指向近心点的单位向量，`v` 为沿轨道运动方向与其正交的单位向量。`axes_ell()` 在各自参考面内计算基底，`ORIENT` 将向量旋转到 J2000 黄道坐标系。`SAT` 缓存每颗卫星的三个三维向量 `(−ea u, a u, a√(1−e²) v)`，形状为 `(456, 3, 3)`。

```math
\Delta\mathbf r = a(\cos E-e)\mathbf u + a\sqrt{1-e^2}\sin E\,\mathbf v,
\qquad \mathbf r_s = \mathbf r_p + \Delta\mathbf r
```

黄道面记录直接使用单位矩阵。赤道面记录使用母星极向。拉普拉斯面记录使用每一行的 `ref_ra` 和 `ref_dec`。以极向赤经 `α`、赤纬 `δ` 为例，`pole()` 先在 ICRF 赤道基底上求出三个方向，再用黄赤交角旋转到黄道基底。

```math
\mathbf z=(\cos\delta\cos\alpha,\cos\delta\sin\alpha,\sin\delta),\quad
\mathbf x=(-\sin\alpha,\cos\alpha,0),\quad
\mathbf y=\mathbf z\times\mathbf x
```

[参考面统计与特例](../SOURCES.md#3-天然卫星)包括天王星反向极、月球平均轨道和土星 B 环内的小卫星。轨道采用独立的平均椭圆近似，不含相互引力积分、进动和光行时修正。按观测日期计算高精度星历可使用 [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/)。

## 2. 场景数据与相机缓存

[blender_scene.py](../src/blender_scene.py) 使用 `1 BU = 100000 km`。场景原点随镜头目标平移，减小大尺度世界坐标相减引入的精度损失。Blender 的关键帧曲线导出为 [camera.npz](../data/camera.npz)。以下 `F = 32970`，向量最后一维均按 `x, y, z` 排列。

| 数组 | 形状 | 类型 | 约定 |
| --- | --- | --- | --- |
| `xyz` | `(F, 9, 3)` | float64 | 太阳与行星相对场景原点的位置，km |
| `eye`、`refEye` | `(F, 3)` | float64 | 主相机与日心参考相机的位置，km |
| `axes`、`refAxes` | `(F, 3, 3)` | float32 | 三列为相机局部轴，世界差向量按行向量右乘该矩阵 |
| `width`、`refWidth` | `(F,)` | float64 | 视场宽度参数，km |
| `fov`、`refFov` | `(F,)` | float64 | 水平视场角，° |
| `spin` | `(F, 9)` | float64 | 太阳与行星的自转角，rad |

[cinema.py](../src/cinema.py) 读取缓存并计算相机空间坐标。`PASS` 为 0 时采用主相机，为 1 时采用参考相机，中间段分别计算两套投影并混合。透视镜头使用 `f = W / (2 tan(FOV / 2))`，`W` 为视口宽度，视场角先转为弧度。

## 3. 正交投影的数值验证

`HAS_BOARD[k]` 为真时，卫星系统主图使用正交投影。母星与卫星的相对位移消去共同的平移项，得出中心间距。左侧独立特写和带光晕的标记不参与此计算。

```math
\mathbf q=\Delta\mathbf r\,\mathrm{axes}[k],\qquad
s_{\rm px} = \frac{W_{\rm px}}{\mathrm{width}[k]}\sqrt{q_x^2+q_y^2}
```

[trace_frame.py](trace_frame.py) 调用原求解器，检查 `‖Δr‖ = a(1 − e cos E)`，读取随库相机并投影。可在仓库根目录执行以下命令。

```bash
python docs/trace_frame.py --at 169 --width 3840
python docs/trace_frame.py --at 169 --width 1920
python docs/trace_frame.py --at 350 --width 3840
```

| 对象 | `k` | 模型日 | 三维中心距 / km | 投影中心距 / km | 画宽 / px | 中心间距 / px |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 木卫一 Io | 10140 | 1323.748438 | 420,549.7 | 192,145.6 | 3840 | 198.60 |
| 木卫一 Io | 10140 | 1323.748438 | 420,549.7 | 192,145.6 | 1920 | 99.30 |
| 海卫一 Triton | 21000 | 1358.597461 | 354,800.0 | 347,871.6 | 3840 | 1203.22 |

![第 10140 帧，1920 × 1080 正交投影与木卫一标记](io.png)

原始 PNG 以左上角为原点。木星中心约在 `(1113, 547)`，木卫一标记中心约在 `(1043, 617)`。取整数像素后两点相距约 99 px。图中 500,000 km 的标尺长度约为 `1920 × 500000 / 3715130 = 258.4 px`。

`--at` 只接受 15 段正交镜头内的时刻。传入远景时刻会打印可用区间，避免把透视投影或显示映射当成线性比例尺。脚本最后一行用海王星轨道长轴构造统一比例的参考值，与该帧的实际中心间距分开计算。

### 求解器残差

以下代码在第 10140 帧对全部 456 条卫星轨道检查开普勒方程残差与归一化径向误差。两项误差只描述数值自洽性，不代表模型相对于实测星历的精度。

```python
import sys
import numpy as np

sys.path.insert(0, "src")
import tenth as t

d = t.DAYS[10140]
M = np.deg2rad(t.MM) + (d - t.M0) * (2 * np.pi / t.MP)
m = (M + np.pi) % (2 * np.pi) - np.pi
E = t.solve(M, t.ME)
r = np.linalg.norm(t.pos(E, t.SAT), axis=-1)
err_M = np.max(np.abs(E - t.ME * np.sin(E) - m))
err_r = np.max(np.abs(r / t.MA - (1 - t.ME * np.cos(E))))
print(err_M, err_r)
assert len(r) == 456 and err_M < 1e-12 and err_r < 1e-12
```

Python 3.12、NumPy 2.3.5 下，该帧的最大方程残差约为 `4.44 × 10⁻¹⁶ rad`，最大归一化径向误差约为 `5.55 × 10⁻¹⁶`。不同数学库的末位舍入可能略有差异。

## 4. 远景尺度与轨迹绘制

`tenth.XYZ` 保留日心计算坐标。`WANDER` 按时间和行星应用 `MULTIPLIER`，`cinema.py` 将二者之差加到用于显示的行星位置。飞行镜头另以 `1.77 AU/年` 沿固定方向平移太阳。该参数服务于镜头中的轨迹展示，不能用来推算太阳绕银心的实际速度。

[`families14.Companions.prepare()`](../src/families14.py) 在转场和远景中为每组卫星计算目标投影半径。以下为木星至海王星的初始映射，单位为 1920 像素画宽下的逻辑像素。`a_max` 在每个母星系统内单独求取。

```math
u=\frac{\ln(1+a/K)}{\ln(1+a_{\max}/K)},\qquad
R_{\rm target}=B(0.64u+0.36u^{0.43})
```

| 母星 | `K` / km | `B` / 逻辑像素 |
| --- | ---: | ---: |
| 木星 | 460,000 | 92 |
| 土星 | 530,000 | 102 |
| 天王星 | 185,000 | 79 |
| 海王星 | 163,000 | 84 |

地球和火星使用幂律 `B(a/a_max)^0.78`，`B` 分别为 31 和 34。以上参数决定初始目标值。实际投影还受相机距离、转场权重和结尾合景系数影响。

- **轨道几何**　对单条轨道的三组基向量使用同一个显示倍率，保留偏心率和相位。不同轨道之间的距离比例在远景中会变化。
- **相机连续性**　`rigid_poses()` 保持相邻旋转四元数的符号连续。切换相机时按对数半径插值，`R = exp((1−u) log R₁ + u log R₂)`，此处 `u` 表示转场进度。
- **轨迹密度**　`Companions.draw()` 以 `(1 + 0.55n / max(12, R))^−0.64` 计算密度衰减，`n` 为该组卫星数，`R` 为最大显示半径。光点、线条和曳尾分别计算权重。绘制完整轨道使用 256 段，短曳尾使用 32 段。
- **背景曝光**　`dim_stars()` 为六个卫星系统传入局部衰减参数，作用于背景恒星片元。恒星方向保持不变，显示亮度随位置和镜头调整。

## 5. GPU 合成与编码

[cinema.py](../src/cinema.py) 通过 ModernGL 创建独立的 OpenGL 3.3 上下文。中间颜色纹理采用四通道半精度浮点格式。`MINUET_SCALE` 由命令行入口按 1080p 或 4K 设置为 1 或 2。

| 阶段 | 实现 |
| --- | --- |
| 天球 | [movement6.py](../src/movement6.py) 将星表转换为方向与颜色属性。[starfield10.py](../src/starfield10.py) 解码 Gaia 密度单元，以高斯点扩散叠加星带。 |
| 球面与环带 | [light5.py](../src/light5.py) 与 [cinema_shaders.py](../src/cinema_shaders.py) 提供球面着色逻辑。[uranus.py](../src/uranus.py) 求视线与环平面交点，结合倾角、像素宽度和光学厚度计算覆盖率。 |
| 太阳 | [solar9.py](../src/solar9.py) 在共转坐标系内生成黑子。[filament13.py](../src/filament13.py) 对日珥体积沿视线最多采样 192 步，累积透过率与自发光。 |
| 卫星与标注 | [families14.py](../src/families14.py) 负责点、轨迹和曳尾。[lens10.py](../src/lens10.py) 生成放大视图，[labels10.py](../src/labels10.py) 与 [plates10.py](../src/plates10.py) 处理标注及字卡。 |
| 银河系外观 | [galactic10.py](../src/galactic10.py) 使用固定随机种子和 474,000 个程序化粒子。各层数据来源与采样方式见[星图说明](../SOURCES.md#4-恒星星座与银河)。 |

[`render.py`](../render.py) 将帧缓冲读回后送入 FFmpeg。编码参数为 `libx264`、`yuv420p`、`CRF 12`、`preset veryfast`。全片分为 18 个 1,800 帧分段与 1 个 570 帧分段。拼接时复制视频流，并写入 [FFmetadata 章节](../data/chapters.ffmeta)。指定 `--audio` 时将用户提供的混音转为 AAC 320 kbit/s，按画面总时长补静音或截断。

`stamp()` 对分辨率、`src/*.py`、`data/` 文件、入口脚本和指定相机文件生成缓存标识。分段文件需通过旁边的 `.sha256` 校验才会复用。纹理单独按 [textures.json](../data/textures.json) 核验。显卡驱动和编码器版本不在缓存标识内，切换环境后如需全量重算，可使用 `--restart`。

## 6. 验证与修改

在仓库根目录执行，依赖安装见[本地渲染](../README.md#本地渲染)。

```bash
python render.py fetch
python render.py check
python tests/smoke.py
```

- `fetch` 校验 33 份纹理，缺失的外部文件从固定版本地址下载。
- `check` 无需创建 GPU 上下文。检查相机数组长度和有限值、星表条数、星座数量、轨道及章节数量、163 张字卡与 Gaia 精细网格。
- [smoke.py](../tests/smoke.py) 需要 OpenGL。采样章节切换前后、15 个卫星特写中点及首尾帧，共 159 个不同帧号，在临时目录编码并解码。若系统提供 `ffprobe`，额外验证帧数、帧率和分辨率。

修改轨道参数或相机生成逻辑后，按[工程重建步骤](../README.md#重建-blender-工程)重新导出相机。代码文件名中的数字沿用制作版本，V14 入口会导入多个早期模块。最终帧率和总帧数以 `tenth.FPS`、`tenth.TOTAL` 与 `render.py` 为准。

常规渲染直接使用 [预排版 PNG](../data/titles/)。如需重新生成字卡，准备 [plates4.py](../src/plates4.py) 中的字体及 `timesbi.ttf`，设置 `MINUET_FONTS` 指向字体目录后执行 `python src/plates10.py`。此操作会重写现有字卡。
