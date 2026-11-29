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


def render_icon(proj, out_path, size=256):
    """Round emblem in the style of Civ VII's map-type icons: the homeland as a
    gold-gradient silhouette (rivers cut in) on a dark disc with a gold rim."""
    w, h = proj.width, proj.height
    S = size * 4
    home = {(c, r) for r in range(h) for c in range(w) if proj.regions and proj.regions[r][c] == "H"}
    c0, c1 = min(c for c, _ in home), max(c for c, _ in home)
    r0, r1 = min(r for _, r in home), max(r for _, r in home)
    inner = S * 0.74
    rad = min(inner / ((c1 - c0 + 1.5) * SQRT3), inner / ((r1 - r0 + 1.5) * 1.5))
    hw, vs = SQRT3 * rad, 1.5 * rad
    ox = (S - hw * (c1 - c0 + 1.5)) / 2
    oy = (S - vs * (r1 - r0) - 2 * rad) / 2 + S * 0.01

    def center(c, r):
        shift = 0.5 if (h - 1 - r) % 2 == 1 else 0.0
        return ox + hw * (c - c0 + 0.5 + shift), oy + rad + vs * (r - r0)

    def hexagon(cx, cy, k=1.08):
        return [(cx + rad * k * math.cos(math.radians(60 * i - 30)),
                 cy + rad * k * math.sin(math.radians(60 * i - 30))) for i in range(6)]

    land = Image.new("L", (S, S), 0)
    dl = ImageDraw.Draw(land)
    for c, r in home:
        dl.polygon(hexagon(*center(c, r)), fill=255)
    # inland water of the homeland (rivers, reservoirs) belongs to the shape too
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            if proj.rows[r][c] in ".=" and sum((n in home) for n in _nb(c, r, w, h)) >= 3:
                dl.polygon(hexagon(*center(c, r)), fill=255)
    land = land.filter(ImageFilter.GaussianBlur(rad * 1.5)).point(lambda v: 255 if v > 128 else 0)
    # rivers carved as thin dark lines
    cut = Image.new("L", (S, S), 0)
    dc = ImageDraw.Draw(cut)
    for rv in proj.rivers:
        if rv["kind"] != "navigable":
            continue
        pts = [center(*t) for t in rv["path"] if tuple(t) in home or proj.rows[t[1]][t[0]] == "="]
        if len(pts) > 1:
            dc.line(pts, fill=255, width=max(3, int(rad * 0.8)), joint="curve")
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            if proj.rows[r][c] == "." and any(n in home for n in _nb(c, r, w, h)):
                cx, cy = center(c, r)
                dc.ellipse((cx - rad * 0.45, cy - rad * 0.45, cx + rad * 0.45, cy + rad * 0.45), fill=255)
    cut = cut.filter(ImageFilter.GaussianBlur(rad * 0.25)).point(lambda v: 255 if v > 110 else 0)
    shape = Image.composite(Image.new("L", (S, S), 0), land, cut)
    # drop specks (small islands) so only the state reads
    shape = shape.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9))

    def vgrad(top, bottom):
        g = Image.new("RGB", (1, S))
        for y in range(S):
            t = y / (S - 1)
            g.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
        return g.resize((S, S))

    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    disc = Image.new("L", (S, S), 0)
    ImageDraw.Draw(disc).ellipse((S * 0.03, S * 0.03, S * 0.97, S * 0.97), fill=255)
    innerd = Image.new("L", (S, S), 0)
    ImageDraw.Draw(innerd).ellipse((S * 0.075, S * 0.075, S * 0.925, S * 0.925), fill=255)
    out.paste(vgrad((248, 236, 205), (150, 116, 70)), (0, 0), disc)           # gold rim
    out.paste(vgrad((58, 52, 44), (30, 27, 24)), (0, 0), innerd)              # dark face
    shadow = shape.filter(ImageFilter.GaussianBlur(S * 0.01))
    out.paste((10, 8, 6), (int(S * 0.006), int(S * 0.01)), Image.composite(shadow, Image.new("L", (S, S), 0), innerd))
    out.paste(vgrad((252, 244, 222), (176, 138, 86)), (0, 0), Image.composite(shape, Image.new("L", (S, S), 0), innerd))
    out = out.resize((size, size), Image.LANCZOS)
    out.save(out_path)
    return out_path


def _nb(c, r, w, h):
    from .checks import neighbors
    return neighbors(c, r, w, h)
