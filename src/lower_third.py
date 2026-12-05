"""Make a new name lower third from an existing one used as a template.

The library's name graphics share one layout: a black bar from the left edge,
a logo, the name (Avenir LT Std Book, wide letter spacing, thin outline) and
a green line under it. Only the bar's and the line's right ends depend on the
name. A template PSD supplies all geometry and styling, read from its layers,
so a redesigned template keeps working; new text is drawn with Pillow and
the bar and line are stretched to fit, as was done by hand in Photoshop:

- the line starts where the template's does and ends the same distance past
  the first line of text as in the template;
- the bar keeps at least the template's width and otherwise ends BAR_PADDING
  past the end of the line (or of a longer second line).

Output is an RGBA image (PNG), at the template's size or scaled, for example
to 1920x1080 so text is drawn sharp instead of upscaled from 720p.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# How far the bar runs past the end of the green line (or the longest text
# line) once the name outgrows the template's bar, in template pixels.
# Measured on long names in the library: 26-30.
BAR_PADDING = 28


@dataclass
class TextStyle:
    font_path: Path
    size: float
    tracking: float          # extra space after each character, in pixels
    fill: tuple[int, int, int, int]
    stroke_width: float
    stroke_fill: tuple[int, int, int, int]
    origin_x: float          # left of the first character
    baseline_y: float        # baseline of the first line
    leading: float           # baseline to baseline for further lines


@dataclass
class Template:
    path: Path
    size: tuple[int, int]
    bar_box: tuple[int, int, int, int]
    bar_fill: tuple[int, int, int, int]
    line_box: tuple[int, int, int, int]
    line_fill: tuple[int, int, int, int]
    line_gap: int            # line end minus text end in the template
    logo: Image.Image | None
    logo_position: tuple[int, int]
    text: TextStyle


def _descriptor_color(value: dict) -> tuple[int, int, int, int]:
    """An RGB colour from a Photoshop descriptor ({'Clr ': {'Rd  ': ..}} or the inner dict)."""

    color = value.get(b'Clr ', value)
    if not isinstance(color, dict):
        return (0, 0, 0, 255)

    def channel(key: bytes) -> int:
        return max(0, min(255, round(float(color.get(key, 0)))))

    return (channel(b'Rd  '), channel(b'Grn '), channel(b'Bl  '), 255)


def _layer_color(layer) -> tuple[int, int, int, int]:
    """The colour a solid shape layer actually shows, sampled from its pixels.

    Reading the shape's fill metadata is unreliable (some library files store
    the green line's colour where psd-tools reads black), so sample the
    middle of the rendered layer instead.
    """

    image = layer.composite()
    if image is None or not image.width or not image.height:
        return (0, 0, 0, 255)
    red, green, blue, *_ = image.convert('RGBA').getpixel((image.width // 2, image.height // 2))
    return (red, green, blue, 255)


def load_template(psd_path: Path, font_path: Path) -> Template:
    """Read the layout of a name lower third: bar, line, logo and text style."""

    from psd_tools import PSDImage

    psd = PSDImage.open(psd_path)
    layers = list(psd.descendants())
    texts = [layer for layer in layers if layer.kind == 'type']
    shapes = [layer for layer in layers if layer.kind == 'shape']
    pixels = [layer for layer in layers if layer.kind == 'pixel']
    if len(texts) != 1 or len(shapes) < 2:
        raise ValueError(f'{Path(psd_path).name} is not a name lower third (needs one text layer, a bar and a line)')

    text = texts[0]
    bar = max(shapes, key=lambda layer: layer.bbox[3] - layer.bbox[1])
    line = min(shapes, key=lambda layer: layer.bbox[3] - layer.bbox[1])

    style = text.engine_dict['StyleRun']['RunArray'][0]['StyleSheet']['StyleSheetData']
    size = float(style.get('FontSize', 30)) * float(text.transform[3] or 1)
    fill_values = (style.get('FillColor') or {}).get('Values') or [1, 1, 1, 1]
    fill = tuple(round(float(v) * 255) for v in list(fill_values)[1:4]) + (255,)

    stroke_width, stroke_fill = 0.0, (0, 0, 0, 255)
    for effect in (text.effects if text.has_effects() else []):
        if effect.__class__.__name__ == 'Stroke' and getattr(effect, 'enabled', True):
            stroke_width = float(effect.value.get(b'Sz  ', 1))
            stroke_fill = _descriptor_color(effect.value)

    leading = float(style.get('Leading') or size * 1.2)

    logo = pixels[0].composite() if pixels else None
    return Template(
        path=Path(psd_path),
        size=psd.size,
        bar_box=tuple(bar.bbox),
        bar_fill=_layer_color(bar),
        line_box=tuple(line.bbox),
        line_fill=_layer_color(line),
        line_gap=line.bbox[2] - text.bbox[2],
        logo=logo.convert('RGBA') if logo is not None else None,
        logo_position=(pixels[0].bbox[0], pixels[0].bbox[1]) if pixels else (0, 0),
        text=TextStyle(
            font_path=Path(font_path),
            size=size,
            tracking=float(style.get('Tracking', 0)) / 1000 * size,
            fill=fill,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
            origin_x=float(text.transform[4]),
            baseline_y=float(text.transform[5]),
            leading=leading,
        ),
    )


def _layout(font: ImageFont.FreeTypeFont, text: str, tracking: float) -> list[tuple[str, float]]:
    """Character positions with the font's kerning plus tracking, like Photoshop."""

    positions = []
    x = 0.0
    for index, char in enumerate(text):
        positions.append((char, x))
        x += font.getlength(char)
        if index + 1 < len(text):
            pair = text[index:index + 2]
            x += font.getlength(pair) - font.getlength(char) - font.getlength(text[index + 1])
        x += tracking
    return positions


def text_right(template: Template, text: str, scale: float = 1.0) -> float:
    """Right edge of the text's letters, in output pixels.

    The outline is left out, as Photoshop does for a text layer's bounds, so
    the template's line gap (measured from those bounds) applies unchanged.
    """

    style = template.text
    font = ImageFont.truetype(str(style.font_path), round(style.size * scale))
    if not text:
        return style.origin_x * scale
    char, x = _layout(font, text, style.tracking * scale)[-1]
    return style.origin_x * scale + x + font.getbbox(char, anchor='ls')[2]


def render(template: Template, lines: list[str], scale: float = 1.0) -> Image.Image:
    """Draw a lower third with ``lines`` of text (the first is the name)."""

    lines = [line for line in (line.strip() for line in lines) if line] or ['']
    style = template.text
    width, height = round(template.size[0] * scale), round(template.size[1] * scale)
    image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    first_right = text_right(template, lines[0], scale) / scale
    widest_right = max(text_right(template, line, scale) / scale for line in lines)
    line_right = first_right + template.line_gap
    bar_right = max(template.bar_box[2], line_right + BAR_PADDING, widest_right + BAR_PADDING)

    def box(x0: float, y0: float, x1: float, y1: float) -> list[int]:
        return [round(x0 * scale), round(y0 * scale), round(x1 * scale) - 1, round(y1 * scale) - 1]

    bar = template.bar_box
    draw.rectangle(box(bar[0], bar[1], bar_right, bar[3]), fill=template.bar_fill)
    if template.logo is not None:
        logo = template.logo
        if scale != 1:
            logo = logo.resize((round(logo.width * scale), round(logo.height * scale)), Image.Resampling.LANCZOS)
        position = (round(template.logo_position[0] * scale), round(template.logo_position[1] * scale))
        image.alpha_composite(logo, position)
    line = template.line_box
    draw.rectangle(box(line[0], line[1], line_right, line[3]), fill=template.line_fill)

    font = ImageFont.truetype(str(style.font_path), round(style.size * scale))
    stroke = round(style.stroke_width * scale)
    for number, text in enumerate(lines):
        baseline = (style.baseline_y + number * style.leading) * scale
        for char, x in _layout(font, text, style.tracking * scale):
            draw.text((style.origin_x * scale + x, baseline), char, font=font, anchor='ls',
                      fill=style.fill, stroke_width=stroke, stroke_fill=style.stroke_fill)
    return image
