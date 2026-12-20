"""Reproduce one V14 scale-bar shot using the bundled camera and NumPy only."""
import argparse
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import tenth as film


def trace(at, width):
    """Measure the active satellite in an orthographic shot, before labels and insets."""
    if width < 1 or not 0 <= at < film.DURATION:
        raise ValueError(f"Use a positive width and a time in [0, {film.DURATION}) seconds.")
    k = round(at * film.FPS)
    if k >= film.TOTAL or not film.HAS_BOARD[k]:
        windows = ", ".join(f"{name} [{a:g}, {b:g})" for _, name, a, b in film.PAIRS)
        raise ValueError("Select a scale-bar shot in seconds. Available shots are " + windows)

    index = int(film.pair_idx[k])
    row = film.ROWS[index]
    host = int(row["planet"])
    # localmoons returns a host's subset in the same order as the global catalogue.
    group = np.flatnonzero(film.MNUM == host)
    local_index = int(np.searchsorted(group, index))
    day = film.DAYS[k]
    offsets, anomalies = film.localmoons(day, host)
    offset = offsets[local_index]
    a, e = film.MA[index], film.ME[index]
    distance = np.linalg.norm(offset)
    # Independent radial identity for the same ellipse, before camera projection.
    np.testing.assert_allclose(distance, a * (1 - e * np.cos(anomalies[local_index])), rtol=1e-12)

    with np.load(ROOT / "data" / "camera.npz", allow_pickle=False) as camera:
        view = offset @ camera["axes"][k]
        span = camera["width"][k]
    projected = np.linalg.norm(view[:2])
    # A thought experiment with a common linear scale, separate from the V14 wide shot.
    neptune_span = 2 * film.PA[-1] * film.AU
    return {
        "frame": k, "moon": row["name"], "code": row["code"], "day": day,
        "a_km": a, "distance_km": distance, "projected_km": projected,
        "span_km": span, "separation_px": projected * width / span,
        "reference_px": a * width / neptune_span,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--at", type=float, default=169, help="Frame time in seconds, e.g. 169 or 350")
    parser.add_argument("--width", type=int, default=3840, help="Output width in pixels")
    args = parser.parse_args()
    try:
        result = trace(args.at, args.width)
    except ValueError as exc:
        parser.error(str(exc))
    print((
        "{moon} ({code})   frame {frame}   model day {day:.6f}\n"
        "Semi-major axis           {a_km:,.1f} km\n"
        "3D centre distance        {distance_km:,.1f} km\n"
        "Projected distance        {projected_km:,.1f} km\n"
        "Camera width              {span_km:,.1f} km\n"
        "Projected separation      {separation_px:.2f} px\n"
        "If 2a of Neptune filled the width, this moon's semi-major axis would span {reference_px:.4f} px."
    ).format(**result))


if __name__ == "__main__":
    main()
