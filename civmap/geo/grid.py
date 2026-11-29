"""Georeferenced hex grid.

Hex centres use the same layout as Civ VII: pointy-top hexes, game row y=0 is
the south edge and odd game rows are shifted half a hex east. A simple
equirectangular projection around the map centre is plenty at ~7 km per hex.
"""
import math
from dataclasses import dataclass

KM_PER_DEG_LAT = 110.95


@dataclass
class HexGrid:
    cols: int
    rows: int
    hex_km: float       # distance between neighbouring hex centres in a row
    lon_west: float
    lat_south: float

    @property
    def lat0(self):
        return self.lat_south + self.rows * self.row_km / 2 / KM_PER_DEG_LAT

    @property
    def row_km(self):
        return self.hex_km * math.sqrt(3) / 2

    @property
    def km_per_deg_lon(self):
        return KM_PER_DEG_LAT * math.cos(math.radians(self.lat0))

    def center(self, col, y):
        """lon/lat of the centre of hex (col, game_y)."""
        x_km = (col + 0.5 + (0.5 if y % 2 else 0.0)) * self.hex_km
        y_km = (y + 0.5) * self.row_km
        return self.lon_west + x_km / self.km_per_deg_lon, self.lat_south + y_km / KM_PER_DEG_LAT

    def bounds(self):
        lon_e = self.lon_west + (self.cols + 1) * self.hex_km / self.km_per_deg_lon
        lat_n = self.lat_south + (self.rows + 0.5) * self.row_km / KM_PER_DEG_LAT
        return self.lon_west, self.lat_south, lon_e, lat_n

    def to_hex(self, lon, lat):
        """Nearest hex (col, game_y) for a lon/lat point."""
        y_km = (lat - self.lat_south) * KM_PER_DEG_LAT
        x_km = (lon - self.lon_west) * self.km_per_deg_lon
        best, bd = None, 1e18
        yc = int(round(y_km / self.row_km - 0.5))
        for y in (yc - 1, yc, yc + 1):
            if not 0 <= y < self.rows:
                continue
            c = int(round(x_km / self.hex_km - 0.5 - (0.5 if y % 2 else 0)))
            for col in (c - 1, c, c + 1):
                if not 0 <= col < self.cols:
                    continue
                lo, la = self.center(col, y)
                d = ((lo - lon) * self.km_per_deg_lon) ** 2 + ((la - lat) * KM_PER_DEG_LAT) ** 2
                if d < bd:
                    best, bd = (col, y), d
        return best

    def neighbors(self, col, y):
        """The six neighbours (odd game rows shifted east)."""
        if y % 2:
            deltas = [(-1, 0), (1, 0), (0, 1), (1, 1), (0, -1), (1, -1)]
        else:
            deltas = [(-1, 0), (1, 0), (-1, 1), (0, 1), (-1, -1), (0, -1)]
        for dc, dy in deltas:
            c, yy = col + dc, y + dy
            if 0 <= c < self.cols and 0 <= yy < self.rows:
                yield c, yy

    def distance(self, a, b):
        def cube(col, y):
            q = col - (y - (y & 1)) // 2
            return q, y, -q - y
        (x1, y1, z1), (x2, y2, z2) = cube(*a), cube(*b)
        return max(abs(x1 - x2), abs(y1 - y2), abs(z1 - z2))
