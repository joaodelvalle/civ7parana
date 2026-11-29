"""Named rivers traced from HydroRIVERS (WWF, v1.0).

Each river is found from a seed point on it, then traced downstream until it
flows into a much bigger river (or leaves the data) and upstream along the
branch with the largest upstream area until discharge drops below `stop`.
"""
import json
import math

from .sources import DATA

RAW = DATA / "raw" / "hydrorivers_region.json"

# name: (seed lon, seed lat, min discharge at seed m3/s, stop discharge upstream m3/s, kind)
NAMED = {
    "Paraná":       (-54.30, -24.50, 3000, 1500, "navigable"),
    "Paranapanema": (-51.00, -22.75, 500, 40, "navigable"),
    "Iguaçu":       (-52.20, -25.65, 300, 8, "navigable"),
    "Iguaçu (alto)": (-49.70, -25.62, 15, 3, "navigable"),   # Curitiba -> União da Vitória
    "Ivaí":         (-53.10, -23.55, 300, 20, "navigable"),
    "Tibagi":       (-50.85, -23.75, 80, 15, "navigable"),
    "Piquiri":      (-53.20, -24.45, 100, 20, "navigable"),
    "Ribeira":      (-48.40, -24.60, 100, 20, "navigable"),
    "Cinzas":       (-50.20, -23.30, 20, 10, "navigable"),
    "Itararé":      (-49.65, -23.80, 20, 10, "navigable"),
    "Pirapó":       (-51.90, -23.00, 12, 5, "navigable"),
    "Chopim":       (-52.70, -25.90, 40, 15, "navigable"),
    "Ivinheima":    (-53.70, -22.60, 100, 30, "navigable"),
}


def load():
    rs = json.loads(RAW.read_text(encoding="utf-8"))
    return {r["id"]: r for r in rs}


def _nearest(R, lon, lat, mind):
    best, bd = None, 1e9
    for r in R.values():
        if r["dis"] < mind:
            continue
        for x, y in r["pts"]:
            d = (x - lon) ** 2 + (y - lat) ** 2
            if d < bd:
                best, bd = r, d
    return best, math.sqrt(bd)


def trace(R, seed, stop, toward=None):
    ups = {}
    for r in R.values():
        ups.setdefault(r["next"], []).append(r["id"])
    # downstream, until we join a river whose other branch is bigger than ours
    down = []
    cur = seed
    while True:
        nxt = R.get(cur["next"])
        if not nxt:
            break
        others = [R[i]["up"] for i in ups.get(nxt["id"], []) if i in R and i != cur["id"]]
        if others and max(others) > cur["up"]:
            break
        down.append(nxt)
        cur = nxt
    # upstream along largest upstream area
    up = []
    cur = seed
    while True:
        cands = [R[i] for i in ups.get(cur["id"], []) if i in R]
        if not cands:
            break
        best = max(cands, key=lambda r: r["up"])
        if toward:
            big = [r for r in cands if r["up"] >= 0.25 * best["up"]]
            best = min(big, key=lambda r: (r["pts"][0][0] - toward[0]) ** 2 + (r["pts"][0][1] - toward[1]) ** 2)
        if best["dis"] < stop:
            break
        up.append(best)
        cur = best
    reaches = list(reversed(up)) + [seed] + down        # source -> mouth
    pts = []
    for r in reaches:
        for p in r["pts"]:
            if not pts or pts[-1] != p:
                pts.append(p)
    return pts, {r["id"] for r in reaches}


def named_rivers():
    """{name: {"kind", "points" (lon,lat source->mouth), "ids"}}"""
    R = load()
    out = {}
    taken = set()
    for name, spec in NAMED.items():
        lon, lat, mind, stop, kind = spec[:5]
        toward = spec[5] if len(spec) > 5 else None
        free = {i: r for i, r in R.items() if i not in taken}
        seed, dist = _nearest(free, lon, lat, mind)
        pts, ids = trace(free, seed, stop, toward)
        taken |= ids
        out[name] = {"kind": kind, "points": pts, "ids": ids, "seed_dist": dist}
    return out, R


def minor_rivers(R, used_ids, min_dis=40):
    """Other big-enough reaches, chained into polylines (source -> mouth)."""
    keep = {i: r for i, r in R.items() if i not in used_ids and r["dis"] >= min_dis}
    heads = [r for r in keep.values()
             if not any(u in keep for u in [x["id"] for x in R.values() if x["next"] == r["id"]][:0])]
    # chain each reach into its downstream if also kept
    children = {}
    for r in keep.values():
        children.setdefault(r["next"], []).append(r["id"])
    starts = [r for r in keep.values() if r["id"] not in children]
    lines = []
    seen = set()
    for s in starts:
        pts, cur = [], s
        while cur and cur["id"] not in seen:
            seen.add(cur["id"])
            for p in cur["pts"]:
                if not pts or pts[-1] != p:
                    pts.append(p)
            cur = keep.get(cur["next"])
            if cur is None:
                # include the junction point with the receiving river
                nxt = R.get(s["next"])
        if len(pts) > 1:
            lines.append(pts)
    del heads
    return lines
