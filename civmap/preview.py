"""Render a map project to a PNG with real hex geometry (Civ VII uses
pointy-top hexes with odd rows shifted half a hex to the east)."""
import math

from PIL import Image, ImageDraw, ImageFont

from . import legend

SQRT3 = math.sqrt(3)


def _font(size):
    for name in ("DejaVuSans.ttf", "Arial.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(proj, out_path, target_width=1600):
    w, h = proj.width, proj.height
    # hex "radius" so the map is about target_width wide
    r = max(3.0, target_width / ((w + 0.5) * SQRT3))
    hw = SQRT3 * r          # hex width
    vstep = 1.5 * r         # row spacing
    margin = 24
    legend_h = 110
    img_w = int(hw * (w + 0.5) + 2 * margin)
    img_h = int(vstep * (h - 1) + 2 * r + 2 * margin + legend_h)
    img = Image.new("RGB", (img_w, img_h), (16, 20, 28))
    d = ImageDraw.Draw(img)

    def center(col, row):
        y_game = h - 1 - row
        shift = 0.5 if y_game % 2 == 1 else 0.0
        cx = margin + hw * (col + 0.5 + shift)
        cy = margin + r + vstep * row
        return cx, cy

    def hexagon(cx, cy, rad):
        return [(cx + rad * math.cos(math.radians(60 * i - 30)),
                 cy + rad * math.sin(math.radians(60 * i - 30))) for i in range(6)]

    for row in range(h):
        for col in range(w):
            ch = proj.rows[row][col]
            cx, cy = center(col, row)
            color = legend.COLORS[ch]
            if ch in legend.LAND and proj.region_at(col, row) == legend.REGION_DISTANT:
                color = tuple(int(c * 0.8 + 40) for c in color)  # washed-out = distant lands
            d.polygon(hexagon(cx, cy, r + 0.5), fill=color)
            if ch == "^":
                d.polygon([(cx - r * 0.55, cy + r * 0.4), (cx, cy - r * 0.55),
                           (cx + r * 0.55, cy + r * 0.4)], fill=(235, 235, 235))
            elif ch.isupper():
                d.arc([cx - r * 0.5, cy - r * 0.3, cx + r * 0.5, cy + r * 0.5], 200, 340,
                      fill=(30, 30, 30), width=max(1, int(r / 6)))

    # homeland / distant border
    if proj.regions:
        for row in range(h):
            for col in range(w):
                if proj.rows[row][col] in legend.LAND and proj.region_at(col, row) == legend.REGION_DISTANT:
                    cx, cy = center(col, row)
                    d.polygon(hexagon(cx, cy, r * 0.35), outline=(255, 255, 255))

    # starts
    font = _font(max(10, int(r * 1.1)))
    for i, (col, row) in enumerate(proj.settings.get("starts", [])):
        cx, cy = center(col, row)
        rr = r * 0.9
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(220, 40, 40), outline=(255, 255, 255))
        d.text((cx, cy), str(i), fill="white", font=font, anchor="mm")

    # coordinate ticks every 10 cols/rows (text-file coordinates)
    small = _font(11)
    for col in range(0, w, 10):
        cx, _ = center(col, 0)
        d.text((cx, 4), str(col), fill=(200, 200, 200), font=small, anchor="mt")
    for row in range(0, h, 10):
        _, cy = center(0, row)
        d.text((4, cy), str(row), fill=(200, 200, 200), font=small, anchor="lm")

    # legend
    st = proj.stats()
    y0 = img_h - legend_h + 10
    title = _font(18)
    d.text((margin, y0), f"{proj.settings['name']}  —  {st['size']}, {st['land_pct']}% terra",
           fill="white", font=title)
    x = margin
    y = y0 + 34
    for ch in "~.^gpdjtGP":
        d.rectangle([x, y, x + 16, y + 16], fill=legend.COLORS[ch])
        label = legend.NAMES_PT[ch]
        d.text((x + 22, y + 8), label, fill=(220, 220, 220), font=small, anchor="lm")
        x += 30 + int(d.textlength(label, font=small))
        if x > img_w - 160:
            x, y = margin, y + 24
    note = "círculos vermelhos = inícios fixos (0 = você)"
    if proj.regions:
        note += "   ·   tons claros com contorno = Distant Lands"
    d.text((margin, img_h - 16), note, fill=(170, 170, 170), font=small, anchor="lm")

    img.save(out_path)
    return out_path
