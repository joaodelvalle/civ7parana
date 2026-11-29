"""Build maps/parana/ from real geodata.

  python -m civmap.geo.parana          (or: python civmap.py parana)

Layers written to maps/parana/layers/ (JSON, keyed by "col,row" of terrain.txt):
  hexes.json   per hex: lon, lat, admin code, zone (home/strip/frame/water)
  rivers.json  river polylines as hex sequences
  cities.json  real place names with their hex, in priority order
"""
import json
from collections import deque

from shapely.geometry import Point

from ..project import MAPS_DIR, MapProject, DEFAULT_SETTINGS
from . import cities as citydata
from . import sources
from .grid import HexGrid

GRID = HexGrid(cols=112, rows=92, hex_km=7.3, lon_west=-55.55, lat_south=-27.25)
STRIP = 9            # playable hexes of neighbouring land beyond Paraná
HOME = "BR-PR"
RIVER_NAMES_NE = ["Paraná", "Paranapanema", "Ivaí", "Ribeira", "Tietê", "Ivinheima"]


def classify(grid):
    adm = {k: (n, sources.prepared(g)) for k, (n, g) in sources.admin1().items()}
    lakes = [(n, sources.prepared(g)) for n, g in sources.lakes()]
    cells = {}
    for y in range(grid.rows):
        for c in range(grid.cols):
            lon, lat = grid.center(c, y)
            pt = Point(lon, lat)
            code = None
            for k, (_, g) in adm.items():
                if g.contains(pt):
                    code = k
                    break
            lake = next((n or "lake" for n, g in lakes if g.contains(pt)), None)
            cells[(c, y)] = {"lon": round(lon, 4), "lat": round(lat, 4), "admin": code, "lake": lake}
    return cells


def zones(grid, cells):
    """home = Paraná land, strip = neighbouring land within STRIP hexes, frame = the rest."""
    dist = {}
    q = deque()
    for k, v in cells.items():
        if v["admin"] == HOME and not v["lake"]:
            dist[k] = 0
            q.append(k)
    while q:
        k = q.popleft()
        for n in grid.neighbors(*k):
            if n not in dist:
                dist[n] = dist[k] + 1
                q.append(n)
    for k, v in cells.items():
        if v["admin"] is None:
            v["zone"] = "sea"
        elif v["lake"]:
            v["zone"] = "lake"
        elif v["admin"] == HOME:
            v["zone"] = "home"
        elif dist.get(k, 99) <= STRIP:
            v["zone"] = "strip"
        else:
            v["zone"] = "frame"
        v["distHome"] = dist.get(k, 99)


def rasterize_line(grid, geom, step_km=1.5):
    """Ordered list of hexes along a (multi)line, consecutive duplicates removed."""
    lines = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    out = []
    for ln in lines:
        seq = []
        n = max(2, int(ln.length * 111 / step_km))
        for i in range(n + 1):
            p = ln.interpolate(i / n, normalized=True)
            h = grid.to_hex(p.x, p.y)
            if h and (not seq or seq[-1] != h):
                seq.append(h)
        if len(seq) > 1:
            out.append(seq)
    return out


def build_cities(grid):
    out, seen = [], set()

    def add(name, lon, lat, country):
        h = grid.to_hex(lon, lat)
        if not h or name in seen:
            return
        lo0, la0, lo1, la1 = grid.bounds()
        if not (lo0 <= lon <= lo1 and la0 <= lat <= la1):
            return
        seen.add(name)
        out.append({"name": name, "hex": list(h), "lon": round(lon, 4), "lat": round(lat, 4), "where": country})

    mun = {uf: {m[0]: m for m in sources.municipalities(uf)} for uf in ("41", "35", "42", "50")}
    for name in citydata.PR_PRIORITY:
        m = mun["41"].get(name)
        if m:
            add(name, m[1], m[2], "PR")
        else:
            print("  aviso: município não encontrado:", name)
    for uf, names in citydata.NEIGHBOR_PRIORITY.items():
        for name in names:
            m = mun[uf].get(name)
            if m:
                add(name, m[1], m[2], uf)
    for name, lon, lat in citydata.FOREIGN:
        add(name, lon, lat, "PY/AR")
    # fallback: every remaining municipality inside the map
    for uf in ("41", "35", "42", "50"):
        for name, lon, lat, _ in sorted(mun[uf].values()):
            add(name, lon, lat, uf)
    return out


def to_rows(grid, fn):
    """fn(col, game_y) -> char; returns terrain.txt rows (north first)."""
    return ["".join(fn(c, y) for c in range(grid.cols)) for y in reversed(range(grid.rows))]


def build():
    g = GRID
    print(f"Grade {g.cols}x{g.rows}, {g.hex_km} km/hex, bounds={tuple(round(v, 2) for v in g.bounds())}")
    cells = classify(g)
    zones(g, cells)

    rivers = {}
    ne = sources.ne_rivers()
    for name in RIVER_NAMES_NE:
        if name in ne:
            rivers[name] = rasterize_line(g, ne[name])

    cities = build_cities(g)

    # ---- terrain (placeholder relief until the DEM is in) ----
    def is_water(k):
        return cells[k]["zone"] in ("sea", "lake")

    def tile(c, y):
        k = (c, y)
        z = cells[k]["zone"]
        if z in ("sea", "lake"):
            near_land = any(not is_water(n) for n in g.neighbors(c, y))
            return "." if (near_land or z == "lake") else "~"
        if z == "frame":
            return "^"
        return "p"

    def region(c, y):
        z = cells[(c, y)]["zone"]
        return {"home": "H", "strip": "D"}.get(z, "-")

    path = MAPS_DIR / "parana"
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))
    old = path / "map.json"
    if old.exists():
        settings.update(json.loads(old.read_text(encoding="utf-8")))
    settings.update({
        "name": "Paraná", "description": "O estado do Paraná com relevo, rios e cidades reais.",
        "latitude": {"top": round(g.bounds()[3], 1), "bottom": round(g.bounds()[1], 1)},
        "wrapX": False,
    })
    settings.setdefault("players", {}).update({"default": 6, "homeland": 6, "distant": 0, "min": 4, "max": 8})
    proj = MapProject("parana", path, settings, to_rows(g, tile), to_rows(g, region))
    proj.validate()
    proj.save()

    layers = path / "layers"
    layers.mkdir(exist_ok=True)

    def key(c, y):
        return f"{c},{g.rows - 1 - y}"   # terrain.txt col,row

    (layers / "hexes.json").write_text(json.dumps(
        {key(*k): v for k, v in cells.items()}, ensure_ascii=False), encoding="utf-8")
    (layers / "rivers.json").write_text(json.dumps(
        {n: [[[c, g.rows - 1 - y] for c, y in seq] for seq in segs] for n, segs in rivers.items()},
        ensure_ascii=False), encoding="utf-8")
    (layers / "cities.json").write_text(json.dumps(
        [dict(ci, hex=[ci["hex"][0], g.rows - 1 - ci["hex"][1]]) for ci in cities],
        ensure_ascii=False, indent=0), encoding="utf-8")

    counts = {}
    for v in cells.values():
        counts[v["zone"]] = counts.get(v["zone"], 0) + 1
    print("Zonas:", counts)
    print("Rios:", {n: sum(len(s) for s in segs) for n, segs in rivers.items()})
    print("Cidades:", len(cities), "(primeiras:", ", ".join(c["name"] for c in cities[:8]), "...)")
    return proj


if __name__ == "__main__":
    build()
