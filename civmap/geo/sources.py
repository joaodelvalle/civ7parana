"""Loading of the public geodata kept in data/ (see data/README.md)."""
import json
from functools import lru_cache
from pathlib import Path

from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.prepared import prep

DATA = Path(__file__).resolve().parent.parent.parent / "data"


@lru_cache(None)
def admin1():
    """{code: (name, geometry)} for states/provinces, e.g. 'BR-PR', 'PY-10', 'AR-N'."""
    d = json.loads((DATA / "ne_admin1.geojson").read_text(encoding="utf-8"))
    return {f["properties"]["iso_3166_2"]: (f["properties"]["name"], shape(f["geometry"]))
            for f in d["features"]}


@lru_cache(None)
def lakes():
    d = json.loads((DATA / "ne_lakes.geojson").read_text(encoding="utf-8"))
    return [(f["properties"].get("name"), shape(f["geometry"])) for f in d["features"]]


@lru_cache(None)
def ne_rivers():
    d = json.loads((DATA / "ne_rivers.geojson").read_text(encoding="utf-8"))
    out = {}
    for f in d["features"]:
        name = f["properties"].get("name")
        if name:
            g = shape(f["geometry"])
            out[name] = unary_union([out[name], g]) if name in out else g
    return out


@lru_cache(None)
def municipalities(uf_code):
    """[(name, lon, lat, geometry)] from IBGE meshes (tbrugz/geodata-br)."""
    d = json.loads((DATA / f"mun-{uf_code}.json").read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        g = shape(f["geometry"])
        p = g.representative_point()
        out.append((f["properties"]["name"], p.x, p.y, g))
    return out


def prepared(geom):
    return prep(geom)
