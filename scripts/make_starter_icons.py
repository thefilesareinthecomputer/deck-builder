"""Draw the engine's starter icons, which every brand can use. Run by hand; outputs are committed.

    uv run python scripts/make_starter_icons.py

`brand:icon/<id>` uses the brand's own icon when its kit has one, and the starter icon otherwise, so a
new kit can place icons before it has any. Icons are alpha masks (black on transparent), recolored at
build time, drawn here from simple shapes so they carry no third-party license.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "src" / "deck_builder" / "data" / "icons"
SIZE = 256
INK = (0, 0, 0, 255)
CLEAR = (0, 0, 0, 0)  # drawn over ink, it cuts a gap


def _check(d: ImageDraw.ImageDraw) -> None:
    d.line([(48, 136), (104, 192), (208, 72)], fill=INK, width=28, joint="curve")


def _arrow(d: ImageDraw.ImageDraw) -> None:
    d.line([(40, 128), (196, 128)], fill=INK, width=28)
    d.polygon([(160, 64), (224, 128), (160, 192)], fill=INK)


def _star(d: ImageDraw.ImageDraw) -> None:
    d.polygon([(128, 24), (156, 100), (236, 100), (172, 148), (196, 228), (128, 180), (60, 228), (84, 148),
               (20, 100), (100, 100)], fill=INK)


def _chart(d: ImageDraw.ImageDraw) -> None:
    for box in ((40, 150, 84, 220), (106, 100, 150, 220), (172, 48, 216, 220)):
        d.rectangle(box, fill=INK)


def _people(d: ImageDraw.ImageDraw) -> None:
    d.ellipse((88, 32, 168, 112), fill=INK)
    d.pieslice((40, 124, 216, 300), 180, 360, fill=INK)


def _clock(d: ImageDraw.ImageDraw) -> None:
    d.ellipse((24, 24, 232, 232), outline=INK, width=24)
    d.line([(128, 128), (128, 64)], fill=INK, width=20)
    d.line([(128, 128), (176, 156)], fill=INK, width=20)


def _database(d: ImageDraw.ImageDraw) -> None:
    for y in (32, 100, 168):
        d.rounded_rectangle((44, y, 212, y + 56), radius=28, fill=INK)


def _document(d: ImageDraw.ImageDraw) -> None:
    d.polygon([(64, 20), (156, 20), (204, 68), (204, 236), (64, 236)], fill=INK)
    d.polygon([(156, 20), (156, 68), (204, 68)], fill=CLEAR)
    for y in (112, 152, 192):
        d.line([(92, y), (176, y)], fill=CLEAR, width=14)


def _layers(d: ImageDraw.ImageDraw) -> None:
    for dy in (96, 48, 0):
        d.polygon([(128, 36 + dy), (228, 84 + dy), (128, 132 + dy), (28, 84 + dy)], fill=CLEAR)
        d.polygon([(128, 36 + dy), (228, 84 + dy), (128, 132 + dy), (28, 84 + dy)], outline=INK, width=18)


def _warning(d: ImageDraw.ImageDraw) -> None:
    d.polygon([(128, 20), (244, 228), (12, 228)], fill=INK)
    d.line([(128, 92), (128, 156)], fill=CLEAR, width=24)
    d.ellipse((114, 178, 142, 206), fill=CLEAR)


def _gear(d: ImageDraw.ImageDraw) -> None:
    for k in range(8):
        a = k * math.pi / 4
        pts = []
        for da, r in ((-0.22, 76), (-0.16, 116), (0.16, 116), (0.22, 76)):
            pts.append((128 + r * math.cos(a + da), 128 + r * math.sin(a + da)))
        d.polygon(pts, fill=INK)
    d.ellipse((44, 44, 212, 212), fill=INK)
    d.ellipse((96, 96, 160, 160), fill=CLEAR)


def _shield(d: ImageDraw.ImageDraw) -> None:
    d.polygon([(128, 20), (216, 52), (210, 140), (128, 236), (46, 140), (40, 52)], fill=INK)
    d.line([(88, 128), (118, 158), (172, 100)], fill=CLEAR, width=22, joint="curve")


ICONS: dict[str, Callable[[ImageDraw.ImageDraw], None]] = {
    "arrow": _arrow, "chart": _chart, "check": _check, "clock": _clock, "database": _database,
    "document": _document, "gear": _gear, "layers": _layers, "people": _people, "shield": _shield,
    "star": _star, "warning": _warning,
}


# Original line icons on a 24-unit grid. Each stroke is a polyline or a circle (cx, cy, radius).
# Export both editable SVGs and alpha masks so the engine needs no SVG runtime.
LINE_ICONS = {
    "target": [(11,13,9), (11,13,5), (11,13,20,4), (17,4,17,7,20,7)],
    "trend": [(3,18,9,12,13,16,21,6), (15,6,21,6,21,12)],
    "cost": [(12,12,10), (16,7,10,7,8,9,8,11,10,12,14,12,16,13,16,15,14,17,8,17), (12,5,12,19)],
    "calendar": [(3,5,21,5,21,21,3,21,3,5), (3,10,21,10), (8,3,8,7), (16,3,16,7), (9,15,11,17,15,13)],
    "warehouse": [(2,21,2,8,12,3,22,8,22,21,2,21), (6,21,6,10,18,10,18,21), (6,14,18,14), (6,17,18,17)],
    "briefcase": [(2,7,22,7,22,20,2,20,2,7), (8,7,8,3,16,3,16,7), (2,11,12,14,22,11), (12,12,12,16)],
    "search": [(10,10,7), (15,15,21,21)],
    "location": [(12,9,3), (12,22,5,13,4,9,5,5,9,2,15,2,19,5,20,9,19,13,12,22)],
    "mail": [(2,5,22,5,22,19,2,19,2,5), (2,6,12,14,22,6)],
    "lock": [(5,10,19,10,19,21,5,21,5,10), (8,10,8,6,9,3,15,3,16,6,16,10), (12,14,12,17)],
    "package": [(3,7,12,2,21,7,21,17,12,22,3,17,3,7,12,12,21,7), (12,12,12,22), (8,4,17,9)],
    "truck": [(2,17,2,5,14,5,14,17,9,17), (14,9,18,9,22,14,22,17,20,17), (6,18,2.5), (17,18,2.5)],
    "store": [(2,10,5,4,19,4,22,10,20,13,17,13,15,10,12,13,9,10,7,13,4,13,2,10),
              (4,13,4,21,20,21,20,13), (10,21,10,16,14,16,14,21)],
    "building": [(4,21,4,3,15,3,15,21,4,21), (15,10,20,10,20,21,15,21), (8,7,11,7), (8,11,11,11), (8,15,11,15)],
    "report": [(4,2,20,2,20,22,4,22,4,2), (8,6,16,6), (8,17,8,14), (12,17,12,10), (16,17,16,12)],
    "presentation": [(2,4,22,4), (4,4,4,17,20,17,20,4), (12,17,12,21), (7,13,11,9,14,12,17,8)],
    "pie": [(10,3,6,5,3,9,3,15,6,19,10,21,15,20,19,17,20,14,10,14,10,3), (14,2,18,4,21,7,22,10,14,10,14,2)],
    "funnel": [(2,4,22,4,14,13,14,19,10,21,10,13,2,4)],
    "flag": [(5,22,5,3,13,3,14,5,21,5,21,14,14,14,13,12,5,12)],
    "timer": [(12,14,8), (9,2,15,2), (12,2,12,6), (12,14,15,10), (18,8,20,6)],
    "clipboard": [(8,5,4,5,4,22,20,22,20,5,16,5), (8,3,16,3,16,7,8,7,8,3), (8,14,11,17,16,11)],
    "card": [(2,5,22,5,22,19,2,19,2,5), (2,10,22,10), (6,15,10,15)],
    "wallet": [(20,8,20,4,4,4,3,6,4,8,21,8,21,20,3,20,3,6), (21,12,15,12,15,16,21,16)],
    "phone": [(6,2,18,2,18,22,6,22,6,2), (10,18,14,18)],
    "screen": [(2,3,22,3,22,17,2,17,2,3), (12,17,12,21), (8,21,16,21)],
    "code": [(7,7,2,12,7,17), (17,7,22,12,17,17), (14,4,10,20)],
    "download": [(12,3,12,15), (7,10,12,15,17,10), (3,15,3,21,21,21,21,15)],
    "upload": [(12,15,12,3), (7,8,12,3,17,8), (3,15,3,21,21,21,21,15)],
    "folder": [(2,5,9,5,12,8,22,8,22,20,2,20,2,5)],
    "chat": [(3,4,21,4,21,17,10,17,5,21,5,17,3,17,3,4), (7,9,17,9), (7,13,13,13)],
    "team": [(9,7,4), (2,21,2,18,4,15,7,14,11,14,14,15,16,18,16,21), (16,4,19,6,19,9,16,11), (19,15,22,18,22,21)],
    "network": [(12,5,3), (5,18,3), (19,18,3), (12,8,12,12), (5,15,5,12,19,12,19,15)],
    "settings": [(3,7,7,7), (13,7,21,7), (10,7,3), (3,17,11,17), (17,17,21,17), (14,17,3)],
    "scale": [(12,2,12,21), (6,21,18,21), (4,6,20,6), (5,6,2,14,8,14,5,6), (19,6,16,14,22,14,19,6)],
    "book": [(12,6,7,4,2,4,2,18,7,18,12,20,17,18,22,18,22,4,17,4,12,6,12,20)],
    "tag": [(3,3,12,3,22,13,13,22,3,12,3,3), (8,8,1.5)],
    "bolt": [(14,2,4,14,11,14,10,22,20,9,13,9,14,2)],
    "globe": [(12,12,10), (2,12,22,12), (12,2,8,8,8,16,12,22,16,16,16,8,12,2)],
}


def line_icon(name: str, strokes: list[tuple[float, ...]]) -> None:
    scale = 32
    image = Image.new("RGBA", (24 * scale, 24 * scale), CLEAR)
    draw = ImageDraw.Draw(image)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" '
           'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">']
    for stroke in strokes:
        if len(stroke) == 3:
            x, y, r = stroke
            svg.append(f'<circle cx="{x}" cy="{y}" r="{r}"/>')
            draw.circle((x * scale, y * scale), (r + 1) * scale, outline=INK, width=2 * scale)
        else:
            coords = " ".join(map(str, stroke))
            svg.append(f'<polyline points="{coords}"/>')
            points = [(x * scale, y * scale) for x, y in zip(stroke[::2], stroke[1::2], strict=True)]
            draw.line(points, fill=INK, width=2 * scale, joint="curve")
            for point in points:
                draw.circle(point, scale, fill=INK)
    (OUT / f"{name}.svg").write_text("\n".join([*svg, "</svg>", ""]), encoding="utf-8")
    image.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(OUT / f"{name}.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in ICONS.items():
        im = Image.new("RGBA", (SIZE, SIZE), CLEAR)
        draw(ImageDraw.Draw(im))
        im.save(OUT / f"{name}.png")
    for name, strokes in LINE_ICONS.items():
        line_icon(name, strokes)
    print(f"wrote {len(ICONS) + len(LINE_ICONS)} icons to {OUT}")


if __name__ == "__main__":
    main()
