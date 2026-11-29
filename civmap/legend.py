"""Tile legend: one character per hex in terrain.txt.

Lowercase = flat, uppercase = hills. Rows run north (top of the file) to
south (bottom), which is the opposite of Civ VII's y axis (y=0 is south);
the build step flips them.
"""

# char -> (terrain, biome)
TILES = {
    "~": ("TERRAIN_OCEAN", "BIOME_MARINE"),
    ".": ("TERRAIN_COAST", "BIOME_MARINE"),   # shallow water; inside land it becomes a lake
    "=": ("TERRAIN_NAVIGABLE_RIVER", None),   # navigable river (biome from neighbours)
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
RIVER = "="
LAND = set(TILES) - WATER

# Preview colours (RGB)
COLORS = {
    "~": (28, 62, 112),
    "=": (70, 150, 220),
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
    "~": "oceano", ".": "costa/lago", "^": "montanha", "=": "rio navegável",
    "g": "pradaria", "p": "planície", "d": "deserto", "j": "tropical", "t": "tundra",
    "G": "colinas (pradaria)", "P": "colinas (planície)", "D": "colinas (deserto)",
    "J": "colinas (tropical)", "T": "colinas (tundra)",
}

# features.txt: one char per hex, '.' = none / let the game decide
FEATURES = {
    "F": "FEATURE_FOREST", "R": "FEATURE_RAINFOREST", "M": "FEATURE_MANGROVE",
    "W": "FEATURE_MARSH", "S": "FEATURE_SAVANNA_WOODLAND", "T": "FEATURE_TAIGA",
    "L": "FEATURE_LOTUS", "C": "FEATURE_REEF",
}
FEATURE_COLORS = {"F": (20, 70, 30), "R": (10, 60, 20), "M": (60, 90, 50), "W": (90, 140, 120),
                  "S": (150, 140, 60), "T": (40, 70, 50),
                  "L": (240, 150, 200), "C": (250, 120, 90)}

# region.txt: H = homeland (where players start), D = Distant Lands, anything else = auto
REGION_HOMELAND = "H"
REGION_DISTANT = "D"
