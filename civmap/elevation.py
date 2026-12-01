"""Elevation for the 3D map (TerrainBuilder.setElevation) that stays playable.

The game turns big height differences between neighbouring hexes into cliffs,
and cliffs block movement. So besides real relief we:
  - put rivers and lakes at the level of their own valley (not at 0 m),
    sloping gently downstream, with banks no more than BANK above the water;
  - carve explicit passes (named mountain roads) and ramps along escarpments;
  - simulate cliffs at STEP metres and open a pass for every landlocked pocket.
All coordinates are terrain.txt [col, row].
"""
import heapq
from collections import deque

from . import legend
from .checks import neighbors

STEP = 100        # height difference we treat as a likely cliff
SLOPE = 50        # max height gained per hex away from water
BANK = 80         # max height of a river/lake bank above the water
RAMP_EVERY = 3    # along an escarpment, one ramp every N steep hexes
WATER_STEP = 30   # max height step between neighbouring navigable water tiles

HILL_OF = {"g": "G", "p": "P", "d": "D", "j": "J", "t": "T"}


def _water_kind(proj):
    """'sea' for water connected to open ocean, 'lake' for inland water, 'river' for '='."""
    w, h = proj.width, proj.height
    kind = {}
    q = deque()
    for r in range(h):
        for c in range(w):
            ch = proj.rows[r][c]
            if ch == "~":
                kind[(c, r)] = "sea"
                q.append((c, r))
    while q:
        cur = q.popleft()
        for n in neighbors(*cur, w, h):
            if n not in kind and proj.rows[n[1]][n[0]] in ".~":
                kind[n] = "sea"
                q.append(n)
    # with east-west wrap, edge water facing ocean on the other edge is ocean too
    # (only the seam tiles themselves: rivers/lakes touching them stay inland)
    if proj.settings.get("wrapX"):
        for r in range(h):
            for c in (0, w - 1):
                if proj.rows[r][c] == "." and proj.rows[r][w - 1 - c] == "~":
                    kind[(c, r)] = "sea"
    for r in range(h):
        for c in range(w):
            ch = proj.rows[r][c]
            if ch == "." and (c, r) not in kind:
                kind[(c, r)] = "lake"
            elif ch == "=":
                kind[(c, r)] = "river"
    return kind


def build(proj, base, exaggeration=0.4, log=print):
    """base: {(col,row): metres}. Returns rows of ints (north first).

    Learned in game: navigable river tiles only render and behave as water at
    elevation 0, and any height step between water tiles becomes a cliff that
    ships can't pass. So ALL water (sea, lakes, rivers) sits at 0 and the land
    rises from it in gentle steps: a hex k rings away from water is at most
    k * SLOPE high. Real relief is scaled down (exaggeration < 1) so plateaus
    and the Serra still read in 3D without walls of cliffs."""
    w, h = proj.width, proj.height
    E = [[0] * w for _ in range(h)]
    kind = _water_kind(proj)
    for r in range(h):
        for c in range(w):
            if (c, r) not in kind:
                E[r][c] = int(min(2000, max(0.0, base[(c, r)]) * exaggeration))

    # one smoothing pass on land
    S = [row[:] for row in E]
    for r in range(h):
        for c in range(w):
            if (c, r) in kind:
                continue
            ns = [E[nr][nc] for nc, nr in neighbors(c, r, w, h) if (nc, nr) not in kind]
            if ns:
                S[r][c] = int(0.6 * E[r][c] + 0.4 * sum(ns) / len(ns))
    E = S

    # land climbs out of every water body: ring k is at most k * SLOPE
    dist = {t: 0 for t in kind}
    q = deque(kind)
    while q:
        cur = q.popleft()
        for n in neighbors(*cur, w, h):
            if n not in dist:
                dist[n] = dist[cur] + 1
                q.append(n)
    for r in range(h):
        for c in range(w):
            if (c, r) in kind:
                E[r][c] = 0
            else:
                E[r][c] = min(E[r][c], dist.get((c, r), 99) * SLOPE)

    proj.elevation = E
    ramps = add_ramps(proj, kind)
    log(f"  elevação: toda a água em 0, terra sobe {SLOPE} m por anel, relevo x{exaggeration}, {ramps} rampas")
    return E


def steep(E, a, b):
    return abs(E[a[1]][a[0]] - E[b[1]][b[0]]) > STEP


def add_ramps(proj, kind=None):
    """Soften every RAMP_EVERY-th hex along each escarpment (connected steep hexes)."""
    w, h = proj.width, proj.height
    E = proj.elevation
    kind = kind or _water_kind(proj)
    land = lambda t: t not in kind and proj.rows[t[1]][t[0]] != "^"
    hot = set()
    for r in range(h):
        for c in range(w):
            if not land((c, r)):
                continue
            for n in neighbors(c, r, w, h):
                if land(n) and E[r][c] - E[n[1]][n[0]] > STEP:
                    hot.add((c, r))
    seen, ramps = set(), 0
    for start in sorted(hot):
        if start in seen:
            continue
        order, stack = [], [start]
        seen.add(start)
        while stack:
            k = stack.pop()
            order.append(k)
            for n in neighbors(*k, w, h):
                if n in hot and n not in seen:
                    seen.add(n)
                    stack.append(n)
        for i, (c, r) in enumerate(order):
            if i % RAMP_EVERY:
                continue
            lows = [E[nr][nc] for nc, nr in neighbors(c, r, w, h) if land((nc, nr))]
            if lows:
                E[r][c] = min(E[r][c], min(lows) + STEP - 10)
                ramps += 1
    return ramps


def carve(proj, a, b, name="", log=print):
    """Cheapest walkable path a->b; mountains on it become hills and the height
    along it is interpolated so no step exceeds STEP. Returns the path."""
    w, h = proj.width, proj.height
    E = proj.elevation
    rows = [list(x) for x in proj.rows]

    def cost(t, frm):
        ch = rows[t[1]][t[0]]
        if ch in legend.WATER:
            return None
        cst = 1.0
        if ch == "^":
            cst += 6
        if ch == "=":
            cst += 2
        if steep(E, frm, t):
            cst += 3
        return cst

    dist, prev = {a: 0.0}, {a: None}
    pq = [(0.0, a)]
    while pq:
        d, cur = heapq.heappop(pq)
        if cur == b:
            break
        if d > dist.get(cur, 1e18):
            continue
        for n in neighbors(*cur, w, h):
            cs = cost(n, cur)
            if cs is None:
                continue
            nd = d + cs
            if nd < dist.get(n, 1e18):
                dist[n], prev[n] = nd, cur
                heapq.heappush(pq, (nd, n))
    if b not in prev:
        log(f"  aviso: não achei caminho para a passagem {name}")
        return []
    path, cur = [], b
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    path.reverse()
    e0, e1 = E[a[1]][a[0]], E[b[1]][b[0]]
    changed = 0
    for i, (c, r) in enumerate(path):
        ch = rows[r][c]
        if ch == "^":
            # take the biome of a land neighbour, as hills
            nb = [rows[nr][nc].lower() for nc, nr in neighbors(c, r, w, h) if rows[nr][nc].lower() in HILL_OF]
            rows[r][c] = HILL_OF[nb[0]] if nb else "P"
            changed += 1
        if ch != "=":
            E[r][c] = int(e0 + (e1 - e0) * i / max(1, len(path) - 1))
    proj.rows = ["".join(x) for x in rows]
    log(f"  passagem {name}: {len(path)} hexes, {changed} montanhas viraram colinas")
    return path


def cliff_pockets(proj):
    """Passable land split by mountains, water or likely cliffs (> STEP).
    'wet' = touches the open sea (islands and coastal strips are fine)."""
    w, h = proj.width, proj.height
    E = proj.elevation
    kind = _water_kind(proj)

    def ok(t):
        ch = proj.rows[t[1]][t[0]]
        return ch in legend.LAND and ch != "^" and proj.region_at(*t) in ("H", "D", "h") \
            and (not proj.regions or proj.regions[t[1]][t[0]] in "HDh")

    seen, comps = set(), []
    for r in range(h):
        for c in range(w):
            if (c, r) in seen or not ok((c, r)):
                continue
            comp, q, wet = [], deque([(c, r)]), False
            seen.add((c, r))
            while q:
                cur = q.popleft()
                comp.append(cur)
                for n in neighbors(*cur, w, h):
                    if kind.get(n) == "sea":
                        wet = True
                    if n in seen or not ok(n) or steep(E, cur, n):
                        continue
                    seen.add(n)
                    q.append(n)
            comps.append((comp, wet))
    comps.sort(key=lambda x: len(x[0]), reverse=True)
    return comps


def open_pockets(proj, max_size=200, log=print):
    """Carve a pass from every small landlocked pocket into the biggest land area."""
    opened = 0
    for _ in range(200):
        comps = cliff_pockets(proj)
        main = set(comps[0][0])
        pocket = next((c for c, wet in comps[1:] if len(c) < max_size and not wet), None)
        if not pocket:
            break
        # nearest main hex
        best = None
        for t in pocket[:40]:
            for m in main:
                d = abs(t[0] - m[0]) + abs(t[1] - m[1])
                if best is None or d < best[0]:
                    best = (d, t, m)
        carve(proj, best[1], best[2], name=f"bolsão de {len(pocket)} hexes", log=lambda *_: None)
        opened += 1
    left = [len(c) for c, wet in cliff_pockets(proj)[1:] if not wet and len(c) < max_size]
    log(f"  bolsões abertos: {opened}; restantes: {left or 'nenhum'}")
    return opened


def navigation_report(proj, log=print):
    """Checks that every navigable river can be sailed end to end:
    all its tiles in one water network (rivers + lakes + sea), and no big height
    step between neighbouring water tiles. Returns list of problems."""
    w, h = proj.width, proj.height
    E = proj.elevation
    kind = _water_kind(proj)
    comp_of, comps = {}, []
    for t in kind:
        if t in comp_of:
            continue
        q, comp = deque([t]), []
        comp_of[t] = len(comps)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for n in neighbors(*cur, w, h):
                if n in kind and n not in comp_of:
                    comp_of[n] = len(comps)
                    q.append(n)
        comps.append(comp)
    problems = []
    names = {}
    for rv in proj.rivers:
        if rv["kind"] != "navigable":
            continue
        for t in rv["path"]:
            names.setdefault(rv["name"], set()).add(comp_of.get(tuple(t)))
    main = max(range(len(comps)), key=lambda i: len(comps[i]))
    for name, cs in sorted(names.items()):
        if None in cs:
            problems.append(f"{name}: tiles fora da água navegável")
        if len(cs - {None}) > 1:
            problems.append(f"{name}: partido em {len(cs)} redes de água separadas")
    steps = 0
    worst = 0
    for t in kind:
        for n in neighbors(*t, w, h):
            if n in kind:
                d = abs(E[t[1]][t[0]] - E[n[1]][n[0]])
                worst = max(worst, d)
                if d > WATER_STEP:
                    steps += 1
    if steps:
        problems.append(f"{steps // 2} degraus de água maiores que {WATER_STEP} m (maior: {worst} m)")
    rede = {n for n, cs in names.items() if cs == {main}}
    log(f"  navegação: {len(rede)}/{len(names)} rios navegáveis na rede principal "
        f"({len(comps[main])} hexes de água conectados); maior degrau de água {worst} m")
    for p_ in problems:
        log("  PROBLEMA navegação: " + p_)
    return problems


# ---------------------------------------------------------------------------
# v7: water flows downhill. Built from first principles after v1-v6 (see
# docs/CIV7-NOTES.md): a painted river only renders and connects when every
# tile is a bit higher than the next one downstream and it ends in lower water.

RIVER_RISE = 3       # metres a river tile sits above the tile downstream
COAST_CAP = (20, 60, 140)  # max land height 1, 2, 3 hexes from the sea
SLOPE_FROM_WATER = 90  # land rises at most this much per hex away from water
RIVER_MAX_STEP = 40  # max metres between neighbouring water tiles along the flow
BANK_MAX = 120       # land next to water is at most this much above it
BANK_MIN = 15        # ...and at least this much above it (v2 used 15)


def _nav_runs(proj, kind):
    """Navigable river paths as runs of river tiles that end where the river
    reaches a lake, the sea or another river (its mouth, included)."""
    runs = []
    for rv in proj.rivers:
        if rv["kind"] != "navigable":
            continue
        run = []
        for t in map(tuple, rv["path"]):
            if t not in kind:
                continue
            run.append(t)
            if kind[t] != "river":
                break
        if len(run) > 1:
            runs.append((rv["name"], run))
    return runs


def build_flowing(proj, base, exaggeration=1.0, log=print):
    """Real relief on land; water as one network whose surface rises by a few
    metres per hex upstream, following the river paths (source -> mouth)."""
    w, h = proj.width, proj.height
    kind = _water_kind(proj)
    land = {(c, r): max(0.0, base[(c, r)]) * exaggeration
            for r in range(h) for c in range(w) if (c, r) not in kind}

    lake_id, lakes = {}, []
    for t, k in kind.items():
        if k != "lake" or t in lake_id:
            continue
        comp, q = [], deque([t])
        lake_id[t] = len(lakes)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for n in neighbors(*cur, w, h):
                if kind.get(n) == "lake" and n not in lake_id:
                    lake_id[n] = len(lakes)
                    q.append(n)
        lakes.append(comp)

    def tiles_of(nd):
        return lakes[nd[1]] if nd[0] == "L" else [nd[1]]

    def node(t):
        if kind.get(t) == "sea":
            return ("S",)
        return ("L", lake_id[t]) if t in lake_id else ("T", t)

    # hop distance from the outlets (sea, map edge) over the water graph, with
    # each lake as one node. Level = RIVER_RISE * hops: every water tile then has
    # a lower neighbour toward the outlet, neighbours differ by <= RIVER_RISE,
    # lakes are flat, and a tributary always joins one step above the main river.
    # outlets: the sea, the last tile of a navigable river on the map edge (it
    # leaves the map), and with east-west wrap, edge water facing the ocean
    wrap = bool(proj.settings.get("wrapX"))
    mouths = set()
    for rv in proj.rivers:
        if rv["kind"] == "navigable" and rv["path"]:
            t = tuple(rv["path"][-1])
            if t[0] in (0, w - 1) or t[1] in (0, h - 1):
                mouths.add(t)

    def on_edge(t):
        if t in mouths:
            return True
        return wrap and t[0] in (0, w - 1) and proj.rows[t[1]][w - 1 - t[0]] == "~"

    sea_tiles = [t for t, k in kind.items() if k == "sea"]
    hops = {}
    q = deque()
    for t, k in kind.items():
        nd = node(t)
        if (k == "sea" or on_edge(t)) and nd not in hops:
            hops[nd] = 0
            q.append(nd)
    def spread():
        while q:
            nd = q.popleft()
            for t in (sea_tiles if nd == ("S",) else tiles_of(nd)):
                for n in neighbors(*t, w, h):
                    if n in kind:
                        nn = node(n)
                        if nn not in hops:
                            hops[nn] = hops[nd] + 1
                            q.append(nn)
    spread()
    # water the outlets did not reach but that touches the map edge leaves the
    # map there (e.g. a river crossing the east edge)
    for t in sorted(kind):
        nd = node(t)
        if nd not in hops and (t[0] in (0, w - 1) or t[1] in (0, h - 1)) and kind[t] == "river":
            hops[nd] = 0
            q.append(nd)
            spread()
    level = {nd: float(RIVER_RISE * d) for nd, d in hops.items()}
    level[("S",)] = 0.0
    unreached = {node(t) for t in kind if node(t) not in level}

    E = [[0] * w for _ in range(h)]
    for t in kind:
        E[t[1]][t[0]] = int(round(level.get(node(t), 0)))

    # lakes the network never reaches sit just below their lowest shore
    for i, comp in enumerate(lakes):
        if ("L", i) in hops:
            continue
        shore = [land[n] for t in comp for n in neighbors(*t, w, h) if n in land]
        v = int(max(0, min(shore) - 10)) if shore else 0
        for t in comp:
            E[t[1]][t[0]] = v
    # along each navigable path the surface never rises toward the mouth
    for _, p_ in _nav_runs(proj, kind):
        prev = None
        for c, r in p_:
            if prev is not None and E[r][c] > prev:
                E[r][c] = prev
            prev = E[r][c]

    # land: real relief, but at most SLOPE_FROM_WATER per ring above the water
    dist = {t: 0 for t in kind}
    wl = {t: E[t[1]][t[0]] for t in kind}
    q = deque(kind)
    while q:
        cur = q.popleft()
        for n in neighbors(*cur, w, h):
            if n not in dist:
                dist[n] = dist[cur] + 1
                wl[n] = wl[cur]
                q.append(n)
    for (c, r), v in land.items():
        base_w = wl.get((c, r), 0)
        cap = base_w + dist.get((c, r), 99) * SLOPE_FROM_WATER
        E[r][c] = int(min(max(v, base_w + BANK_MIN), cap))

    # minor rivers on land descend toward their mouth
    for rv in proj.rivers:
        if rv["kind"] != "minor" or not rv["path"]:
            continue
        path = [tuple(p_) for p_ in rv["path"] if tuple(p_) not in kind]
        cur = None
        for c, r in reversed(path):
            v = E[r][c]
            cur = v if cur is None else max(v, cur + 1)
            E[r][c] = int(cur)

    # coast: land right by the sea stays low (beach / coastal plain), so the
    # shore never reads as a rocky step between sea and land
    sea_d = {t: 0 for t in kind if kind[t] == "sea"}
    q = deque(sea_d)
    while q:
        cur = q.popleft()
        if sea_d[cur] >= len(COAST_CAP):
            continue
        for n in neighbors(*cur, w, h):
            if n not in sea_d and n not in kind:
                sea_d[n] = sea_d[cur] + 1
                q.append(n)
    for (c, r), d in sea_d.items():
        if (c, r) in land and 1 <= d <= len(COAST_CAP):
            E[r][c] = min(E[r][c], COAST_CAP[d - 1])

    proj.elevation = E
    lv = [level.get(node(t), 0) for t in kind if kind[t] == "river"]
    if unreached:
        log(f"  AVISO elevação: {len(unreached)} águas sem saída (lagos isolados)")
    log(f"  elevação v7: rios subindo {RIVER_RISE} m por hex rio acima (água de 0 a {int(max(lv or [0]))} m), "
        f"terra no máximo {SLOPE_FROM_WATER} m por anel acima da água")
    return E


def flow_report(proj, log=print):
    """Every navigable river must descend (non-increasing) from source to mouth
    and end in water that is not higher than its last tile."""
    w, h = proj.width, proj.height
    E = proj.elevation
    kind = _water_kind(proj)
    bad = []
    for name, p in _nav_runs(proj, kind):
        rv = {"name": name}
        ups = sum(1 for a, b in zip(p, p[1:]) if E[b[1]][b[0]] > E[a[1]][a[0]])
        if ups:
            bad.append(f"{rv['name']}: sobe em {ups} passos")
        if p:
            end = p[-1]
            outs = [E[n[1]][n[0]] for n in neighbors(*end, w, h) if n in kind and n not in set(p)]
            if outs and min(outs) > E[end[1]][end[0]]:
                bad.append(f"{rv['name']}: termina abaixo da água em que deságua")
    steps = max((abs(E[a[1]][a[0]] - E[b[1]][b[0]]) for a in kind for b in neighbors(*a, w, h) if b in kind), default=0)
    log(f"  fluxo: {'OK, todos os rios navegáveis descem até a foz' if not bad else 'PROBLEMAS'}; maior degrau entre águas {steps} m")
    for b in bad[:20]:
        log("  PROBLEMA fluxo: " + b)
    return bad
