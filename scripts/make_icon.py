"""Generate the ATEM Graphics icon: PNGs in several sizes and a multi-size .ico.

Run from the repository root (only Pillow is needed):

    python scripts/make_icon.py

Output goes to assets/icon/. The design is a control-room monitor: a black tile
with a mint bezel, a solid lower-third bar sitting in the bottom of the frame
and a red "on air" tally. It is deliberately bold and flat so it still reads at
16 px; fine detail (a second bar line and scan lines) only appears at larger sizes.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "icon"

BLACK = (3, 7, 9)
PANEL = (8, 16, 19)
MINT = (47, 230, 181)
MINT_DIM = (24, 120, 98)
TALLY = (255, 45, 45)

PNG_SIZES = {"atem-graphics.png": 256, "atem-graphics-512.png": 512}
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def render(size: int) -> Image.Image:
    """Draw the icon at ``size`` pixels square, supersampled for smooth edges."""

    scale = 8 if size <= 64 else 4
    s = size * scale
    detailed = size >= 48
    tiny = size <= 24

    def px(fraction: float) -> int:
        return round(fraction * s)

    def box(x0: float, y0: float, x1: float, y1: float) -> list[int]:
        return [px(x0), px(y0), px(x1), px(y1)]

    canvas = Image.new("RGBA", (s, s), BLACK + (255,))
    draw = ImageDraw.Draw(canvas)
    corner = px(0.20)

    # Screen panel inside the bezel.
    inset = 0.10 if not tiny else 0.07
    draw.rounded_rectangle(box(inset, inset, 1 - inset, 1 - inset), radius=px(0.07), fill=PANEL)

    # Scan lines across the screen, large sizes only.
    if detailed:
        lines = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lines)
        step = max(2, px(0.028))
        for y in range(px(inset), px(1 - inset), step * 2):
            ld.rectangle([px(inset), y, px(1 - inset), y + step - 1], fill=MINT + (14,))
        clip = Image.new("L", (s, s), 0)
        ImageDraw.Draw(clip).rounded_rectangle(
            box(inset, inset, 1 - inset, 1 - inset), radius=px(0.07), fill=255
        )
        canvas.paste(lines, (0, 0), Image.composite(lines.getchannel("A"), Image.new("L", (s, s), 0), clip))
        draw = ImageDraw.Draw(canvas)

    # Bezel: a bright mint outline around the screen.
    width = px(0.045 if not tiny else 0.07)
    draw.rounded_rectangle(
        box(inset, inset, 1 - inset, 1 - inset), radius=px(0.07), outline=MINT, width=width
    )

    # Lower-third: solid bar with text lines, and a thin tag line above it.
    left, right = 0.23, 0.77
    if tiny:
        draw.rectangle(box(0.22, 0.56, 0.78, 0.74), fill=MINT)
    else:
        draw.rectangle(box(left, 0.55, right, 0.72), fill=MINT)
        if detailed:
            draw.rectangle(box(left, 0.455, left + 0.30, 0.515), fill=MINT_DIM)
            draw.rectangle(box(left + 0.05, 0.595, right - 0.05, 0.635), fill=BLACK)
            draw.rectangle(box(left + 0.05, 0.655, right - 0.22, 0.685), fill=MINT_DIM)

    # Tally: red square lamp, top right, with a glow.
    cx, cy, half = (0.69, 0.30, 0.065) if not tiny else (0.67, 0.31, 0.09)
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle(
        box(cx - half * 1.8, cy - half * 1.8, cx + half * 1.8, cy + half * 1.8), fill=TALLY + (150,)
    )
    canvas = Image.alpha_composite(canvas, glow.filter(ImageFilter.GaussianBlur(px(half * 1.1))))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle(box(cx - half, cy - half, cx + half, cy + half), fill=TALLY)

    # Clip everything to a rounded square.
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=corner, fill=255)
    canvas.putalpha(mask)

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for name, size in PNG_SIZES.items():
        render(size).save(OUT_DIR / name, format="PNG", optimize=True)

    # Render every .ico size natively instead of letting Pillow shrink one image,
    # so the small sizes keep their simplified, legible design.
    frames = {size: render(size) for size in ICO_SIZES}
    largest = max(ICO_SIZES)
    frames[largest].save(
        OUT_DIR / "atem-graphics.ico",
        format="ICO",
        sizes=[(size, size) for size in ICO_SIZES],
        append_images=[frames[size] for size in ICO_SIZES if size != largest],
    )

    for path in sorted(OUT_DIR.iterdir()):
        print(f"{path.relative_to(OUT_DIR.parent.parent)}  {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
