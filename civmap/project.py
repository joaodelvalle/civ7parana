"""A map project is a folder under maps/<name>/ with:

  map.json     settings (name, size, players, options)
  terrain.txt  one char per hex (see legend.py), north at the top
  region.txt   optional, same size: H = homeland, D = distant lands
  features.txt optional, same size: F forest, R rainforest, M mangrove, W marsh,
               S savanna woodland, T taiga, '.' none (see legend.FEATURES)
  rivers.json  optional: [{"name", "kind": "navigable"|"minor", "path": [[col,row], ...]}]
               paths run source -> mouth, in terrain.txt coordinates
  cities.json  optional: [{"name", "hex": [col,row]}] real names given to settlements
               founded nearby, in priority order
"""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import legend

ROOT = Path(__file__).resolve().parent.parent
MAPS_DIR = ROOT / "maps"
BUILD_DIR = ROOT / "build"

DEFAULT_SETTINGS = {
    "name": "Meu Mapa",
    "description": "Mapa customizado feito com civ7-map-builder.",
    "author": "joao",
    "players": {"default": 4, "homeland": 4, "distant": 0, "min": 2, "max": 8},
    "latitude": {"top": 60, "bottom": -60},
    "wrapX": False,
    "naturalWonders": 4,
    "options": {
        "autoHills": False,   # let the game add extra hills on top of yours
        "lakes": False,       # let the game add random lakes
        "rivers": True,       # game models rivers from elevation/rainfall
        "features": True,     # forests, marshes, reefs, etc.
        "resources": True,
        "snow": True,
        "discoveries": True,
        "cliffs": False,      # cliffs from elevation (they block movement between hexes)
        "paintElevation": True,  # send elevation.json to the game (False = game builds its own)
    },
    # Optional fixed starts, [col, row] counted from the top-left of terrain.txt.
    # The first one goes to player 0 (normally you).
    "starts": [],
    "seed": 1,
}


def slug(text):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "map"


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


@dataclass
class MapProject:
    key: str
    path: Path
    settings: dict
    rows: list            # terrain rows, north first
    regions: list = field(default_factory=list)
    features: list = field(default_factory=list)
    rivers: list = field(default_factory=list)
    cities: list = field(default_factory=list)
    elevation: list = field(default_factory=list)   # rows north-first, metres-ish 0..2048

    @property
    def width(self):
        return len(self.rows[0])

    @property
    def height(self):
        return len(self.rows)

    @property
    def mod_id(self):
        return f"{slug(self.settings['author'])}-{slug(self.key)}"

    def region_at(self, col, row):
        if self.regions:
            ch = self.regions[row][col]
            if ch in (legend.REGION_HOMELAND, legend.REGION_DISTANT):
                return ch
        return legend.REGION_HOMELAND

    # ---------- io ----------
    @classmethod
    def load(cls, key):
        path = MAPS_DIR / key
        if not path.is_dir():
            raise SystemExit(f"Mapa '{key}' não encontrado em {path}")
        raw = json.loads((path / "map.json").read_text(encoding="utf-8"))
        settings = _merge(DEFAULT_SETTINGS, raw)
        rows = _read_grid(path / "terrain.txt")
        regions = _read_grid(path / "region.txt") if (path / "region.txt").exists() else []
        features = _read_grid(path / "features.txt") if (path / "features.txt").exists() else []
        rivers = json.loads((path / "rivers.json").read_text(encoding="utf-8")) if (path / "rivers.json").exists() else []
        cities = json.loads((path / "cities.json").read_text(encoding="utf-8")) if (path / "cities.json").exists() else []
        elevation = json.loads((path / "elevation.json").read_text()) if (path / "elevation.json").exists() else []
        proj = cls(key, path, settings, rows, regions, features, rivers, cities, elevation)
        proj.validate()
        return proj

    def save(self):
        self.path.mkdir(parents=True, exist_ok=True)
        (self.path / "map.json").write_text(
            json.dumps(self.settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (self.path / "terrain.txt").write_text("\n".join(self.rows) + "\n", encoding="utf-8")
        if self.regions:
            (self.path / "region.txt").write_text("\n".join(self.regions) + "\n", encoding="utf-8")
        if self.features:
            (self.path / "features.txt").write_text("\n".join(self.features) + "\n", encoding="utf-8")
        if self.rivers:
            (self.path / "rivers.json").write_text(json.dumps(self.rivers, ensure_ascii=False), encoding="utf-8")
        if self.elevation:
            (self.path / "elevation.json").write_text(
                "[\n" + ",\n".join(json.dumps(r) for r in self.elevation) + "\n]\n", encoding="utf-8")
        if self.cities:
            (self.path / "cities.json").write_text(json.dumps(self.cities, ensure_ascii=False, indent=0), encoding="utf-8")

    # ---------- checks ----------
    def validate(self):
        errors = []
        w = self.width
        for i, r in enumerate(self.rows):
            if len(r) != w:
                errors.append(f"terrain.txt linha {i + 1}: {len(r)} colunas, esperado {w}")
            bad = sorted(set(r) - set(legend.TILES))
            if bad:
                errors.append(f"terrain.txt linha {i + 1}: caracteres desconhecidos {bad}")
        for nm, grid in (("region.txt", self.regions), ("features.txt", self.features)):
            if grid and (len(grid) != self.height or any(len(r) != w for r in grid)):
                errors.append(f"{nm} precisa ter o mesmo tamanho de terrain.txt")
        for rv in self.rivers:
            for a, b in zip(rv["path"], rv["path"][1:]):
                if _hexdist(a, b, self.height) != 1:
                    errors.append(f"rio {rv['name']}: {a} -> {b} não são vizinhos")
                    break
        if not (10 <= w <= 230 and 10 <= self.height <= 130):
            errors.append(f"tamanho {w}x{self.height} fora do razoável (10..230 x 10..130)")
        for s in self.settings.get("starts", []):
            c, r = s
            if not (0 <= r < self.height and 0 <= c < w):
                errors.append(f"start {s} fora do mapa")
            elif self.rows[r][c] in legend.WATER or self.rows[r][c] in "^=":
                errors.append(f"start {s} está em água/montanha ('{self.rows[r][c]}')")
        if errors:
            raise SystemExit("Erros no mapa:\n  - " + "\n  - ".join(errors))

    def stats(self):
        counts = {}
        for r in self.rows:
            for ch in r:
                counts[ch] = counts.get(ch, 0) + 1
        land = sum(v for k, v in counts.items() if k in legend.LAND)
        total = self.width * self.height
        distant = 0
        if self.regions:
            for ri, r in enumerate(self.rows):
                for ci, ch in enumerate(r):
                    if ch in legend.LAND and self.region_at(ci, ri) == legend.REGION_DISTANT:
                        distant += 1
        return {"size": f"{self.width}x{self.height}", "land_pct": round(100 * land / total, 1),
                "land_tiles": land, "distant_land_tiles": distant, "counts": counts}


def _read_grid(p):
    lines = p.read_text(encoding="utf-8").splitlines()
    return [ln.rstrip("\r") for ln in lines if ln.strip() != ""]


def _hexdist(a, b, height):
    """Hex distance between two terrain.txt [col,row] cells (odd game rows shifted east)."""
    def cube(col, row):
        y = height - 1 - row
        q = col - (y - (y & 1)) // 2
        return q, y, -q - y
    (x1, y1, z1), (x2, y2, z2) = cube(*a), cube(*b)
    return max(abs(x1 - x2), abs(y1 - y2), abs(z1 - z2))
