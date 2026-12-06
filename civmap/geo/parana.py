"""Build maps/parana/ from real geodata.

  python -m civmap.geo.parana          (or: python civmap.py parana)

Layers written to maps/parana/layers/ (JSON, keyed by "col,row" of terrain.txt):
  hexes.json   per hex: lon, lat, admin code, zone (home/strip/frame/water)
  rivers.json  river polylines as hex sequences
  cities.json  real place names with their hex, in priority order
"""
import json
from pathlib import Path
from collections import deque

from shapely.geometry import Point

from ..project import MAPS_DIR, MapProject, DEFAULT_SETTINGS
from . import cities as citydata
from . import sources
from .grid import HexGrid

GRID = HexGrid(cols=112, rows=92, hex_km=7.3, lon_west=-55.55, lat_south=-27.25)
EXAGGERATION = 1.0
EXTEND_SOURCE = {"Iguaçu (alto)": (-48.98, -25.40)}   # navigable from the Serra do Mar
FRAME = False         # True = impassable mountain frame beyond STRIP hexes
WRAP_X = True         # east-west wrap: Paraguay meets the Atlantic across the seam
OUTSIDE_FEATURES = 0.6  # vegetation density outside Paraná (relative)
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
    """
home = Paraná land, strip = neighbouring land within STRIP hexes, frame = the rest."""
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
        elif not FRAME or dist.get(k, 99) <= STRIP:
            v["zone"] = "strip"          # neighbouring land, playable (Distant Lands)
        else:
            v["zone"] = "frame"
        v["distHome"] = dist.get(k, 99)


def rasterize_line(grid, geom, step_km=1.5):
    """Ordered runs of adjacent hexes along a (multi)line. Leaving the map or a
    jump of more than one hex starts a new run; one-hex gaps are bridged."""
    lines = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    out = []
    for ln in lines:
        seq = []
        n = max(2, int(ln.length * 111 / step_km))
        lo0, la0, lo1, la1 = grid.bounds()
        for i in range(n + 1):
            p = ln.interpolate(i / n, normalized=True)
            h = grid.to_hex(p.x, p.y) if (lo0 <= p.x <= lo1 and la0 <= p.y <= la1) else None
            if h is None:
                if len(seq) > 1:
                    out.append(seq)
                seq = []
                continue
            if seq and seq[-1] == h:
                continue
            if seq:
                d = grid.distance(seq[-1], h)
                if d == 2:
                    mid = next((m for m in grid.neighbors(*seq[-1]) if grid.distance(m, h) == 1), None)
                    if mid:
                        seq.append(mid)
                elif d > 2:
                    if len(seq) > 1:
                        out.append(seq)
                    seq = []
            seq.append(h)
        if len(seq) > 1:
            out.append(seq)
    return [_no_loops(s_) for s_ in out if len(_no_loops(s_)) > 1]


def _set_water(proj, c, r):
    for attr in ("rows", "features"):
        rows = getattr(proj, attr)
        rows[r] = rows[r][:c] + "." + rows[r][c + 1:]


def _resplit_rivers(proj):
    """River paths keep only their river tiles; a path cut by new open water
    becomes several runs (each still flowing source -> mouth)."""
    out = []
    for rv in proj.rivers:
        run = []
        for t in rv["path"]:
            if proj.rows[t[1]][t[0]] == "=" or rv["kind"] == "minor":
                run.append(t)
            else:
                if len(run) > 1:
                    out.append(dict(rv, path=run))
                run = []
        if len(run) > 1:
            out.append(dict(rv, path=run))
    proj.rivers = out


def straighten_rivers(proj, log=print):
    """Raster tracing leaves rivers zig-zagging between two rows (a two-hex wide
    braid). In game a boat follows the river hex by hex, so that braid reads as
    a river you can see but cannot sail along. Drop every hex the river can
    skip (its neighbours before and after touch each other) and give it back
    to the land."""
    from collections import Counter
    from ..checks import neighbors
    w, h = proj.width, proj.height
    use = Counter(tuple(t) for rv in proj.rivers for t in rv["path"])
    removed = 0
    for rv in proj.rivers:
        if rv["kind"] != "navigable":
            continue
        p_ = [tuple(t) for t in rv["path"]]
        changed = True
        while changed:
            changed = False
            for i in range(1, len(p_) - 1):
                a, t, b = p_[i - 1], p_[i], p_[i + 1]
                if use[t] == 1 and b in neighbors(*a, w, h) and proj.rows[t[1]][t[0]] == "=":
                    lands = [proj.rows[y][x] for x, y in neighbors(*t, w, h) if proj.rows[y][x] not in ".~=^"]
                    ch = Counter(lands).most_common(1)[0][0] if lands else "g"
                    proj.rows[t[1]] = proj.rows[t[1]][:t[0]] + ch.lower() + proj.rows[t[1]][t[0] + 1:]
                    use[t] -= 1
                    del p_[i]
                    removed += 1
                    changed = True
                    break
        rv["path"] = [list(t) for t in p_]
    inpath = {tuple(t) for rv in proj.rivers for t in rv["path"]}
    orphans = [(c, r) for r in range(h) for c in range(w) if proj.rows[r][c] == "=" and (c, r) not in inpath]
    for c, r in orphans:           # river hexes no river runs through: open water
        _set_water(proj, c, r)
    log(f"  rios endireitados: {removed} hexes de zigue-zague devolvidos à terra; {len(orphans)} hexes de rio soltos viraram água")


def solid_parana(proj, log=print):
    """Where the Paraná is drawn two hexes wide (river hex + open-water hex beside
    it) the game rendered a lake, a strip of land with a thin channel and another
    lake. Make those stretches one band of open water instead."""
    from ..checks import neighbors
    w, h = proj.width, proj.height
    n = 0
    for rv in proj.rivers:
        if rv["kind"] != "navigable" or rv["name"] != "Paraná":
            continue
        for c, r in map(tuple, rv["path"]):
            if proj.rows[r][c] == "=" and any(proj.rows[y][x] in ".~" for x, y in neighbors(c, r, w, h)):
                _set_water(proj, c, r)
                n += 1
    _resplit_rivers(proj)
    log(f"  Paraná: {n} hexes de rio viraram água aberta (faixa larga contínua)")


def merge_short_links(proj, max_len=7, log=print):
    """Short river links between two reservoirs (Paranapanema, Iguaçu chains)
    become open water: the chain reads as one continuous lake, with no
    river-to-lake mouths to render."""
    from ..checks import neighbors
    w, h = proj.width, proj.height

    def touches_water(t, own):
        return any(proj.rows[y][x] in ".~" and (x, y) not in own for x, y in neighbors(*t, w, h))

    merged = []
    for rv in proj.rivers:
        p_ = [tuple(t) for t in rv["path"]]
        if rv["kind"] != "navigable" or len(p_) > max_len:
            continue
        own = set(p_)
        if touches_water(p_[0], own) and touches_water(p_[-1], own):
            for c, r in p_:
                _set_water(proj, c, r)
            merged.append(f"{rv['name']}({len(p_)})")
    _resplit_rivers(proj)
    log(f"  ligações curtas entre represas viraram água: {', '.join(merged) or 'nenhuma'}")


def widen_junctions(proj, log=print):
    """Where a navigable river enters or leaves a lake, open one more water hex
    beside the junction so the river meets the lake along two hex edges, not one."""
    from ..checks import neighbors
    w, h = proj.width, proj.height
    river_tiles = {tuple(t) for rv in proj.rivers for t in rv["path"]}
    n = 0
    for rv in proj.rivers:
        if rv["kind"] != "navigable" or len(rv["path"]) < 2:
            continue
        for end in (tuple(rv["path"][0]), tuple(rv["path"][-1])):
            water = [t for t in neighbors(*end, w, h) if proj.rows[t[1]][t[0]] in ".~"]
            if not water:
                continue
            common = [t for t in neighbors(*end, w, h)
                      if proj.rows[t[1]][t[0]] not in ".~=^" and t not in river_tiles
                      and any(t2 in water for t2 in neighbors(*t, w, h))]
            if common:
                c, r = common[0]
                _set_water(proj, c, r)
                n += 1
    log(f"  junções rio↔lago alargadas: {n}")


def separate_distant_lands(proj, min_water=2, log=print):
    """Distant Lands = everything west of the Paraná river (Mato Grosso do Sul,
    Paraguay). Everything east of it (Paraná, São Paulo, Santa Catarina,
    Misiones) is homeland. The Paraná becomes open water along its whole length
    and is widened until at least `min_water` water hexes separate the two
    sides everywhere; the east-west wrap seam gets a sea channel where the two
    regions would otherwise touch by land."""
    from collections import deque
    from ..checks import neighbors
    w, h = proj.width, proj.height

    def nb(t):                                  # wrap-aware (superset at the seam)
        out = list(neighbors(*t, w, h))
        if proj.settings.get("wrapX") and t[0] in (0, w - 1):
            ox = w - 1 - t[0]
            out += [(ox, r) for r in (t[1] - 1, t[1], t[1] + 1) if 0 <= r < h]
        return out

    is_water = lambda t: proj.rows[t[1]][t[0]] in ".~"
    n_open = 0
    for rv in proj.rivers:                      # the whole Paraná is open water
        if rv["kind"] == "navigable" and rv["name"] == "Paraná":
            for c, r in map(tuple, rv["path"]):
                if proj.rows[r][c] == "=":
                    _set_water(proj, c, r)
                    n_open += 1
    n_seam = 0
    for r in range(h):                          # sea channel along the wrap seam
        if any(not is_water((w - 1, rr)) for rr in (r - 1, r, r + 1) if 0 <= rr < h):
            for c in (0, 1):
                if not is_water((c, r)):
                    _set_water(proj, c, r)
                    n_seam += 1

    def components():
        comp, sizes = {}, []
        for r in range(h):
            for c in range(w):
                if (c, r) in comp or is_water((c, r)):
                    continue
                q, n = deque([(c, r)]), 0
                comp[(c, r)] = len(sizes)
                while q:
                    cur = q.popleft()
                    n += 1
                    for t in nb(cur):
                        if t not in comp and not is_water(t):
                            comp[t] = len(sizes)
                            q.append(t)
                sizes.append(n)
        return comp, sizes

    # close land bridges across the river: while the west bank still reaches the
    # old homeland by land, cut the bridge hex that sits in the water band
    hs = sorted((c, r) for r in range(h) for c in range(w)
                if proj.regions[r][c] == "H" and not is_water((c, r)))
    home0 = hs[len(hs) // 2]                    # a hex in the middle of the state
    n_bridge = 0
    for _ in range(60):
        prev, q = {(3, 20): None}, deque([(3, 20)])
        while q and home0 not in prev:
            cur = q.popleft()
            for t in nb(cur):
                if t not in prev and not is_water(t):
                    prev[t] = cur
                    q.append(t)
        if home0 not in prev:
            break
        path, cur = [], home0
        while cur is not None:
            path.append(cur)
            cur = prev[cur]
        c, r = max(path, key=lambda t: sum(is_water(x) for x in nb(t)))
        _set_water(proj, c, r)
        n_bridge += 1
    else:
        raise RuntimeError("Paraná: ponte de terra que não fecha")

    widened = 0
    for _ in range(40):
        comp, sizes = components()
        west = comp[(3, 20)]                    # Mato Grosso do Sul / Paraguay side
        big = {i for i, n in enumerate(sizes) if n >= 12 and i != west}
        near = {}                               # water distance from the homeland side
        q = deque()
        for t, i in comp.items():
            if i in big:
                near[t] = 0
                q.append(t)
        while q:
            cur = q.popleft()
            if near[cur] >= min_water:
                continue
            for t in nb(cur):
                if t not in near and (is_water(t) or comp.get(t) == west):
                    near[t] = near[cur] + 1
                    q.append(t)
        cut = [t for t, d in near.items() if d and comp.get(t) == west]
        if not cut:
            break
        for c, r in cut:
            _set_water(proj, c, r)
        widened += len(cut)
    else:
        raise RuntimeError("Paraná: não consegui separar as Terras Distantes")
    _resplit_rivers(proj)
    comp, sizes = components()
    west = comp[(3, 20)]
    regs = []
    for r in range(h):
        # "H" = Paraná itself (players start here), "h" = neighbouring homeland
        regs.append("".join("-" if is_water((c, r)) else ("D" if comp[(c, r)] == west else
                            ("H" if proj.regions[r][c] == "H" else "h")) for c in range(w)))
    proj.regions = regs
    nd = sizes[west]
    log(f"  Terras Distantes = oeste do rio Paraná: {nd} hexes; terra natal {sum(sizes) - nd} hexes; "
        f"Paraná aberto +{n_open}, pontes fechadas +{n_bridge}, alargado +{widened}, canal na costura +{n_seam}")


def snap_cities_to_land(proj, g, src, log=print):
    """A place whose hex became water (widened Paraná, reservoirs) moves to the
    land hex whose centre is closest to its real coordinates, so it keeps the
    right side of the river (homeland or Distant Lands) in game."""
    import math
    w, h = proj.width, proj.height
    land = [(c, r) for r in range(h) for c in range(w) if proj.rows[r][c] not in ".~=" and proj.regions[r][c] != "-"]
    moved = 0
    for city, info in zip(proj.cities, src):
        c, r = city["hex"]
        if proj.rows[r][c] not in ".~=" and proj.regions[r][c] != "-":
            continue
        lon, lat = info["lon"], info["lat"]
        k = math.cos(math.radians(lat))

        def d(t):
            lo, la = g.center(t[0], h - 1 - t[1])
            return ((lo - lon) * k) ** 2 + (la - lat) ** 2
        near = [t for t in land if abs(t[0] - c) <= 6 and abs(t[1] - r) <= 6] or land
        city["hex"] = list(min(near, key=d))
        moved += 1
    log(f"  cidades em hex de água realocadas para a terra mais próxima: {moved}")


def open_river_mouths(proj, max_len=8, log=print):
    """A river basin whose water never reaches the sea (e.g. the Ribeira ending in
    a lagoon one hex short of the coast) gets a short coastal channel ('.')
    from its nearest water tile to the sea."""
    from collections import deque
    from ..checks import neighbors
    from ..elevation import _water_kind
    w, h = proj.width, proj.height
    kind = _water_kind(proj)
    nav = {tuple(t) for rv in proj.rivers if rv["kind"] == "navigable" for t in rv["path"]}
    seen = set()
    for t0 in sorted(nav):
        if t0 in seen or t0 not in kind:
            continue
        comp, q = {t0}, deque([t0])
        while q:
            c = q.popleft()
            for n in neighbors(*c, w, h):
                if n in kind and n not in comp:
                    comp.add(n)
                    q.append(n)
        seen |= comp
        if any(kind[t] == "sea" for t in comp):
            continue
        prev = {t: None for t in comp}
        q = deque(comp)
        hit = None
        while q and hit is None:
            c = q.popleft()
            for n in neighbors(*c, w, h):
                if n in prev:
                    continue
                prev[n] = c
                if kind.get(n) == "sea":
                    hit = n
                    break
                if n not in kind:
                    q.append(n)
        if hit is None:
            continue
        chan, c = [], prev[hit]
        while c is not None and c not in comp:
            chan.append(c)
            c = prev[c]
        if len(chan) > max_len:
            continue
        for c, r in chan:
            row = proj.rows[r]
            proj.rows[r] = row[:c] + "." + row[c + 1:]
        names = sorted({rv["name"] for rv in proj.rivers if rv["kind"] == "navigable"
                        and any(tuple(t) in comp for t in rv["path"])})
        log(f"  foz aberta para o mar: {', '.join(names)} ({len(chan)} hex de canal)")


def _no_loops(seq):
    """Drop back-and-forth wiggles: when a hex repeats, cut the loop out."""
    out, pos = [], {}
    for t in seq:
        if t in pos:
            for u in out[pos[t] + 1:]:
                pos.pop(u, None)
            out = out[:pos[t] + 1]
        else:
            pos[t] = len(out)
            out.append(t)
    return out


def build_cities(grid):
    out, seen = [], set()

    def add(name, lon, lat, country, p=0):
        h = grid.to_hex(lon, lat)
        if not h or name in seen:
            return
        lo0, la0, lo1, la1 = grid.bounds()
        if not (lo0 <= lon <= lo1 and la0 <= lat <= la1):
            return
        seen.add(name)
        out.append({"name": name, "hex": list(h), "lon": round(lon, 4), "lat": round(lat, 4), "where": country, "pop": p})

    mun = {uf: {m[0]: m for m in sources.municipalities(uf)} for uf in ("41", "35", "42", "50")}
    import csv
    import unicodedata
    norm = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("'", "").replace("-", " ")
    UF = {"PR": "41", "SP": "35", "SC": "42", "MS": "50"}
    pop = {}
    with open(Path(__file__).resolve().parents[2] / "data" / "pop-municipios-2019.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pop[(UF[r["uf"]], norm(r["municipio"]))] = int(r["pop2019"])
    for name in citydata.PR_PRIORITY:
        m = mun["41"].get(name)
        if m:
            add(name, m[1], m[2], "PR", pop.get(("41", norm(name)), 0))
        else:
            print("  aviso: município não encontrado:", name)
    for uf, names in citydata.NEIGHBOR_PRIORITY.items():
        for name in names:
            m = mun[uf].get(name)
            if m:
                add(name, m[1], m[2], uf, pop.get((uf, norm(name)), 0))
    for name, lon, lat in citydata.FOREIGN:
        add(name, lon, lat, "PY/AR", citydata.FOREIGN_POP.get(name, 5000))
    # fallback: every remaining municipality inside the map
    for uf in ("41", "35", "42", "50"):
        for name, lon, lat, _ in sorted(mun[uf].values()):
            add(name, lon, lat, uf, pop.get((uf, norm(name)), 0))
    missing = [c["name"] for c in out if not c["pop"]]
    print(f"  cidades: {len(out)} nomes, {len(out) - len(missing)} com população" +
          (f"; sem população: {', '.join(missing[:8])}" if missing else ""))
    return out


def to_rows(grid, fn):
    """fn(col, game_y) -> char; returns terrain.txt rows (north first)."""
    return ["".join(fn(c, y) for c in range(grid.cols)) for y in reversed(range(grid.rows))]


def _hexes_near_line(grid, pts, km):
    """All hexes whose centre lies within km of the polyline."""
    from shapely.geometry import LineString, Point as P
    if len(pts) == 1:
        pts = [pts[0], (pts[0][0] + 1e-4, pts[0][1])]
    line = LineString(pts)
    deg = km / grid.km_per_deg_lon
    w, s_, e, n = line.bounds
    out = set()
    for y in range(grid.rows):
        for c in range(grid.cols):
            lon, lat = grid.center(c, y)
            if not (w - deg <= lon <= e + deg and s_ - deg <= lat <= n + deg):
                continue
            # distance in km with lon scaled
            dx = (lon - line.interpolate(line.project(P(lon, lat))).x) * grid.km_per_deg_lon
            dy = (lat - line.interpolate(line.project(P(lon, lat))).y) * 110.95
            if (dx * dx + dy * dy) ** 0.5 <= km:
                out.add((c, y))
    return out


def _in_poly(poly):
    from shapely.geometry import Polygon, Point as P
    pg = Polygon(poly)
    return lambda lon, lat: pg.contains(P(lon, lat))


CLIFF_STEP = 180      # elevation difference treated as a potential cliff
RAMP_EVERY = 4        # keep one gentle step every N hexes along an escarpment


def _add_ramps(g, rows):
    """Along every steep step, smooth every RAMP_EVERY-th hex so cliffs always have gaps."""
    H = g.rows

    def get(c, y):
        return rows[H - 1 - y][c]

    def put(c, y, v):
        rows[H - 1 - y][c] = v

    steep = set()
    for y in range(H):
        for c in range(g.cols):
            e = get(c, y)
            if e <= 0:
                continue
            for n in g.neighbors(c, y):
                if get(*n) > 0 and e - get(*n) > CLIFF_STEP:
                    steep.add((c, y))
    # walk connected escarpment hexes and soften every Nth
    seen, ramps = set(), 0
    for start in sorted(steep):
        if start in seen:
            continue
        stack, order = [start], []
        seen.add(start)
        while stack:
            k = stack.pop()
            order.append(k)
            for n in g.neighbors(*k):
                if n in steep and n not in seen:
                    seen.add(n)
                    stack.append(n)
        for i, k in enumerate(order):
            if i % RAMP_EVERY == 0:
                low = min(get(*n) for n in g.neighbors(*k) if get(*n) > 0)
                put(*k, int((get(*k) + low) / 2))
                ramps += 1
    return ramps


def build(dramatic=True, parana_width=2):
    import random
    from . import parana_features as PF
    from . import rivers as hydro
    from .relief import hex_stats

    g = GRID
    rnd = random.Random(42)
    print(f"Grade {g.cols}x{g.rows}, {g.hex_km} km/hex, bounds={tuple(round(v, 2) for v in g.bounds())}")
    cells = classify(g)
    zones(g, cells)
    relief = hex_stats(g)

    # ---------- water: bays, reservoirs, islands ----------
    for name, (pts, km) in PF.BAYS.items():
        for k in _hexes_near_line(g, pts, km):
            if cells[k]["zone"] in ("home", "strip"):
                cells[k]["zone"], cells[k]["lake"] = "sea", name
    for name, (_, pts, km) in PF.RESERVOIRS.items():
        for k in _hexes_near_line(g, pts, km):
            if cells[k]["zone"] in ("home", "strip", "frame"):
                cells[k]["zone"], cells[k]["lake"] = "lake", name
    for k, v in cells.items():          # NE lakes get one ring wider
        if v["zone"] == "lake" and v["lake"] in ("Represa Itaipu",):
            for n in g.neighbors(*k):
                if cells[n]["zone"] in ("home", "strip"):
                    cells[n]["zone"], cells[n]["lake"] = "lake", "Itaipu"
    for name, pts in PF.ISLANDS.items():
        for k in _hexes_near_line(g, pts, 2.5):
            if cells[k]["zone"] == "sea":
                cells[k]["zone"] = "home" if cells[k]["lon"] > -48.4 or cells[k]["lat"] < -25.2 else "strip"
                cells[k]["admin"] = cells[k]["admin"] or "island"
                cells[k]["island"] = name

    def water(k):
        return cells[k]["zone"] in ("sea", "lake")

    # ---------- rivers ----------
    named, R = hydro.named_rivers()
    river_paths = []
    nav = set()
    for name, rv in named.items():
        label = name.replace(" (alto)", "")
        from shapely.geometry import LineString
        pts = rv["points"]
        if name in EXTEND_SOURCE:                     # start the river at the foot of the Serra
            pts = [EXTEND_SOURCE[name]] + pts
        segs = rasterize_line(g, LineString(pts))
        for seq in segs:
            cur = []
            for k in seq:
                if water(k):
                    if len(cur) > 1:
                        river_paths.append({"name": label, "kind": rv["kind"], "path": cur})
                    cur = []
                    continue
                cur.append(k)
            if len(cur) > 1:
                river_paths.append({"name": label, "kind": rv["kind"], "path": cur})
    for rp in river_paths:
        if rp["name"] == "Paraná" and rp["path"]:
            end = rp["path"][-1]
            # continue straight to the nearest map edge so the river leaves the map
            while 0 < end[0] < g.cols - 1 and 0 < end[1] < g.rows - 1:
                cand = [n for n in g.neighbors(*end) if n not in rp["path"]]
                nxt = min(cand, key=lambda n: min(n[0], n[1], g.cols - 1 - n[0], g.rows - 1 - n[1]))
                if water(nxt):
                    break
                rp["path"].append(nxt)
                end = nxt
    for rp in river_paths:
        if rp["kind"] == "navigable":
            nav.update(rp["path"])
    # make sure every navigable river mouth touches other navigable water
    for rp in river_paths:
        if rp["kind"] != "navigable" or rp["name"] == "Paraná":
            continue
        end = rp["path"][-1]
        if any(water(n) or (n in nav and n not in rp["path"]) for n in g.neighbors(*end)):
            continue
        targets = {k for k in nav if k not in rp["path"]} | {k for k in cells if water(k)}
        best = min(targets, key=lambda t: g.distance(end, t))
        if g.distance(end, best) <= 4:
            cur = end
            while g.distance(cur, best) > 1:
                cur = min(g.neighbors(*cur), key=lambda n: g.distance(n, best))
                rp["path"].append(cur)
                nav.add(cur)
    # Paraná wider: add the neighbour on the far (west) side of each river tile
    if parana_width >= 2:
        for rp in river_paths:
            if rp["name"] != "Paraná":
                continue
            for c, y in rp["path"]:
                w = (c - 1, y)
                if w[0] >= 0 and not water(w) and cells[w]["zone"] != "home":
                    cells[w]["zone"], cells[w]["lake"] = "lake", "Rio Paraná"
    used_ids = set().union(*[v["ids"] for v in named.values()])
    minor = []
    from shapely.geometry import LineString
    for pts in hydro.minor_rivers(R, used_ids, min_dis=15):
        for seq in rasterize_line(g, LineString(pts)):
            seq = [k for k in seq if not water(k) and k not in nav and cells[k]["zone"] in ("home", "strip")]
            if len(seq) >= 3:
                # keep only contiguous runs
                run = [seq[0]]
                for k in seq[1:]:
                    if g.distance(run[-1], k) == 1:
                        run.append(k)
                    else:
                        if len(run) >= 3:
                            minor.append(run)
                        run = [k]
                if len(run) >= 3:
                    minor.append(run)

    # ---------- relief -> terrain ----------
    land = [k for k, v in cells.items() if not water(k)]
    rng = {k: relief[k]["max"] - relief[k]["min"] for k in land}
    mx = {k: relief[k]["max"] for k in land}
    sd = {k: relief[k]["std"] for k in land}
    mean = {k: relief[k]["mean"] for k in land}

    def rough(k):
        return rng[k] + 2.0 * sd[k]

    # macro relief: how much a hex stands above its lowest neighbour (escarpments)
    def drop(k):
        ds = [mean[k] - mean[n] for n in g.neighbors(*k) if n in mean]
        return max(ds) if ds else 0

    mountains, hills = set(), set()
    for k in land:
        if cells[k]["zone"] == "frame":
            continue
        if dramatic and drop(k) > 230 and mx[k] > 850:                  # Devoniana / Serra Geral / Esperança
            mountains.add(k)
            continue
        if dramatic and drop(k) > 110:
            hills.add(k)
            continue
        if mx[k] > 1100 and rng[k] > 480:                      # Serra do Mar, Pico Paraná
            mountains.add(k)
        elif dramatic and rng[k] > 430 and mx[k] > 900:         # steepest escarpment hexes
            mountains.add(k)
        elif rough(k) > 330 or (mean[k] > 1000 and rough(k) > 260):
            hills.add(k)

    # ---------- biomes ----------
    campos = _in_poly(PF.CAMPOS_GERAIS)
    cerrado = _in_poly(PF.CERRADO)
    park = _in_poly(PF.IGUACU_PARK)

    def biome(k):
        v = cells[k]
        lon, lat, m = v["lon"], v["lat"], mean[k]
        coastal_side = lon > -49.05 and m < 750 and lat < -24.3          # litoral + Serra do Mar slope
        if coastal_side or (lon > -49.4 and lat > -25.3 and m < 500):    # Vale do Ribeira
            return "j"
        if v["admin"] in ("PY-10", "PY-14", "PY-7", "PY-5", "AR-N") and m < 450:
            return "j"
        if v["admin"] in ("BR-SC",) and lon > -49.3 and m < 600:
            return "j"
        if park(lon, lat):
            return "j"
        if lat > -24.4 and m < 700:                                       # Norte / Noroeste
            return "p"
        if v["admin"] in ("BR-SP", "BR-MS", "PY-13", "PY-1", "PY-2"):
            return "p"
        return "g"                                                         # planaltos

    feats = {}
    for k in land:
        v = cells[k]
        if v["zone"] == "frame" or k in mountains:
            continue
        b = biome(k)
        lon, lat = v["lon"], v["lat"]
        near_sea = any(cells[n]["zone"] == "sea" for n in g.neighbors(*k))
        if b == "j":
            if near_sea and k not in hills and rnd.random() < 0.55 and lat > -26.0:
                feats[k] = "M"
            elif rnd.random() < (0.85 if park(lon, lat) else 0.62):
                feats[k] = "R"
        elif b == "g":
            if campos(lon, lat):
                if rnd.random() < 0.10:
                    feats[k] = "F"
            elif mean[k] > 700 and rnd.random() < 0.42:
                feats[k] = "F"                                             # araucária
            elif rnd.random() < 0.15:
                feats[k] = "F"
        elif b == "p":
            if cerrado(lon, lat) and rnd.random() < 0.45:
                feats[k] = "S"
            elif rnd.random() < 0.16:
                feats[k] = "F"
        if k not in hills and k not in feats and any(n in nav for n in g.neighbors(*k)) \
                and mean[k] < 400 and rnd.random() < 0.18:
            feats[k] = "W"                                                 # várzeas
        if v["zone"] != "home" and k in feats and rnd.random() > OUTSIDE_FEATURES:
            del feats[k]                                                   # a bit poorer outside Paraná

    # lotus on reservoirs and natural lakes (not on the widened Paraná channel)
    for k, v in cells.items():
        if v["zone"] == "lake" and v.get("lake") != "Rio Paraná" and rnd.random() < 0.14:
            feats[k] = "L"
    # wet tiles where streams are too small to draw (same trick as Firaxis' Earth map)
    small = set()
    for r in R.values():
        if 4 <= r["dis"] < 15 and r["id"] not in used_ids:
            for lon_, lat_ in r["pts"][::4]:
                h_ = g.to_hex(lon_, lat_)
                if h_:
                    small.add(h_)
    minor_tiles = {k for m in minor for k in m}
    wet = 0
    for k in small:
        if k in land and cells[k]["zone"] in ("home", "strip") and k not in mountains and k not in hills \
                and k not in nav and k not in feats and k not in minor_tiles and rnd.random() < 0.22:
            feats[k] = "W"
            wet += 1
    print(f"Lótus: {list(feats.values()).count('L')}, úmidos de riachos: {wet}")

    # ---------- rows ----------
    def tile(c, y):
        k = (c, y)
        z = cells[k]["zone"]
        if WRAP_X and c == 0 and not water(k) and cells[(g.cols - 1, y)]["zone"] == "sea":
            return "."                                                     # beach at the wrap seam
        if water(k):
            near_land = any(not water(n) for n in g.neighbors(c, y))
            if z == "lake":
                return "."
            return "." if near_land or cells[k].get("lake") else "~"
        if k in nav:
            return "="
        if z == "frame":
            return "^"
        b = biome(k)
        if k in mountains:
            return "^"
        return b.upper() if k in hills else b

    def region(c, y):
        z = cells[(c, y)]["zone"]
        return {"home": "H", "strip": "D"}.get(z, "-")

    def feature(c, y):
        k = (c, y)
        f = feats.get(k, ".")
        if f != "L" and (water(k) or k in nav or (cells[k]["zone"] == "frame")):
            return "."
        return f

    path = MAPS_DIR / "parana"
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))
    old = path / "map.json"
    if old.exists():
        settings.update(json.loads(old.read_text(encoding="utf-8")))
    settings.update({
        "name": "Paraná", "description": "O estado do Paraná com relevo, rios, represas e cidades reais.",
        "latitude": {"top": round(g.bounds()[3], 1), "bottom": round(g.bounds()[1], 1)},
        "wrapX": WRAP_X, "naturalWonders": 8,
    })
    settings["options"].update({"rivers": False, "features": False, "lakes": False, "autoHills": False})
    settings.setdefault("players", {}).update({"default": 6, "min": 4, "max": 8})
    settings["players"].update({"homeland": 4, "distant": 2})

    def txt(k):
        return [k[0], g.rows - 1 - k[1]]

    settings["wonders"] = []
    for w in PF.WONDERS:
        h = g.to_hex(w["lon"], w["lat"])
        settings["wonders"].append({"features": w["features"], "name": w["name"], "at": txt(h),
                                    "radius": w["radius"], "prepare": w.get("prepare")})

    # resource hint zones
    def zone_hexes(zname):
        out = []
        for k in land:
            v = cells[k]
            if v["zone"] == "frame" or k in mountains or k in nav:
                continue
            lon, lat = v["lon"], v["lat"]
            b = biome(k)
            ok = {
                "campos": campos(lon, lat) or (b == "g" and mean[k] > 850 and feats.get(k) != "F"),
                "litoral": b == "j" and any(cells[n]["zone"] == "sea" for n in g.neighbors(*k)),
                "norte": b == "p" and lat > -23.8 and lon > -52.0,
                "noroeste": b == "p" and lon < -52.0,
                "sudoeste": b == "g" and lat < -25.4 and lon < -52.0,
                "planalto": b == "g" and k in hills,
                "serra": k in hills and lon > -49.6,
                "araucaria": feats.get(k) == "F" and b == "g",
                "carvao": -50.2 < lon < -49.9 and -24.0 < lat < -23.6,
            }.get(zname, False)
            if ok:
                out.append(txt(k))
        if zname in ("litoral_agua", "baias"):
            for k, v in cells.items():
                if v["zone"] == "sea" and any(not water(n) for n in g.neighbors(*k)):
                    if zname == "litoral_agua" or v.get("lake", "") and "Baía" in str(v.get("lake")):
                        out.append(txt(k))
        return out

    settings["resourceHints"] = [{"resource": r, "count": n, "hexes": zone_hexes(z)}
                                 for r, z, n in PF.RESOURCE_HINTS]

    settings.pop("elevation", None)
    base = {tuple(txt(k)): relief[k]["mean"] for k in cells}

    rivers_out = [{"name": r["name"], "kind": r["kind"], "path": [txt(k) for k in r["path"]]} for r in river_paths]
    no_river = set()
    for w in PF.WONDERS:
        if w.get("clearRivers"):
            hw = g.to_hex(w["lon"], w["lat"])
            no_river |= {k for k in cells if g.distance(k, hw) <= w["clearRivers"]}
    rivers_out += [{"name": "", "kind": "minor", "path": [txt(k) for k in m if k not in mountains]}
                   for m in minor if not any(k in mountains or k in no_river for k in m)]
    for rv in rivers_out:                     # no back-and-forth wiggles in any river
        rv["path"] = [list(t) for t in _no_loops([tuple(t) for t in rv["path"]])]
    rivers_out = [rv for rv in rivers_out if len(rv["path"]) > 1]
    cities = build_cities(g)
    cities_out = [{"name": c["name"], "hex": [c["hex"][0], g.rows - 1 - c["hex"][1]], "pop": c["pop"]} for c in cities]

    proj = MapProject("parana", path, settings, to_rows(g, tile), to_rows(g, region),
                      to_rows(g, feature), rivers_out, cities_out)
    proj.validate()
    from .. import checks
    straighten_rivers(proj)
    solid_parana(proj)
    merge_short_links(proj)
    widen_junctions(proj)
    checks.fix_pockets(proj)
    open_river_mouths(proj)
    separate_distant_lands(proj)
    snap_cities_to_land(proj, g, cities)
    from .. import elevation as elev
    # passes first (they only turn mountains into hills), then the flowing elevation
    proj.elevation = [[0] * g.cols for _ in range(g.rows)]
    for name, a_, b_ in PF.PASSES:
        elev.carve(proj, tuple(txt(g.to_hex(*a_))), tuple(txt(g.to_hex(*b_))), name, log=lambda *_: None)
    elev.build_flowing(proj, {tuple(k): v for k, v in base.items()}, exaggeration=EXAGGERATION)
    elev.navigation_report(proj)
    elev.flow_report(proj)
    proj.validate()
    proj.save()

    layers = path / "layers"
    layers.mkdir(exist_ok=True)
    (layers / "hexes.json").write_text(json.dumps(
        {f"{k[0]},{g.rows - 1 - k[1]}": dict(v, **{kk: round(vv, 1) for kk, vv in relief[k].items()})
         for k, v in cells.items()}, ensure_ascii=False), encoding="utf-8")
    old_layers = [layers / "rivers.json", layers / "cities.json"]
    for f in old_layers:
        if f.exists():
            f.unlink()

    counts = {}
    for v in cells.values():
        counts[v["zone"]] = counts.get(v["zone"], 0) + 1
    home_land = [k for k in land if cells[k]["zone"] == "home"]
    print("Zonas:", counts)
    print(f"Paraná: {len(home_land)} hexes de terra; montanhas {sum(k in mountains for k in home_land)}, "
          f"colinas {sum(k in hills for k in home_land)}, rios navegáveis {len(nav)} hexes, rios menores {len(minor)}")
    print("Features:", {f: list(feats.values()).count(f) for f in "FRMWS"})
    return proj


if __name__ == "__main__":
    build()
