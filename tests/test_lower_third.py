"""Lower-third generator geometry, with a hand-made template (no PSD or licensed font needed)."""

from pathlib import Path

import pytest
from PIL import Image

import lower_third

# DejaVu Sans, where common Linux distributions install it.
FONT_LOCATIONS = [
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),   # Debian, Ubuntu
    Path("/usr/share/fonts/TTF/DejaVuSans.ttf"),               # Arch
    Path("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"), # Fedora
    Path("/usr/share/fonts/dejavu/DejaVuSans.ttf"),            # openSUSE and others
]
FONT = next((path for path in FONT_LOCATIONS if path.is_file()), FONT_LOCATIONS[0])
pytestmark = pytest.mark.skipif(not FONT.is_file(), reason="needs the DejaVu Sans font")

GREEN = (21, 161, 74, 255)


def template():
    """The library's layout: bar to x=554 minimum, line from x=179, text at 184.23 / baseline 591."""
    logo = Image.new("RGBA", (42, 90), (200, 30, 40, 255))
    return lower_third.Template(
        path=Path("template.psd"), size=(1280, 720),
        bar_box=(-2, 544, 554, 666), bar_fill=(0, 0, 0, 255),
        line_box=(179, 603, 464, 609), line_fill=GREEN, line_gap=8,
        logo=logo, logo_position=(128, 557),
        text=lower_third.TextStyle(
            font_path=FONT, size=30, tracking=6, fill=(255, 255, 255, 255), stroke_width=1,
            stroke_fill=(0, 0, 0, 255), origin_x=184.23, baseline_y=591, leading=48,
        ),
    )


def row_extent(image, y, color):
    xs = [x for x in range(image.width) if image.getpixel((x, y)) == color]
    return (min(xs), max(xs)) if xs else None


def test_short_name_keeps_the_template_bar_and_fits_the_line():
    t = template()
    image = lower_third.render(t, ["LEE HARMON"])
    assert image.size == (1280, 720) and image.mode == "RGBA"
    text_end = lower_third.text_right(t, "LEE HARMON")
    assert row_extent(image, 606, GREEN) == (179, round(text_end + 8) - 1)
    assert row_extent(image, 650, (0, 0, 0, 255))[1] == 553  # template minimum
    assert image.getpixel((600, 650))[3] == 0  # transparent past the bar
    assert image.getpixel((140, 600)) == (200, 30, 40, 255)  # logo kept


def test_long_name_stretches_the_bar_past_the_line():
    t = template()
    name = "Rev. Dr. MARGARET OYELARAN & DANA PRICE"
    image = lower_third.render(t, [name])
    line_end = row_extent(image, 606, GREEN)[1]
    bar_end = row_extent(image, 650, (0, 0, 0, 255))[1]
    assert line_end > 600
    assert bar_end - line_end == lower_third.BAR_PADDING
    # The text itself is drawn in white, between the logo and the line end.
    whites = [x for x in range(184, line_end) if image.getpixel((x, 580))[:3] == (255, 255, 255)]
    assert whites and max(whites) <= line_end


def test_scaled_render_matches_the_template_layout():
    t = template()
    small = lower_third.render(t, ["JORDAN WELLS"])
    big = lower_third.render(t, ["JORDAN WELLS"], scale=1.5)
    assert big.size == (1920, 1080)
    small_line = row_extent(small, 606, GREEN)
    big_line = row_extent(big, 909, GREEN)
    assert abs(big_line[1] - small_line[1] * 1.5) <= 3


def test_second_line_can_widen_the_bar():
    t = template()
    one = lower_third.render(t, ["SAM OKAFOR"])
    two = lower_third.render(t, ["SAM OKAFOR", "Personnel Elder and Nurture Committee"])
    # The green line follows the first line only; the bar follows the longer second line.
    assert row_extent(one, 606, GREEN) == row_extent(two, 606, GREEN)
    assert row_extent(two, 650, (0, 0, 0, 255))[1] > row_extent(one, 650, (0, 0, 0, 255))[1]
