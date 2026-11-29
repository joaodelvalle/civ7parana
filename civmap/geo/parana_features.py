"""Hand-curated geography of Paraná that public datasets don't carry at this
scale: bays, reservoirs, islands, natural wonders, parks and resource regions.
Coordinates are lon, lat (WGS84). Everything here is editable."""

# Bays and estuaries, drawn as polylines and widened (km) into water.
BAYS = {
    "Baía de Paranaguá": ([(-48.72, -25.45), (-48.60, -25.48), (-48.48, -25.50), (-48.36, -25.52), (-48.30, -25.55)], 6.5),
    "Baía das Laranjeiras": ([(-48.45, -25.50), (-48.40, -25.38), (-48.33, -25.30)], 5.5),
    "Baía de Antonina": ([(-48.72, -25.45), (-48.68, -25.42)], 4.0),
    "Baía de Guaratuba": ([(-48.76, -25.86), (-48.66, -25.87), (-48.57, -25.87)], 5.0),
    "Baía da Babitonga": ([(-48.82, -26.22), (-48.72, -26.20), (-48.62, -26.18), (-48.66, -26.28)], 5.5),
    "Baía de Guaraqueçaba": ([(-48.33, -25.30), (-48.30, -25.25), (-48.20, -25.22)], 4.5),
}

# Reservoirs: stretch of a named river around a point, widened (km).
RESERVOIRS = {
    "Itaipu": ("Paraná", [(-54.35, -24.75), (-54.45, -25.05), (-54.55, -25.35)], 8.0),
    "Porto Primavera": ("Paraná", [(-53.15, -22.45), (-53.05, -22.15)], 6.0),
    "Rosana": ("Paranapanema", [(-52.85, -22.60), (-52.55, -22.55)], 5.0),
    "Taquaruçu": ("Paranapanema", [(-52.05, -22.55), (-51.80, -22.62)], 4.5),
    "Capivara": ("Paranapanema", [(-51.40, -22.65), (-51.00, -22.78), (-50.75, -22.85)], 6.0),
    "Chavantes": ("Paranapanema", [(-49.85, -23.10), (-49.62, -23.15), (-49.50, -23.25)], 6.0),
    "Foz do Areia": ("Iguaçu", [(-51.75, -26.02), (-51.50, -26.00)], 5.0),
    "Segredo": ("Iguaçu", [(-52.10, -25.85), (-51.95, -25.92)], 4.5),
    "Salto Santiago": ("Iguaçu", [(-52.70, -25.60), (-52.45, -25.70)], 5.0),
    "Salto Osório": ("Iguaçu", [(-53.05, -25.55), (-52.85, -25.58)], 4.0),
    "Salto Caxias": ("Iguaçu", [(-53.55, -25.55), (-53.30, -25.55)], 4.5),
    "Mauá": ("Tibagi", [(-50.72, -24.07), (-50.68, -24.00)], 3.5),
}

# Islands that are too thin for the coarse coastline: polylines forced to land.
ISLANDS = {
    "Ilha do Mel": [(-48.34, -25.52), (-48.32, -25.57)],
    "Ilha das Peças": [(-48.38, -25.44), (-48.35, -25.42)],
    "Superagui": [(-48.28, -25.42), (-48.18, -25.34), (-48.12, -25.30)],
    "Ilha do Cardoso": [(-48.05, -25.18), (-47.97, -25.08)],
    "Ilha Comprida": [(-47.88, -24.98), (-47.72, -24.88), (-47.55, -24.77), (-47.43, -24.70)],
    "Ilha de São Francisco": [(-48.63, -26.22), (-48.55, -26.28), (-48.58, -26.33)],
    "Ilha do Mel (Encantadas)": [(-48.32, -25.57)],
}

# Natural wonders. features = game wonders to try in order; prepare = terrain/biome the
# game requires (from YnAMP's notes), applied around the spot only if the first try fails.
WONDERS = [
    {"features": ["FEATURE_IGUAZU_FALLS", "FEATURE_NACHI_FALLS", "FEATURE_GULLFOSS"], "name": "Cataratas do Iguaçu",
     "lon": -54.44, "lat": -25.69, "radius": 6,
     "prepare": [{"terrain": "TERRAIN_HILL", "biome": "BIOME_TROPICAL", "ring": 0},
                 {"terrain": "TERRAIN_HILL", "biome": "BIOME_TROPICAL", "ring": 1}]},
    {"features": ["FEATURE_ZHANGJIAJIE"], "name": "Vila Velha", "lon": -50.03, "lat": -25.24, "radius": 5,
     "prepare": [{"terrain": "TERRAIN_HILL", "biome": "BIOME_GRASSLAND", "ring": 1},
                 {"terrain": "TERRAIN_MOUNTAIN", "biome": "BIOME_GRASSLAND", "ring": 1},
                 {"terrain": "TERRAIN_HILL", "biome": "BIOME_TROPICAL", "ring": 1},
                 {"terrain": "TERRAIN_FLAT", "biome": "BIOME_PLAINS", "ring": 1}]},
    {"features": ["FEATURE_GRAND_CANYON"], "name": "Cânion Guartelá", "lon": -50.32, "lat": -24.56, "radius": 6,
     "prepare": [{"terrain": "TERRAIN_FLAT", "biome": "BIOME_DESERT", "ring": 2}], "clearRivers": 3},
    {"features": ["FEATURE_MACHAPUCHARE", "FEATURE_TORRES_DEL_PAINE"], "name": "Pico Paraná", "lon": -48.81, "lat": -25.25,
     "radius": 3, "prepare": [{"terrain": "TERRAIN_MOUNTAIN", "biome": "BIOME_TROPICAL", "ring": 1}]},
    {"features": ["FEATURE_REDWOOD_FOREST"], "name": "Floresta das Araucárias", "lon": -51.33, "lat": -26.42,
     "radius": 3, "prepare": [{"terrain": "TERRAIN_FLAT", "biome": "BIOME_GRASSLAND", "ring": 1}]},
]

# Land areas where the dominant vegetation is known: (name, lon/lat polygon)
CAMPOS_GERAIS = [(-50.55, -24.20), (-49.55, -24.10), (-49.45, -25.10), (-50.10, -25.55), (-50.60, -25.20)]
CERRADO = [(-49.95, -24.45), (-49.35, -24.05), (-49.25, -24.35), (-49.80, -24.65)]
IGUACU_PARK = [(-54.50, -25.35), (-53.70, -25.20), (-53.40, -25.45), (-54.10, -25.70), (-54.50, -25.65)]

# Resource hints: resource -> (where, how many). "where" is a zone name handled in parana.py.
RESOURCE_HINTS = [
    ("RESOURCE_HORSES", "campos", 5),
    ("RESOURCE_WOOL", "campos", 4),
    ("RESOURCE_FISH", "litoral_agua", 8),
    ("RESOURCE_PEARLS", "baias", 2),
    ("RESOURCE_COTTON", "norte", 4),
    ("RESOURCE_COFFEE", "norte", 4),
    ("RESOURCE_SUGAR", "noroeste", 3),
    ("RESOURCE_WINE", "sudoeste", 2),
    ("RESOURCE_SALT", "litoral", 1),
    ("RESOURCE_IRON", "planalto", 3),
    ("RESOURCE_GOLD", "serra", 2),
    ("RESOURCE_MARBLE", "planalto", 2),
    ("RESOURCE_FURS", "araucaria", 2),
    ("RESOURCE_HIDES", "campos", 3),
    ("RESOURCE_COAL", "carvao", 2),
    ("RESOURCE_TEA", "araucaria", 2),
]

# Roads over the Serra do Mar and other escarpments: (name, from lon/lat, to lon/lat).
# Each becomes a guaranteed walkable pass (no mountains, no cliffs).
PASSES = [
    ("Estrada da Graciosa", (-48.71, -25.43), (-49.08, -25.37)),
    ("BR-277 Paranaguá–Curitiba", (-48.60, -25.52), (-49.15, -25.53)),
    ("Morretes", (-48.83, -25.47), (-49.05, -25.45)),
    ("BR-376 Guaratuba", (-48.62, -25.88), (-49.20, -25.93)),
    ("Garuva", (-48.85, -26.03), (-49.20, -26.05)),
    ("Serra Dona Francisca (SC)", (-48.85, -26.30), (-49.38, -26.25)),
    ("Guaraqueçaba", (-48.40, -25.30), (-49.05, -25.30)),
    ("Vale do Ribeira", (-49.26, -24.82), (-49.31, -25.19)),
    ("Escarpa Devoniana (BR-277)", (-49.80, -25.40), (-50.10, -25.12)),
    ("Escarpa Devoniana (Castro)", (-49.75, -24.85), (-50.05, -24.78)),
    ("Serra da Esperança", (-51.10, -25.45), (-51.45, -25.40)),
]
