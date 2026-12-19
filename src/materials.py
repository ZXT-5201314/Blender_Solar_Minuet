"""Check local film materials and fetch only the unbundled Celestia maps."""
import concurrent.futures
from pathlib import Path
import hashlib
import json
import os
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
TEXTURES = ROOT / "textures"
SOURCES = json.loads((ROOT / "data/textures.json").read_text(encoding="utf-8"))
PREFIX = "https://raw.githubusercontent.com/CelestiaProject/CelestiaContent/85134337e37480251055615bc1a3ead763c64312/textures/"


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_one(name, fetch):
    record = SOURCES[name]
    if Path(name).name != name or name in (".", ".."):
        raise ValueError(name)
    path = TEXTURES / name
    if path.is_file():
        if checksum(path) == record["sha256"]:
            return
        raise ValueError(f"Changed texture: {path} (back it up before replacing it)")
    src = record["url"]
    if not fetch or record["bundled"]:
        raise FileNotFoundError(f"{path} missing. Source: {src}")
    if src != PREFIX + src[len(PREFIX):].split("/")[0] + "/" + name or not src.startswith(PREFIX):
        raise ValueError(f"Unexpected source for {name}")
    print("Downloading", name, flush=True)
    fd, tmp = tempfile.mkstemp(dir=TEXTURES, suffix=".part")
    os.close(fd)
    try:
        for attempt in range(3):
            try:
                with urllib.request.urlopen(src, timeout=45) as response:
                    body = response.read(record["bytes"] + 1)
                if len(body) != record["bytes"] or hashlib.sha256(body).hexdigest() != record["sha256"]:
                    raise OSError("Unexpected size or SHA-256")
                Path(tmp).write_bytes(body)
                os.replace(tmp, path)
                break
            except OSError as err:
                if attempt == 2:
                    raise OSError(f"Please download {src} to {path} and retry: {err}") from err
                time.sleep(1 + attempt)
    finally:
        Path(tmp).unlink(missing_ok=True)


def prepare(fetch=False):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda name: check_one(name, fetch), SOURCES))
    print(f"Textures verified: {len(SOURCES)}", flush=True)


if __name__ == "__main__":
    prepare(True)
