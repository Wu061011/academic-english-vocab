#!/usr/bin/env python3
"""Generate PWA / iOS icons for the vocabulary app."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "icons"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
FONT_REG = "/System/Library/Fonts/Supplemental/Georgia.ttf"


def lerp(a: int, b: int, t: float) -> int:
    return round(a + (b - a) * t)


def draw_icon(size: int = 1024, maskable: bool = False) -> Image.Image:
    img = Image.new("RGB", (size, size), "#0a695e")
    px = img.load()
    top = (10, 118, 105)
    bottom = (5, 52, 51)
    for y in range(size):
        t = y / (size - 1)
        c = tuple(lerp(top[i], bottom[i], t) for i in range(3))
        for x in range(size):
            px[x, y] = c

    draw = ImageDraw.Draw(img, "RGBA")
    # Soft light bloom in the upper left.
    draw.ellipse((-size * 0.35, -size * 0.45, size * 0.72, size * 0.55), fill=(255, 255, 255, 20))
    # Water waves near the bottom.
    for i, y in enumerate((size * 0.77, size * 0.84, size * 0.91)):
        draw.arc(
            (-size * 0.25, y, size * 0.75, y + size * 0.26),
            start=190,
            end=350,
            fill=(173, 235, 218, 80 - i * 18),
            width=max(6, size // 90),
        )
        draw.arc(
            (size * 0.25, y, size * 1.25, y + size * 0.26),
            start=190,
            end=350,
            fill=(173, 235, 218, 80 - i * 18),
            width=max(6, size // 90),
        )

    # Aa monogram, kept inside the maskable safe zone.
    scale = 0.72 if maskable else 0.84
    font_size = int(size * 0.40 * scale)
    font = ImageFont.truetype(FONT_BOLD, font_size)
    text = "Aa"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (size - tw) / 2 - bbox[0]
    ty = size * (0.45 if not maskable else 0.45) - th / 2 - bbox[1]
    draw.text((tx + size * 0.008, ty + size * 0.012), text, font=font, fill=(0, 30, 28, 70))
    draw.text((tx, ty), text, font=font, fill=(250, 255, 253, 255))

    # Small droplet accent to the upper-right of the monogram.
    drop_x = size * 0.735
    drop_y = size * 0.24
    r = size * 0.052
    drop = [
        (drop_x, drop_y - r * 2.4),
        (drop_x - r * 1.15, drop_y + r * 0.25),
        (drop_x, drop_y + r * 1.2),
        (drop_x + r * 1.15, drop_y + r * 0.25),
    ]
    draw.polygon(drop, fill=(174, 238, 222, 245))
    draw.ellipse(
        (drop_x - r * 1.15, drop_y - r * 0.7, drop_x + r * 1.15, drop_y + r * 1.55),
        fill=(174, 238, 222, 245),
    )
    # Tiny highlight on the drop.
    draw.ellipse(
        (drop_x - r * 0.48, drop_y - r * 0.25, drop_x - r * 0.04, drop_y + r * 0.25),
        fill=(255, 255, 255, 190),
    )
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base = draw_icon(1024, maskable=False)
    maskable = draw_icon(1024, maskable=True)
    base.resize((180, 180), Image.LANCZOS).save(OUT / "apple-touch-icon.png")
    base.resize((192, 192), Image.LANCZOS).save(OUT / "icon-192.png")
    base.resize((512, 512), Image.LANCZOS).save(OUT / "icon-512.png")
    maskable.resize((512, 512), Image.LANCZOS).save(OUT / "icon-maskable-512.png")
    base.resize((64, 64), Image.LANCZOS).save(OUT / "favicon.png")
    print("Generated icons in", OUT)


if __name__ == "__main__":
    main()
