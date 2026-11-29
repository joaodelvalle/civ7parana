"""Build terrain.txt from an image you paint (or export from a GIS tool).

Each pixel is matched to the nearest legend colour (see legend.COLORS), after
resizing the image to the map size. Paint with those colours, or just paint
land/water and let `--biomes auto` fill land with plains/grassland.
"""
from PIL import Image

from .. import legend


def _nearest(rgb, palette):
    best, bd = None, 1e18
    for ch, col in palette.items():
        d = sum((a - b) ** 2 for a, b in zip(rgb, col))
        if d < bd:
            best, bd = ch, d
    return best


def from_image(path, width, height, auto_biomes=False):
    img = Image.open(path).convert("RGB").resize((width, height), Image.NEAREST)
    px = img.load()
    palette = dict(legend.COLORS)
    if auto_biomes:
        palette = {"~": legend.COLORS["~"], "g": (255, 255, 255)}  # anything bright = land
    rows = []
    for y in range(height):
        row = []
        for x in range(width):
            rgb = px[x, y]
            if auto_biomes:
                ch = "~" if sum(rgb) < 3 * 110 else "g"
            else:
                ch = _nearest(rgb, palette)
            row.append(ch)
        rows.append(row)
    # water next to land becomes coast
    for y in range(height):
        for x in range(width):
            if rows[y][x] == "~":
                if any(rows[yy][xx] in legend.LAND
                       for yy in range(max(0, y - 1), min(height, y + 2))
                       for xx in range(max(0, x - 1), min(width, x + 2))):
                    rows[y][x] = "."
    return ["".join(r) for r in rows]
