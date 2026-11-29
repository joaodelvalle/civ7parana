"""Fast checks of the Python side. Run: python -m pytest"""
import json

import pytest

from civmap import build as builder
from civmap import checks, legend
from civmap.geo.grid import HexGrid
from civmap.project import MapProject, _hexdist


@pytest.fixture(scope="module", params=["ilha-teste", "parana"])
def proj(request):
    return MapProject.load(request.param)


def test_grid_neighbours_are_at_distance_one():
    g = HexGrid(cols=20, rows=12, hex_km=7.0, lon_west=-50, lat_south=-25)
    for y in range(g.rows):
        for c in range(g.cols):
            for n in g.neighbors(c, y):
                assert g.distance((c, y), n) == 1


def test_grid_to_hex_roundtrip():
    g = HexGrid(cols=30, rows=20, hex_km=7.0, lon_west=-50, lat_south=-25)
    for y in range(g.rows):
        for c in range(g.cols):
            assert g.to_hex(*g.center(c, y)) == (c, y)


def test_text_neighbours_match_hexdist():
    h = 9
    for r in range(h):
        for c in range(9):
            for n in checks.neighbors(c, r, 9, h):
                assert _hexdist((c, r), n, h) == 1


def test_map_uses_only_known_tiles(proj):
    for row in proj.rows:
        assert set(row) <= set(legend.TILES)


def test_rivers_are_contiguous(proj):
    for rv in proj.rivers:
        for a, b in zip(rv["path"], rv["path"][1:]):
            assert _hexdist(a, b, proj.height) == 1, rv["name"]


def test_navigable_rivers_share_one_water_network():
    from civmap import elevation
    p = MapProject.load("parana")
    problems = elevation.navigation_report(p, log=lambda *_: None)
    assert not [x for x in problems if "partido" in x or "fora" in x]


def test_build_writes_a_complete_mod(proj, tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "BUILD_DIR", tmp_path)
    out = builder.build(proj)
    assert (out / f"{proj.mod_id}.modinfo").exists()
    assert (out / "config" / "config.xml").exists()
    assert (out / "data" / "maps.xml").exists()
    js = (out / "maps" / f"{proj.key}-map.js").read_text(encoding="utf-8")
    assert "{{" not in js
    data = json.loads(js.split("const MAP = ", 1)[1].split(";\n", 1)[0])
    assert data["width"] == proj.width and data["height"] == proj.height
