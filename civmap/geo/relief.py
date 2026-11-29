"""Per-hex relief statistics from ETOPO 2022 (15 arc-second, ~450 m).

Download ETOPO_2022_v1_15s_S15W060_surface.nc from NOAA NCEI into data/raw/.
"""
import h5py
import numpy as np

from .sources import DATA

ETOPO = DATA / "raw" / "ETOPO_2022_v1_15s_S15W060_surface.nc"


def hex_stats(grid):
    """{(col, game_y): dict(mean, min, max, std, p90)} using all DEM pixels within
    the hex's inscribed circle (r = hex_km/2)."""
    f = h5py.File(ETOPO, "r")
    lat, lon = f["lat"][:], f["lon"][:]
    w, s, e, n = grid.bounds()
    j0, j1 = np.searchsorted(lon, w - 0.1), np.searchsorted(lon, e + 0.1)
    i0, i1 = np.searchsorted(lat, s - 0.1), np.searchsorted(lat, n + 0.1)
    z = f["z"][i0:i1, j0:j1].astype(np.float32)
    la, lo = lat[i0:i1], lon[j0:j1]
    dlat = la[1] - la[0]
    dlon = lo[1] - lo[0]
    r_lat = grid.hex_km / 2 / 110.95
    r_lon = grid.hex_km / 2 / grid.km_per_deg_lon
    out = {}
    for y in range(grid.rows):
        for c in range(grid.cols):
            cx, cy = grid.center(c, y)
            ii0 = max(0, int((cy - r_lat - la[0]) / dlat))
            ii1 = int((cy + r_lat - la[0]) / dlat) + 1
            jj0 = max(0, int((cx - r_lon - lo[0]) / dlon))
            jj1 = int((cx + r_lon - lo[0]) / dlon) + 1
            sub = z[ii0:ii1, jj0:jj1]
            yy, xx = np.meshgrid(la[ii0:ii1], lo[jj0:jj1], indexing="ij")
            m = ((yy - cy) / r_lat) ** 2 + ((xx - cx) / r_lon) ** 2 <= 1
            v = sub[m] if m.any() else sub.ravel()
            out[(c, y)] = {"mean": float(v.mean()), "min": float(v.min()), "max": float(v.max()),
                           "std": float(v.std()), "p90": float(np.percentile(v, 90))}
    return out
