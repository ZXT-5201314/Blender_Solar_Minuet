"""Small integration check. Runs in a temporary directory, no external inputs."""
from pathlib import Path
import os
import subprocess
import tempfile
import sys
import json
import shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import render as app


def main():
    app.prepare(False)
    app.check(app.DATA / "camera.npz")
    os.environ["MINUET_SCALE"] = "1"
    import cinema as c
    probe = shutil.which("ffprobe")
    with tempfile.TemporaryDirectory() as td:
        app.BUILD = Path(td)
        original_render = c.render
        # Exercise every chapter change, every named satellite, and both sides of each cut.
        starts = [round(float(l[6:]) * 0.06) for l in (app.DATA / "chapters.ffmeta").read_text(encoding="utf-8").splitlines() if l.startswith("START=")]
        times = sorted(set([0, 32969] + starts + [max(0, k - 1) for k in starts] +
                           [min(32969, k + 83) for k in starts] +
                           [round((a+b)*30) for j,n,a,b in c.PAIRS]))
        assert len(starts) == 48
        c.render = lambda k: original_render(times[k])
        app.TOTAL = len(times)
        out = app.BUILD / "smoke.mp4"
        app.encode(c, out, 0, len(times))
        if probe:
            raw = subprocess.check_output([probe, "-v", "error", "-show_streams", "-of", "json", str(out)])
            streams = json.loads(raw)["streams"]
            assert len(streams) == 1
            meta = streams[0]
            assert (meta["width"], meta["height"]) == (1920, 1080)
            assert (int(meta["nb_frames"]), meta["r_frame_rate"]) == (len(times), "60/1")
        subprocess.run([c.av.get_ffmpeg_exe(), "-v", "error", "-xerror", "-i", str(out),
                        "-f", "null", "-"], check=True)
        print(f"OK | {len(times)} samples, 48 chapters, 15 moon inserts")


if __name__ == "__main__":
    main()
