"""Tile legend: one character per hex in terrain.txt.

Lowercase = flat, uppercase = hills. Rows run north (top of the file) to
south (bottom), which is the opposite of Civ VII's y axis (y=0 is south);
the build step flips them.
"""

# char -> (terrain, biome)
TILES = {
    "~": ("TERRAIN_OCEAN", "BIOME_MARINE"),
    ".": ("TERRAIN_COAST", "BIOME_MARINE"),   # shallow water; inside land it becomes a lake
    "^": ("TERRAIN_MOUNTAIN", None),          # biome taken from neighbours (default tundra/plains)
    "g": ("TERRAIN_FLAT", "BIOME_GRASSLAND"),
    "p": ("TERRAIN_FLAT", "BIOME_PLAINS"),
    "d": ("TERRAIN_FLAT", "BIOME_DESERT"),
    "j": ("TERRAIN_FLAT", "BIOME_TROPICAL"),
    "t": ("TERRAIN_FLAT", "BIOME_TUNDRA"),
    "G": ("TERRAIN_HILL", "BIOME_GRASSLAND"),
    "P": ("TERRAIN_HILL", "BIOME_PLAINS"),
    "D": ("TERRAIN_HILL", "BIOME_DESERT"),
    "J": ("TERRAIN_HILL", "BIOME_TROPICAL"),
    "T": ("TERRAIN_HILL", "BIOME_TUNDRA"),
}

WATER = {"~", "."}
LAND = set(TILES) - WATER

# Preview colours (RGB)
COLORS = {
    "~": (28, 62, 112),
    ".": (58, 120, 176),
    "^": (120, 110, 104),
    "g": (96, 160, 72),
    "p": (176, 172, 92),
    "d": (226, 200, 132),
    "j": (40, 120, 64),
    "t": (176, 186, 172),
}
for _c in "gpdjt":
    r, g, b = COLORS[_c]
    COLORS[_c.upper()] = (int(r * 0.72), int(g * 0.72), int(b * 0.72))

NAMES_PT = {
    "~": "oceano", ".": "costa/lago", "^": "montanha",
    "g": "pradaria", "p": "planície", "d": "deserto", "j": "tropical", "t": "tundra",
    "G": "colinas (pradaria)", "P": "colinas (planície)", "D": "colinas (deserto)",
    "J": "colinas (tropical)", "T": "colinas (tundra)",
}

# region.txt: H = homeland (where players start), D = Distant Lands, anything else = auto
REGION_HOMELAND = "H"
REGION_DISTANT = "D"
