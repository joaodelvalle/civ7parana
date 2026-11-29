"""Sanity checks for playability (run by `civmap.py check` and `build`).

- passable land must not be split into small pockets by mountains (auto-fixable:
  the cheapest mountain pass to the main area is turned into hills)
- room for settlements per player
- navigable rivers must reach open water (the game expects them to)
"""
from collections import deque

from . import legend


def _cube(col, row, h):
    y = h - 1 - row
    q = col - (y - (y & 1)) // 2
    return q, y


def neighbors(col, row, w, h):
    y = h - 1 - row
    if y % 2:   # odd game row, shifted east
        d = [(-1, 0), (1, 0), (0, -1), (1, -1), (0, 1), (1, 1)]
    else:
        d = [(-1, 0), (1, 0), (-1, -1), (0, -1), (-1, 1), (0, 1)]
    for dc, dr in d:
        c, r = col + dc, row + dr
        if 0 <= c < w and 0 <= r < h:
            yield c, r


def _passable(ch):
    return ch in legend.LAND and ch != "^"


def components(proj, pred):
    w, h = proj.width, proj.height
    seen, comps = set(), []
    for r in range(h):
        for c in range(w):
            if (c, r) in seen or not pred(c, r):
                continue
            comp, q = [], deque([(c, r)])
            seen.add((c, r))
            while q:
                cur = q.popleft()
                comp.append(cur)
                for n in neighbors(*cur, w, h):
                    if n not in seen and pred(*n):
                        seen.add(n)
                        q.append(n)
            comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def fix_pockets(proj, min_size=40, log=print):
    """Open a pass (mountain -> hill) from each landlocked pocket to the main land."""
    rows = [list(r) for r in proj.rows]
    w, h = proj.width, proj.height
    changed = 0

    def is_land_region(c, r):
        return proj.region_at(c, r) in ("H", "D") and rows[r][c] in legend.LAND

    while True:
        comps = components(proj, lambda c, r: is_land_region(c, r) and _passable(rows[r][c]))
        if not comps:
            break
        main = set(comps[0])
        pocket = next((cp for cp in comps[1:] if len(cp) < min_size and _landlocked(cp, rows, w, h)), None)
        if not pocket:
            break
        # BFS through mountains only, from the pocket to the main area
        start = set(pocket)
        prev = {p: None for p in start}
        q = deque(start)
        end = None
        while q and end is None:
            cur = q.popleft()
            for n in neighbors(*cur, w, h):
                if n in prev:
                    continue
                c, r = n
                if n in main:
                    end = cur
                    break
                if rows[r][c] == "^" and proj.region_at(c, r) in ("H", "D"):
                    prev[n] = cur
                    q.append(n)
        if end is None:
            log(f"  aviso: bolsão de {len(pocket)} hexes sem passagem possível")
            break
        while end is not None and end not in start:
            c, r = end
            rows[r][c] = "P" if proj.region_at(c, r) else "P"
            changed += 1
            end = prev[end]
        proj.rows = ["".join(r) for r in rows]
    if changed:
        log(f"  passagens abertas: {changed} montanhas viraram colinas")
    return changed


def _landlocked(comp, rows, w, h):
    for c, r in comp:
        for n in neighbors(c, r, w, h):
            if rows[n[1]][n[0]] in legend.WATER:
                return False
    return True


def report(proj, log=print):
    """Prints warnings; returns a dict of numbers."""
    w, h = proj.width, proj.height
    out = {}
    home = components(proj, lambda c, r: proj.region_at(c, r) == "H" and _passable(proj.rows[r][c])
                      and proj.rows[r][c] != legend.RIVER)
    total = sum(len(x) for x in home)
    out["homeland_passable"] = total
    out["homeland_parts"] = [len(x) for x in home[:6]]
    if home and len(home[0]) < 0.8 * total:
        log(f"  aviso: a terra natal está partida em pedaços grandes: {out['homeland_parts']} "
            "(rios navegáveis separam; confira se dá para atravessar)")
    # settlement room: greedy sites at distance >= 3 on settlable homeland land
    sites = []
    for r in range(h):
        for c in range(w):
            ch = proj.rows[r][c]
            if proj.region_at(c, r) != "H" or ch in legend.WATER or ch in "^=":
                continue
            qc, qy = _cube(c, r, h)
            if all(max(abs(qc - a), abs(qy - b), abs((-qc - qy) - (-a - b))) >= 4 for a, b in sites):
                sites.append((qc, qy))
    p = proj.settings["players"]
    out["city_sites_homeland"] = len(sites)
    per = len(sites) / max(1, p["max"])
    log(f"  espaço: ~{len(sites)} locais de cidade na terra natal (~{per:.0f} por jogador com {p['max']})")
    if per < 6:
        log("  aviso: pouco espaço por jogador")
    # navigable rivers reaching open water
    ocean = set()
    q = deque()
    for r in range(h):
        for c in range(w):
            if proj.rows[r][c] == "~":
                ocean.add((c, r))
                q.append((c, r))
    while q:
        cur = q.popleft()
        for n in neighbors(*cur, w, h):
            ch = proj.rows[n[1]][n[0]]
            if n not in ocean and ch in (".", "~", "="):
                ocean.add(n)
                q.append(n)
    edge = {(c, r) for r in range(h) for c in range(w) if c in (0, w - 1) or r in (0, h - 1)}
    cut = []
    for rv in proj.rivers:
        if rv["kind"] != "navigable":
            continue
        tiles = {tuple(t) for t in rv["path"]}
        if not tiles & ocean and not tiles & edge:
            cut.append(rv["name"])
    if cut:
        log(f"  info: rios navegáveis sem saída para o mar (desembocam em lago/represa): {sorted(set(cut))}")
    out["rivers_without_sea"] = sorted(set(cut))
    return out
