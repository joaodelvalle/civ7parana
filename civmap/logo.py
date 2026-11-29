"""Map logo: the homeland drawn as a gold silhouette over dark water and
neighbours, in the colours of Civ VII's setup screens."""
import math

from PIL import Image, ImageDraw, ImageFilter

from . import legend

SQRT3 = math.sqrt(3)
BG = (14, 17, 24)
NEIGHBOUR = (34, 38, 46)
OCEAN = (18, 30, 52)
WATER = (64, 104, 150)
GOLD = (196, 170, 118)
GOLD_DARK = (150, 124, 80)
GOLD_LINE = (226, 204, 150)


def render(proj, out_path, size=(1024, 680), pad=4):
    w, h = proj.width, proj.height
    home = [(c, r) for r in range(h) for c in range(w) if proj.regions and proj.regions[r][c] == "H"]
    c0 = max(0, min(c for c, _ in home) - pad)
    c1 = min(w - 1, max(c for c, _ in home) + pad)
    r0 = max(0, min(r for _, r in home) - pad)
    r1 = min(h - 1, max(r for _, r in home) + pad)
    scale = 3
    W, H = size[0] * scale, size[1] * scale
    rad = min(W / ((c1 - c0 + 1.5) * SQRT3), H / ((r1 - r0 + 1.5) * 1.5))
    hw, vs = SQRT3 * rad, 1.5 * rad
    ox = (W - hw * (c1 - c0 + 1.5)) / 2
    oy = (H - vs * (r1 - r0 + 1) - rad) / 2

    def center(c, r):
        shift = 0.5 if (h - 1 - r) % 2 == 1 else 0.0
        return ox + hw * (c - c0 + 0.5 + shift), oy + rad + vs * (r - r0)

    def hexagon(cx, cy, k=1.04):
        return [(cx + rad * k * math.cos(math.radians(60 * i - 30)),
                 cy + rad * k * math.sin(math.radians(60 * i - 30))) for i in range(6)]

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    mask = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mask)
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            ch = proj.rows[r][c]
            cx, cy = center(c, r)
            if ch == "~":
                col = OCEAN
            elif ch in ".=":
                col = WATER
            elif proj.regions[r][c] == "H":
                col = GOLD_DARK if ch.isupper() or ch == "^" else GOLD
                dm.polygon(hexagon(cx, cy), fill=255)
            else:
                col = NEIGHBOUR
            d.polygon(hexagon(cx, cy), fill=col)
    # gold rim around the homeland, soft glow
    edge = mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
    glow = edge.filter(ImageFilter.GaussianBlur(10 * scale))
    img = Image.composite(Image.new("RGB", (W, H), GOLD_LINE), img, glow.point(lambda v: min(255, v * 2) // 3))
    img = Image.composite(Image.new("RGB", (W, H), GOLD_LINE), img, edge)
    # vignette
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse((-W * 0.15, -H * 0.2, W * 1.15, H * 1.2), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(60 * scale))
    img = Image.composite(img, Image.new("RGB", (W, H), BG), vig)
    img = img.resize(size, Image.LANCZOS)
    img.save(out_path)
    return out_path
