# 太阳系 · 小步舞曲　Solar Minuet

木星绕着太阳走的时候，身边那一小团光点也在各自绕行。把镜头再拉远一些，八颗行星和它们的卫星，又跟着太阳一起穿行在银河里。

![太阳系合景，八颗行星和随行的卫星群](docs/ensemble.png)

**V14 · Milla**　9 分 09.5 秒　·　4K 60 fps　·　48 个章节

[技术简介](docs/technical.md)　·　[轨道数据表](data/Milla_Orbits.csv)　·　[素材来源与署名](SOURCES.md)

## 先渲染一张图

下载 [源码 ZIP](https://github.com/ZXT-5201314/Blender_Solar_Minuet/archive/refs/heads/main.zip) 并解压，或用 Git 克隆仓库。以下命令在项目根目录运行，示例环境为 Windows PowerShell、Python 3.12 和支持 OpenGL 3.3 的显卡。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe render.py preview --at 416.4
```

打开 `build/frame_24984_1080p.png`，就能看到上面的合景。首次运行会从 Celestia 的公开仓库取回 8 份外部纹理，逐一校验 SHA-256。其余 25 份纹理、星表、镜头和字卡已随仓库提供。已有 Python 环境的读者可以把下面的 `python` 换成自己的解释器路径。使用上面的虚拟环境，可以先运行这一行，后续命令就会沿用它。

```powershell
.\.venv\Scripts\Activate.ps1
```

如果 PowerShell 限制脚本执行，直接沿用上面的 `.\.venv\Scripts\python.exe` 即可。

## 从一个镜头到整部片子

```powershell
# 先准备并检查所有输入，已经下载过的纹理会直接复用
python render.py fetch
python render.py check

# 地月、木卫一、天王星环、日珥、银河系
python render.py preview --at 3 169 278.72 393.5 442 --offline

# 从火星转向木星，从第 136 秒开始，渲染 11 秒
python render.py clip --start 136 --duration 11 --resolution 1080p

# 全片，默认 3840 × 2160、每秒 60 帧
python render.py film

# 或以较低分辨率输出全片
python render.py film --resolution 1080p
```

输出都在 `build/`。全片每 30 秒保存一段。中途停止后再运行相同命令，会校验并跳过已完成的分段。用 `--restart` 可强制重算。合并时请为分段和最终文件同时留出空间。

仓库不含成片、配乐或本机字体文件。默认输出无声画面，保留章节。若有自己可使用、已对齐时间线的配乐，可在本机运行 `python render.py film --audio "my-mix.wav"`。原片音乐信息保留在片尾署名中。

## 想改三维场景

仓库内的 [相机数据](data/camera.npz) 已从 Blender 导出，可以直接用 Python 渲染。如果希望查看三维模型、轨道及镜头曲线，先运行 `python render.py fetch`，再用 Blender 5.3.1 执行下列命令。若 Blender 不在 PATH 中，请使用本机可执行文件路径。

```powershell
blender --background --factory-startup --python-exit-code 1 --python src/blender_scene.py
python render.py preview --camera build/camera.npz --at 169 416.4
```

第一条命令生成 `build/Solar_Minuet.blend` 和 `build/camera.npz`。工程内有日心摄影、太阳巡航两个可编辑场景。改过工程后请另存，再次生成会重写这两个文件。要把新的镜头带进合成，请先修改镜头生成代码、重建场景，再用 `--camera` 指定新数据。直接在 Blender 里修改并保存工程，不会自动更新相机数据。

影片中的星空、曳尾、群卫显隐与文字由 [OpenGL 合成程序](src/cinema.py) 逐帧绘制。Blender 自带的渲染按钮只显示三维底层。[技术简介](docs/technical.md) 列出了主要代码入口及自检方法。
