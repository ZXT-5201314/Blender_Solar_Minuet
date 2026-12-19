"""Solar Minuet V14 — render from scene data. No reference movie is read."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DATA = ROOT / "data"
BUILD = ROOT / "build"
FPS, TOTAL = 60, 32970
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(SRC))
from materials import prepare, checksum


def frames(value):
    return round(float(value) * FPS)


def options():
    p = argparse.ArgumentParser(description=__doc__)
    cmd = p.add_subparsers(dest="cmd", required=True)
    cmd.add_parser("fetch", help="Download and verify missing external textures.")
    cmd.add_parser("check", help="Verify materials and camera tables. Does not require a GPU.")
    for name in ("preview", "clip", "film"):
        c = cmd.add_parser(name)
        c.add_argument("--resolution", choices=["1080p", "4k"], default="4k" if name == "film" else "1080p")
        c.add_argument("--offline", action="store_true", help="Do not fetch any missing textures.")
        c.add_argument("--camera", type=Path, help="Optional Blender bake, e.g. build/camera.npz")
        if name == "preview":
            c.add_argument("--at", nargs="+", type=frames, default=[180, 8430, 24960], help="Times in seconds.")
        if name == "clip":
            c.add_argument("--start", type=frames, default=8160, help="Seconds from the start of the film.")
            c.add_argument("--duration", type=frames, default=660, help="Seconds to render.")
        if name == "film":
            c.add_argument("--audio", type=Path, help="An optional, already timed audio mix to mux locally.")
            c.add_argument("--restart", action="store_true", help="Render again even if verified pieces exist.")
    a = p.parse_args()
    if a.cmd == "preview" and not all(0 <= k < TOTAL for k in a.at):
        p.error("Times must round to a frame in the interval 0..32969.")
    if a.cmd == "clip" and not (0 <= a.start < a.start + a.duration <= TOTAL):
        p.error("Require 0 <= start < start + duration <= 549.5 s.")
    if a.cmd == "film" and a.audio and not a.audio.is_file():
        p.error("Audio file not found.")
    return a


def check(camera):
    import numpy as np
    from PIL import Image
    import tenth as scene

    if scene.TOTAL != TOTAL or scene.FPS != FPS or len(scene.ROWS) != 456:
        raise RuntimeError("Unexpected timeline or moon count")
    with np.load(camera, allow_pickle=False) as bake:
        for field in ("xyz", "eye", "axes", "fov", "width", "spin",
                      "refEye", "refAxes", "refWidth", "refFov"):
            a = bake[field]
            if len(a) != TOTAL or not np.isfinite(a).all():
                raise ValueError(field)
    stars, lines, constellations = scene.skycatalog()
    if len(stars) != 118216 or constellations != 88:
        raise ValueError("Check the star catalogue and line segments.")
    chapters = (DATA / "chapters.ffmeta").read_text(encoding="utf-8").count("[CHAPTER]")
    with (DATA / "Milla_Orbits.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = len(list(csv.DictReader(f)))
    if chapters != 48 or rows != 464:
        raise ValueError((chapters, rows))
    plates = list((DATA / "titles").glob("plate*.png"))
    for path in plates:
        with Image.open(path) as im:
            im.verify()
    from starfield10 import points
    bins = sum(len(a) for a in points(True))
    if len(plates) != 163 or bins != 3145728:
        raise ValueError((len(plates), bins))
    print(f"{TOTAL} frames, {chapters} chapters, {rows} orbits, {len(stars)} XHIP stars, "
          f"{bins} Gaia bins, {len(plates)} plates.")


def encode(c, destination, first, stop):
    w, h = c.dims
    tmp = destination.with_suffix(".part.mp4")
    command = [
        c.av.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "rawvideo",
        "-video_size", f"{w}x{h}", "-framerate", str(FPS), "-pixel_format", "yuv420p",
        "-i", "pipe:0", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "veryfast", "-crf", "12", "-x264-params", "aq-mode=3:aq-strength=0.82",
        "-threads", str(min(18, os.cpu_count() or 4)), "-g", "120", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-movflags", "+faststart", str(tmp)
    ]
    packed = c.ctx.simple_framebuffer((w // 4, 3 * h // 2), components=4)
    shader = c.Pass(c.shaders.planar)
    started = time.monotonic()
    try:
        with subprocess.Popen(command, stdin=subprocess.PIPE, bufsize=2**24) as ff:
            for k in range(first, stop):
                c.render(k)
                packed.use()
                c.ctx.disable(c.gl.BLEND)
                c.picture.use(0)
                shader.quad(c.mid, c.mid)
                c.ctx.enable(c.gl.BLEND)
                ff.stdin.write(packed.read(components=4, alignment=1))
                if (k - first) % 240 == 0:
                    print(f"Frame {k + 1} / {stop}   {time.monotonic() - started:.1f} s", flush=True)
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError(f"FFmpeg exited with {ff.returncode}")
        tmp.replace(destination)
    finally:
        shader.va.release()
        shader.prog.release()
        for attachment in packed.color_attachments:
            attachment.release()
        if packed.depth_attachment is not None:
            packed.depth_attachment.release()
        packed.release()
    print(destination, flush=True)


def stamp(camera, size):
    """Do not reuse segments made with another camera, renderer or set of materials."""
    h = hashlib.sha256(size.encode())
    for path in sorted([*SRC.glob("*.py"), *DATA.rglob("*"), ROOT / "render.py", camera]):
        if path.is_file():
            h.update(path.name.encode())
            h.update(checksum(path).encode())
    return h.hexdigest()[:16]


def film(c, args, camera):
    parts = BUILD / ("parts-" + stamp(camera, args.resolution))
    parts.mkdir(exist_ok=True)
    listing = ["ffconcat version 1.0"]
    for a in range(0, TOTAL, 1800):
        b = min(TOTAL, a + 1800)
        path = parts / f"{a:05}-{b:05}.mp4"
        marker = path.with_suffix(".sha256")
        if args.restart or not (path.exists() and marker.exists() and
                                marker.read_text(encoding="ascii").strip() == checksum(path)):
            encode(c, path, a, b)
            marker.write_text(checksum(path), encoding="ascii")
        else:
            print("Resume:", path.name, flush=True)
        listing.extend([f"file '{path.name}'", f"duration {(b-a) / FPS:.9f}"])
    concat = parts / "film.ffconcat"
    concat.write_text("\n".join(listing) + "\n", encoding="ascii")
    name = f"Solar_Minuet_{args.resolution}_60" + ("_music" if args.audio else "_silent")
    output = BUILD / f"{name}.mp4"
    tmp = output.with_suffix(".part.mp4")
    ff = [c.av.get_ffmpeg_exe(), "-y", "-v", "error", "-f", "concat", "-safe", "1",
          "-i", str(concat), "-f", "ffmetadata", "-i", str(DATA / "chapters.ffmeta")]
    if args.audio:
        if args.audio.resolve() in (output.resolve(), tmp.resolve()):
            raise ValueError("Use separate input and output files.")
        ff += ["-i", str(args.audio.resolve()), "-map", "2:a:0", "-af", "apad", "-c:a", "aac", "-b:a", "320k"]
    ff += ["-map", "0:v:0", "-map_metadata", "1", "-map_chapters", "1", "-c:v", "copy",
           "-t", str(TOTAL / FPS), "-movflags", "+faststart", str(tmp)]
    subprocess.run(ff, check=True)
    tmp.replace(output)
    print(output)


def main():
    args = options()
    prepare(fetch=args.cmd != "check" and not getattr(args, "offline", False))
    if args.cmd == "fetch":
        return
    camera = DATA / "camera.npz"
    if args.cmd == "check":
        return check(camera)
    if args.camera is not None:
        camera = args.camera.resolve(strict=True)
    os.environ["MINUET_CAMERA"] = str(camera)
    os.environ["MINUET_SCALE"] = "2" if args.resolution == "4k" else "1"
    BUILD.mkdir(exist_ok=True)
    import cinema as c
    if args.cmd == "preview":
        for k in args.at:
            c.render(k)
            img = c.Image.frombytes("RGB", c.dims, c.result.read(components=3, alignment=1))
            img = img.transpose(c.Image.Transpose.FLIP_TOP_BOTTOM)
            path = BUILD / f"frame_{k:05}_{args.resolution}.png"
            img.save(path, compress_level=3)
            print(path)
    elif args.cmd == "clip":
        path = BUILD / f"clip_{args.start:05}_{args.start+args.duration:05}_{args.resolution}.mp4"
        encode(c, path, args.start, args.start + args.duration)
    else:
        film(c, args, camera)


if __name__ == "__main__":
    main()
