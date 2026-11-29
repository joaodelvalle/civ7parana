"""Procedural terrain from layered noise. Good for test maps and as a starting
point you then edit by hand (or ask Claude to edit)."""
import numpy as np


def _value_noise(w, h, scale, rng):
    gw, gh = int(w / scale) + 3, int(h / scale) + 3
    grid = rng.random((gh, gw))
    ys, xs = np.mgrid[0:h, 0:w]
    fx, fy = xs / scale, ys / scale
    x0, y0 = fx.astype(int), fy.astype(int)
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = grid[y0, x0] * (1 - tx) + grid[y0, x0 + 1] * tx
    b = grid[y0 + 1, x0] * (1 - tx) + grid[y0 + 1, x0 + 1] * tx
    return a * (1 - ty) + b * ty


def fbm(w, h, rng, base_scale=12.0, octaves=4):
    out = np.zeros((h, w))
    amp, total, scale = 1.0, 0.0, base_scale
    for _ in range(octaves):
        out += amp * _value_noise(w, h, scale, rng)
        total += amp
        amp *= 0.5
        scale = max(1.5, scale / 2)
    return out / total


def blob_mask(w, h, blobs):
    """blobs: list of (cx, cy, rx, ry) in 0..1 map units -> 0..1 falloff mask."""
    ys, xs = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w))
    for cx, cy, rx, ry in blobs:
        d = np.sqrt(((xs / w - cx) / rx) ** 2 + ((ys / h - cy) / ry) ** 2)
        m = np.maximum(m, np.clip(1 - d, 0, 1))
    return m


def generate(w, h, seed=1, blobs=None, land_pct=40, mountain_pct=4, hill_pct=14,
             lat_top=60, lat_bottom=-60, distant_blobs=None):
    """Returns (terrain_rows, region_rows). Rows are north-first."""
    rng = np.random.default_rng(seed)
    blobs = blobs or [(0.5, 0.5, 0.42, 0.45)]
    distant_blobs = distant_blobs or []
    shape = blob_mask(w, h, blobs + distant_blobs)
    noise = fbm(w, h, rng)
    height = 0.55 * shape + 0.45 * noise * (shape > 0.02)

    land_cut = np.percentile(height, 100 - land_pct)
    land = height >= land_cut
    land[:2, :] = land[-2:, :] = False          # polar water rows
    land[:, :1] = land[:, -1:] = False

    relief = fbm(w, h, rng, base_scale=6.0, octaves=3) * 0.6 + height * 0.4
    lr = relief[land]
    mcut = np.percentile(lr, 100 - mountain_pct) if lr.size else 1
    hcut = np.percentile(lr, 100 - mountain_pct - hill_pct) if lr.size else 1

    moist = fbm(w, h, rng, base_scale=10.0, octaves=3)
    rows = []
    for r in range(h):
        lat = lat_top + (lat_bottom - lat_top) * (r / max(1, h - 1))
        row = []
        for c in range(w):
            alat = abs(lat) + (moist[r, c] - 0.5) * 16   # wobble the climate bands
            if not land[r, c]:
                near = land[max(0, r - 1):r + 2, max(0, c - 1):c + 2].any()
                row.append("." if near else "~")
                continue
            m = moist[r, c]
            if alat > 55:
                b = "t"
            elif alat < 18:
                b = "j" if m > 0.45 else "p"
            elif alat < 32:
                b = "d" if m < 0.42 else ("p" if m < 0.55 else "g")
            else:
                b = "g" if m > 0.48 else "p"
            if relief[r, c] >= mcut:
                row.append("^")
            elif relief[r, c] >= hcut:
                row.append(b.upper())
            else:
                row.append(b)
        rows.append("".join(row))

    regions = []
    if distant_blobs:
        dist = blob_mask(w, h, distant_blobs) > blob_mask(w, h, blobs)
        regions = ["".join("D" if dist[r, c] else "H" for c in range(w)) for r in range(h)]
    return rows, regions
