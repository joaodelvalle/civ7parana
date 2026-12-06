"""A cartographic rendering of a map project: soft biome colours, hillshaded
relief, organic coastlines, smooth rivers, forests, borders and labels.

    python -m civmap.render_pretty parana [out.png]

Uses only numpy, scipy and Pillow. Geometry matches preview.py (pointy-top
hexes, odd game rows shifted half a hex east); the hex grid is not drawn.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree

from .project import MapProject

SQRT3 = math.sqrt(3)
FONT_DIR = Path("/usr/share/fonts/truetype")

# muted, atlas-like palette
BIOME = {
    "g": (150, 176, 104),   # grassland
    "p": (196, 186, 128),   # plains
    "d": (222, 204, 150),   # desert
    "j": (92, 140, 84),     # tropical
    "t": (190, 192, 178),   # tundra
}
MOUNTAIN = (150, 138, 124)
OCEAN_DEEP = np.array([22, 52, 92])
OCEAN_SHALLOW = np.array([86, 142, 178])
LAKE = np.array([74, 128, 168])
RIVER = (64, 118, 166)
INK = (44, 36, 28)
PAPER = (236, 226, 204)
GOLD = (176, 132, 52)


def _font(size, bold=False, italic=False):
    cands = []
    if italic:
        cands.append(FONT_DIR / "google-fonts" / "Lora-Italic-Variable.ttf")
    cands += [FONT_DIR / "google-fonts" / "Lora-Variable.ttf",
              FONT_DIR / "dejavu" / ("DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf")]
    for c in cands:
        try:
            f = ImageFont.truetype(str(c), size)
            if bold and "Lora" in c.name:
                try:
                    f.set_variation_by_axes([700])
                except Exception:
                    pass
            return f
        except OSError:
            continue
    return ImageFont.load_default()


def _chaikin(pts, it=3):
    for _ in range(it):
        if len(pts) < 3:
            return pts
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            out.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        out.append(pts[-1])
        pts = out
    return pts


def _smooth_path(pts, steps=6):
    """Catmull-Rom through the points."""
    if len(pts) < 3:
        return pts
    p = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    out.append(pts[-1])
    return out


THEMES = {
    # parchment atlas
    "atlas": dict(paper=PAPER, ink=INK, ink2=(90, 74, 56), label=INK, halo=(245, 238, 222, 210),
                  frame=INK, title=INK, wonder=(110, 70, 20), region=(90, 76, 60, 170), hexes=False),
    # Civ VII look: hex tiles, dark slate and gold
    "civ": dict(paper=(16, 19, 26), ink=(214, 190, 136), ink2=(176, 160, 128), label=(248, 244, 232),
                halo=(18, 20, 26, 200), frame=(196, 164, 100), title=(222, 196, 138), wonder=(240, 206, 130),
                region=(250, 244, 228, 150), hexes=True),
}


def render(proj, out_path, r=12.0, title="Paraná", subtitle="um mapa para Civilization VII",
           n_labels=34, seed=7, style="atlas"):
    TH = THEMES[style]
    rng = np.random.default_rng(seed)
    w, h = proj.width, proj.height
    hw, vs = SQRT3 * r, 1.5 * r
    pad_x, pad_top, pad_bot = int(4.5 * r), int(9 * r), int(8 * r)
    W = int(hw * (w + 0.5) + 2 * pad_x)
    H = int(vs * (h - 1) + 2 * r + pad_top + pad_bot)

    def center(c, row):
        shift = 0.5 if (h - 1 - row) % 2 == 1 else 0.0
        return pad_x + hw * (c + 0.5 + shift), pad_top + r + vs * row

    # ---- per-pixel hex index (Voronoi of hex centres == the hexes) ----
    cells = [(c, row) for row in range(h) for c in range(w)]
    pts = np.array([center(c, row) for c, row in cells])
    yy, xx = np.mgrid[0:H, 0:W]
    hexdist, idx = cKDTree(pts).query(np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5])
    idx = idx.reshape(H, W)
    hexdist = hexdist.reshape(H, W) / r          # 0 at the centre, ~0.87-1 at the edge
    inside = (xx >= pad_x) & (xx <= pad_x + hw * (w + 0.5)) & (yy >= pad_top) & (yy <= pad_top + vs * (h - 1) + 2 * r)

    def field(fn, dtype=float):
        vals = np.array([fn(c, row) for c, row in cells], dtype=dtype)
        return vals[idx]

    layers = json.loads((proj.path / "layers" / "hexes.json").read_text(encoding="utf-8")) \
        if (proj.path / "layers" / "hexes.json").exists() else {}
    real = lambda c, row: (layers.get(f"{c},{row}") or {}).get("mean")

    ch = lambda c, row: proj.rows[row][c]
    water_hex = field(lambda c, row: ch(c, row) in ".~", bool)
    ocean_hex = field(lambda c, row: ch(c, row) == "~", bool)

    # organic coastline: blur the hex mask and threshold
    if TH["hexes"]:                              # Civ look: water follows the hexes
        water, ocean = water_hex, ocean_hex
    else:
        soft = ndimage.gaussian_filter(water_hex.astype(float), r * 0.6)
        water = soft > 0.5
        ocean = ndimage.gaussian_filter(ocean_hex.astype(float), r * 0.6) > 0.5

    # ---- relief: the real DEM (ETOPO 2022) resampled to the picture, so the
    # hillshade shows real valleys and escarpments; per-hex mean as fallback ----
    z = None
    try:
        import h5py
        from .geo.parana import GRID as g
        from .geo.relief import ETOPO
        f = h5py.File(ETOPO, "r")
        lat, lon = f["lat"][:], f["lon"][:]
        x_km = ((xx - pad_x) / hw) * g.hex_km
        y_game = (h - 1) - (yy - pad_top - r) / vs
        lon_px = g.lon_west + x_km / g.km_per_deg_lon
        lat_px = g.lat_south + (y_game + 0.5) * g.row_km / 110.95
        j0, j1 = np.searchsorted(lon, lon_px.min() - 0.05), np.searchsorted(lon, lon_px.max() + 0.05)
        i0, i1 = np.searchsorted(lat, lat_px.min() - 0.05), np.searchsorted(lat, lat_px.max() + 0.05)
        dem = f["z"][i0:i1, j0:j1].astype(np.float32)
        fi = (lat_px - lat[i0]) / (lat[1] - lat[0])
        fj = (lon_px - lon[j0]) / (lon[1] - lon[0])
        dem = ndimage.gaussian_filter(dem, 1.2)
        z = ndimage.map_coordinates(dem, [fi, fj], order=1, mode="nearest")
        z = np.maximum(z, 0)
    except Exception as e:                       # no DEM: smooth per-hex means
        print("  (sem DEM, usando médias por hex:", e, ")")
    if z is None:
        def elev(c, row):
            v = real(c, row)
            return max(0.0, v or 0.0) if ch(c, row) not in ".~" else 0.0
        z = ndimage.gaussian_filter(field(elev), r * 0.9)
    mtn = ndimage.gaussian_filter(field(lambda c, row: ch(c, row) == "^"), r * 0.6)
    z = z + mtn * 350
    px_m = g.hex_km * 1000 / hw if "g" in dir() else 7300 / hw
    gy, gx = np.gradient(ndimage.gaussian_filter(z, 0.8), px_m)
    az, alt = math.radians(315), math.radians(40)
    exag = 6.5
    slope = np.arctan(exag * np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    shade = np.clip(shade, 0, 1)
    flat = math.sin(alt)
    shade = shade / flat                         # 1.0 on flat ground

    # ---- land colours ----
    def biome(c, row):
        k = ch(c, row)
        if k == "^":
            return MOUNTAIN
        if k in ".~":
            return BIOME["g"]
        if k == "=":                     # river hex: colour of its land neighbours
            from .checks import neighbors
            for x, y in neighbors(c, row, w, h):
                if proj.rows[y][x].lower() in BIOME:
                    return BIOME[proj.rows[y][x].lower()]
            return BIOME["g"]
        return BIOME[k.lower()]
    rgb = np.zeros((H, W, 3))
    cols = np.array([biome(c, row) for c, row in cells], dtype=float)
    for k in range(3):
        rgb[..., k] = ndimage.gaussian_filter(cols[:, k][idx], r * 1.4)
    # elevation tint: higher = slightly lighter / browner
    zt = np.clip(z / 1300.0, 0, 1)[..., None]
    rgb = rgb * (1 - 0.25 * zt) + np.array([178, 160, 128]) * 0.25 * zt
    # hillshade multiply (soft)
    rgb = rgb * np.clip(0.22 + 0.78 * shade[..., None], 0.35, 1.25)

    # Distant Lands: a little paler
    distant = ndimage.gaussian_filter(field(lambda c, row: proj.regions[row][c] == "D"), r * 0.8)[..., None]
    grey = rgb.mean(axis=2, keepdims=True)
    rgb = rgb * (1 - 0.35 * distant) + (grey * 0.6 + 230 * 0.4) * 0.35 * distant

    # ---- water ----
    dist_coast = ndimage.distance_transform_edt(water) / r
    t = np.clip(dist_coast / 9.0, 0, 1)[..., None]
    sea = OCEAN_SHALLOW * (1 - t) + OCEAN_DEEP * t
    sea = sea + ndimage.gaussian_filter(rng.standard_normal((H, W)), r * 1.2)[..., None] * 4
    lake = np.broadcast_to(LAKE, rgb.shape)
    wcol = np.where(ocean[..., None], sea, lake)
    # shallow glow along shores
    glow = np.clip(1 - dist_coast / 1.1, 0, 1)[..., None] * water[..., None]
    wcol = wcol * (1 - 0.35 * glow) + np.array([160, 200, 210]) * 0.35 * glow
    rgb = np.where(water[..., None], wcol, rgb)

    if TH["hexes"]:
        # each tile slightly different and bevelled toward its edge, like the game's tiles
        jitter = rng.uniform(-1, 1, len(cells))[idx]
        bevel = np.clip((hexdist - 0.62) / 0.3, 0, 1)
        rgb = rgb * (1 + 0.035 * jitter[..., None]) * (1 - 0.09 * bevel[..., None])
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    if TH["hexes"]:
        for (c, row) in cells:
            cx, cy = center(c, row)
            poly = [(cx + r * math.cos(math.radians(60 * i - 30)), cy + r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
            wet = ch(c, row) in ".~"
            d.line(poly + [poly[0]], fill=(255, 255, 255, 26) if wet else (20, 18, 12, 52), width=1)

    # ---- forests: stippled tree dots ----
    fch = lambda c, row: proj.features[row][c] if proj.features else "."
    for (c, row) in cells:
        f = fch(c, row)
        if f not in "FRMT" or ch(c, row) in ".~=":
            continue
        cx, cy = center(c, row)
        n = 5 if f == "R" else 3
        col = (34, 74, 40, 120) if f == "R" else (52, 90, 46, 105)
        for _ in range(n):
            px, py = cx + rng.uniform(-0.8, 0.8) * r, cy + rng.uniform(-0.75, 0.75) * r
            s = r * rng.uniform(0.13, 0.22)
            d.ellipse((px - s, py - s, px + s, py + s), fill=col)

    # marsh: short blue strokes
    for (c, row) in cells:
        if fch(c, row) != "W" or ch(c, row) in ".~":
            continue
        cx, cy = center(c, row)
        for _ in range(4):
            px, py = cx + rng.uniform(-0.6, 0.6) * r, cy + rng.uniform(-0.6, 0.6) * r
            d.line((px - r * 0.25, py, px + r * 0.25, py), fill=(70, 120, 150, 150), width=max(1, int(r * 0.08)))

    # ---- coastline ink ----
    edge = water ^ ndimage.binary_erosion(water, iterations=1)
    ink = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    img.paste(Image.new("RGB", img.size, (40, 60, 72)), (0, 0), ink.point(lambda v: int(v * 0.7)))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- rivers ----
    for rv in sorted(proj.rivers, key=lambda x: x["kind"] != "minor"):
        path = [center(*t) for t in rv["path"]]
        segs, cur = [], [path[0]] if path else []
        for a, b in zip(path, path[1:]):
            if abs(a[0] - b[0]) > 3 * hw:
                segs.append(cur)
                cur = [b]
            else:
                cur.append(b)
        segs.append(cur)
        nav = rv["kind"] == "navigable"
        for s in segs:
            if len(s) < 2:
                continue
            sm = _chaikin(s, 4)
            if nav:
                d.line(sm, fill=(46, 84, 120, 255), width=int(r * 0.62), joint="curve")
                d.line(sm, fill=RIVER + (255,), width=int(r * 0.46), joint="curve")
            else:
                d.line(sm, fill=(70, 120, 160, 200), width=max(1, int(r * 0.16)), joint="curve")

    # ---- Paraná border (region H outline), dashed gold ----
    homemask = field(lambda c, row: proj.regions[row][c] == "H" or
                     (ch(c, row) in ".=" and any(proj.regions[y][x] == "H"
                      for x, y in __import__("civmap.checks", fromlist=["neighbors"]).neighbors(c, row, w, h))))
    hm = ndimage.gaussian_filter(homemask.astype(float), r * 0.7) > 0.5
    bd = hm ^ ndimage.binary_erosion(hm, iterations=2)
    near_water = ndimage.binary_dilation(water, iterations=int(r * 0.5))
    by, bx = np.nonzero(bd & ~near_water)
    border = Image.new("L", img.size, 0)
    bpx = border.load()
    for y, x in zip(by, bx):
        if ((x // int(r * 0.9)) + (y // int(r * 0.9))) % 2 == 0:
            bpx[int(x), int(y)] = 255
    border = border.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.5))
    img.paste(Image.new("RGB", img.size, (120, 60, 70)), (0, 0), border.point(lambda v: int(v * 0.85)))
    d = ImageDraw.Draw(img, "RGBA")

    def halo_text(xy, text, font, fill=None, halo=None, anchor="ls", hw_=3):
        fill = TH["label"] if fill is None else fill
        halo = TH["halo"] if halo is None else halo
        x, y = xy
        for dx in range(-hw_, hw_ + 1):
            for dy in range(-hw_, hw_ + 1):
                if dx * dx + dy * dy <= hw_ * hw_:
                    d.text((x + dx, y + dy), text, font=font, fill=halo, anchor=anchor)
        d.text((x, y), text, font=font, fill=fill, anchor=anchor)

    # ---- water names: rivers along their course, reservoirs and bays ----
    from .geo.parana import GRID as gg
    from .geo import parana_features as PF

    def lonlat_px(lon, lat):
        x = pad_x + ((lon - gg.lon_west) * gg.km_per_deg_lon / gg.hex_km) * hw
        yg = (lat - gg.lat_south) * 110.95 / gg.row_km - 0.5
        return x, pad_top + r + vs * (h - 1 - yg)

    water_ink = (36, 78, 128)

    def rotated_label(text, cx, cy, ang_deg, font, fill=water_ink, halo=(240, 246, 248, 200)):
        if ang_deg > 90:
            ang_deg -= 180
        if ang_deg < -90:
            ang_deg += 180
        tw = int(d.textlength(text, font=font)) + 12
        th = int(font.size * 1.6)
        tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                td.text((tw / 2 + dx, th / 2 + dy), text, font=font, fill=halo, anchor="mm")
        td.text((tw / 2, th / 2), text, font=font, fill=fill + (255,), anchor="mm")
        tile = tile.rotate(-ang_deg, resample=Image.BICUBIC, expand=True)
        img.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)

    f_river = _font(int(r * 1.4), italic=True)
    f_lake = _font(int(r * 1.3), italic=True)
    by_name = {}
    for rv in proj.rivers:
        if rv["kind"] == "navigable":
            by_name.setdefault(rv["name"], []).append([center(*t) for t in rv["path"]])
    for name, runs in by_name.items():
        run = max(runs, key=len)
        if len(run) < 8:
            continue
        sm = _chaikin(run, 3)
        need = d.textlength(name, font=f_river) * 1.25
        best = None                       # straightest window long enough for the name
        for i in range(len(sm)):
            for j in range(i + 1, len(sm)):
                a, b = sm[i], sm[j]
                span = math.hypot(b[0] - a[0], b[1] - a[1])
                if span < need:
                    continue
                arc = sum(math.hypot(q[0] - p_[0], q[1] - p_[1]) for p_, q in zip(sm[i:j], sm[i + 1:j + 1]))
                score = arc / span + abs((i + j) / 2 - len(sm) / 2) / len(sm) * 0.3
                if best is None or score < best[0]:
                    best = (score, a, b)
                break
        if best is None:
            continue
        _, a, b = best
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        nx, ny = -(b[1] - a[1]), b[0] - a[0]
        nl = math.hypot(nx, ny) or 1
        off = r * 0.95                      # beside the river, not on it
        cx, cy = (a[0] + b[0]) / 2 + nx / nl * off, (a[1] + b[1]) / 2 + ny / nl * off
        rotated_label("Rio " + name, cx, cy, ang, f_river)

    # the Paraná itself is open water now: label it along its real course
    for (lo1, la1), (lo2, la2) in [((-53.95, -23.35), (-54.2, -23.95)), ((-52.55, -21.85), (-52.95, -22.2))]:
        a, b = lonlat_px(lo1, la1), lonlat_px(lo2, la2)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        rotated_label("Rio Paraná", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, ang, _font(int(r * 1.7), italic=True),
                      fill=(240, 246, 250), halo=(30, 70, 110, 170))
    for name, (river, pts_, _w) in PF.RESERVOIRS.items():
        lo = sum(p_[0] for p_ in pts_) / len(pts_)
        la = sum(p_[1] for p_ in pts_) / len(pts_)
        x, y = lonlat_px(lo, la)
        rotated_label(name, x, y + r * 1.6, 0, f_lake)
    for name, (pts_, _w) in PF.BAYS.items():
        if "Paranaguá" not in name and "Guaratuba" not in name and "Babitonga" not in name:
            continue
        lo = sum(p_[0] for p_ in pts_) / len(pts_)
        la = sum(p_[1] for p_ in pts_) / len(pts_)
        x, y = lonlat_px(lo, la)
        rotated_label(name, x + r * 4.5, y + r * 1.2, 0, f_lake, fill=(240, 246, 250), halo=(30, 70, 110, 150))

    # ---- region names ----
    big = _font(int(r * 2.1), italic=True)
    for name, (lon, lat) in {"SÃO PAULO": (-49.6, -22.45), "SANTA CATARINA": (-50.4, -26.85),
                             "MATO GROSSO DO SUL": (-54.3, -22.35), "PARAGUAY": (-54.95, -25.05),
                             "MISIONES": (-54.15, -26.6), "OCEANO ATLÂNTICO": (-48.05, -26.95)}.items():
        best, bd2 = None, 1e9
        for key, v in layers.items():
            dd = (v["lon"] - lon) ** 2 + (v["lat"] - lat) ** 2
            if dd < bd2:
                best, bd2 = key, dd
        if best is None:
            continue
        c, row = map(int, best.split(","))
        x, y = center(c, row)
        spaced = " ".join(name)
        col = (40, 70, 110, 200) if "OCEANO" in name else TH["region"]
        if "OCEANO" in name:
            d.text((x, y), spaced, font=big, fill=(200, 220, 235, 190), anchor="mm")
        else:
            halo_text((x, y), spaced, big, fill=col, halo=(TH["halo"][:3] + (110,)), anchor="mm", hw_=2)

    # ---- wonders ----
    wonder_boxes = []
    star = _font(int(r * 1.15), italic=True)
    for wd in (proj.settings.get("wonders") or []):
        c, row = wd["at"]
        x, y = center(c, row)
        pts_ = []
        for i in range(10):
            a = math.radians(-90 + 36 * i)
            rr = r * (0.75 if i % 2 == 0 else 0.32)
            pts_.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        d.polygon(pts_, fill=GOLD + (255,), outline=(90, 60, 20, 255))
        halo_text((x + r * 0.9, y + r * 1.05), wd["name"], star, fill=TH["wonder"], anchor="ls", hw_=2)
        wonder_boxes.append((x - r, y - r, x + r * 1.2 + d.textlength(wd["name"], font=star), y + r * 1.4))

    # ---- cities ----
    cities = sorted(proj.cities, key=lambda c: -c.get("pop", 0))
    home = [c for c in cities if proj.regions[c["hex"][1]][c["hex"][0]] == "H"][:n_labels]
    others = [c for c in cities if proj.regions[c["hex"][1]][c["hex"][0]] != "H"][:8]
    boxes = list(wonder_boxes)                   # occupied label/marker boxes

    def free(b):
        return all(b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3] for o in boxes)

    f_cap = _font(int(r * 1.8), bold=True)
    f_big = _font(int(r * 1.45))
    f_small = _font(int(r * 1.15))
    shown = 0
    for c in home + others:
        x, y = center(*c["hex"])
        cap = c["name"] == "Curitiba"
        font = f_cap if cap else (f_big if c.get("pop", 0) > 150000 else f_small)
        s_ = r * (0.5 if cap else 0.34)
        marker = (x - s_ - 2, y - s_ - 2, x + s_ + 2, y + s_ + 2)
        if not free(marker):
            continue
        tw = d.textlength(c["name"], font=font)
        th = font.size
        gap = s_ + r * 0.35
        options = [  # (anchor point, anchor, box)
            ((x + gap, y), "lm", (x + gap - 3, y - th * 0.6, x + gap + tw + 3, y + th * 0.6)),
            ((x - gap, y), "rm", (x - gap - tw - 3, y - th * 0.6, x - gap + 3, y + th * 0.6)),
            ((x, y - gap), "ms", (x - tw / 2 - 3, y - gap - th * 1.05, x + tw / 2 + 3, y - gap + 3)),
            ((x, y + gap), "mt", (x - tw / 2 - 3, y + gap - 3, x + tw / 2 + 3, y + gap + th * 1.05)),
        ]
        spot = next((o for o in options if free(o[2])), None)
        if spot is None and not cap:
            continue
        spot = spot or options[0]
        if cap:
            d.rectangle((x - s_, y - s_, x + s_, y + s_), fill=(150, 30, 40, 255), outline=(255, 255, 255, 255), width=2)
        else:
            d.ellipse((x - s_, y - s_, x + s_, y + s_), fill=(30, 26, 22, 255), outline=(255, 250, 235, 255), width=2)
        halo_text(spot[0], c["name"], font, anchor=spot[1])
        boxes.append(marker)
        boxes.append(spot[2])
        shown += 1

    # ---- frame, title, scale, compass ----
    mx0, my0 = pad_x - 6, pad_top - 6
    mx1, my1 = int(pad_x + hw * (w + 0.5)) + 6, int(pad_top + vs * (h - 1) + 2 * r) + 6
    INK_ = TH["ink"]
    out = Image.new("RGB", img.size, TH["paper"])
    clip = Image.new("L", img.size, 0)
    ImageDraw.Draw(clip).rectangle((mx0 + 6, my0 + 6, mx1 - 6, my1 - 6), fill=255)
    out.paste(img, (0, 0), clip)
    d = ImageDraw.Draw(out, "RGBA")
    d.rectangle((mx0, my0, mx1, my1), outline=TH["frame"], width=3)
    d.rectangle((mx0 - 7, my0 - 7, mx1 + 7, my1 + 7), outline=TH["frame"], width=1)
    if TH["hexes"]:                              # gold corner diamonds
        for (qx, qy) in ((mx0, my0), (mx1, my0), (mx0, my1), (mx1, my1)):
            k = r * 0.9
            d.polygon([(qx, qy - k), (qx + k, qy), (qx, qy + k), (qx - k, qy)], fill=TH["frame"], outline=TH["paper"])
        ty = pad_top * 0.46
        for side in (-1, 1):                     # rules either side of the title
            x0 = W / 2 + side * r * 13
            d.line((x0, ty, x0 + side * r * 22, ty), fill=TH["frame"], width=2)
            d.polygon([(x0 + side * r * 22, ty - r * 0.4), (x0 + side * r * 22.6, ty),
                       (x0 + side * r * 22, ty + r * 0.4)], fill=TH["frame"])

    ft = _font(int(r * 4.4), bold=True)
    fs = _font(int(r * 1.8), italic=True)
    d.text((W / 2, pad_top * 0.46), title.upper(), font=ft, fill=TH["title"], anchor="mm")
    d.text((W / 2, pad_top * 0.80), subtitle, font=fs, fill=TH["ink2"], anchor="mm")

    # scale bar (km per hex from the grid)
    km_per_hex = (proj.settings.get("hexKm") or 7.3)
    bar_km = 100
    bar_px = bar_km / km_per_hex * hw
    bx0, by0 = mx0 + r * 2.5, my1 - r * 2.5
    for i in range(4):
        x0 = bx0 + i * bar_px / 4
        d.rectangle((x0, by0, x0 + bar_px / 4, by0 + r * 0.45), fill=INK_ if i % 2 == 0 else (250, 245, 232), outline=INK_)
    fl = _font(int(r * 0.95))
    halo_text((bx0, by0 - r * 0.4), "0", fl, anchor="ms", hw_=2)
    halo_text((bx0 + bar_px, by0 - r * 0.4), f"{bar_km} km", fl, anchor="ms", hw_=2)

    # compass
    cx, cy, cr = mx1 - r * 3.2, my0 + r * 3.6, r * 1.8
    d.polygon([(cx, cy - cr), (cx + cr * 0.32, cy), (cx, cy + cr * 0.25), (cx - cr * 0.32, cy)], fill=INK_)
    d.polygon([(cx, cy + cr), (cx + cr * 0.32, cy), (cx, cy - cr * 0.25), (cx - cr * 0.32, cy)], fill=(250, 245, 232), outline=INK_)
    halo_text((cx, cy - cr - r * 0.3), "N", _font(int(r * 1.3), bold=True), anchor="ms", hw_=2)

    # legend
    fl2 = _font(int(r * 1.2))
    lx, ly = mx0 + 2, my1 + r * 3.2
    items = [("rect", (150, 30, 40), "capital"), ("dot", (30, 26, 22), "cidade"),
             ("star", GOLD, "maravilha natural"), ("line", RIVER, "rio navegável"),
             ("dash", (120, 60, 70), "divisa do Paraná"), ("pale", (215, 210, 196), "Terras Distantes")]
    x = lx
    for kind, col, label in items:
        s = r * 0.55
        y = ly
        if kind == "rect":
            d.rectangle((x, y - s, x + 2 * s, y + s), fill=col)
        elif kind == "dot":
            d.ellipse((x, y - s, x + 2 * s, y + s), fill=col, outline=(255, 250, 235), width=2)
        elif kind == "star":
            pts_ = [(x + s + s * 1.2 * (1 if i % 2 == 0 else 0.45) * math.cos(math.radians(-90 + 36 * i)),
                     y + s * 1.2 * (1 if i % 2 == 0 else 0.45) * math.sin(math.radians(-90 + 36 * i))) for i in range(10)]
            d.polygon(pts_, fill=col)
        elif kind == "line":
            d.line((x, y, x + 2.6 * s, y), fill=col, width=int(r * 0.45))
        elif kind == "dash":
            for k in range(3):
                d.line((x + k * s, y, x + k * s + s * 0.6, y), fill=col, width=3)
        elif kind == "pale":
            d.rectangle((x, y - s, x + 2.6 * s, y + s), fill=col, outline=(150, 140, 120))
        d.text((x + 3.2 * s, y), label, font=fl2, fill=INK_, anchor="lm")
        x += 3.2 * s + d.textlength(label, font=fl2) + r * 2.6
    note = "Relevo: NOAA ETOPO 2022 · Rios: WWF HydroRIVERS · Municípios: IBGE · Natural Earth"
    d.text((mx0 + 2, ly + r * 2.6), note, font=_font(int(r * 0.95), italic=True), fill=TH["ink2"], anchor="lm")

    out.save(out_path, optimize=True)
    return out_path


if __name__ == "__main__":
    key = sys.argv[1] if len(sys.argv) > 1 else "parana"
    style = sys.argv[3] if len(sys.argv) > 3 else "atlas"
    dst = sys.argv[2] if len(sys.argv) > 2 else f"build/{key}-map-{style}.png"
    p = MapProject.load(key)
    print(render(p, dst, style=style))
