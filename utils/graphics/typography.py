from __future__ import annotations

from pathlib import Path
from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageFilter,
)

from utils.image_utils import open_image


# ============================================================
# WWE VOID - TYPOGRAPHY ENGINE
# ============================================================

DEFAULT_FONT = "assets/fonts/DejaVuSans-Bold.ttf"

WHITE = (255, 255, 255)
GOLD = (255, 205, 75)
PURPLE = (170, 80, 255)
BLACK = (0, 0, 0)


# ============================================================
# 1. FONT LOADER
# ============================================================

def load_font(
    size=40,
    font_path=None,
):
    """Loads a custom font or falls back to Pillow default."""

    path = Path(font_path or DEFAULT_FONT)

    if path.exists():
        return ImageFont.truetype(
            str(path),
            size=size,
        )

    return ImageFont.load_default(size=size)


# ============================================================
# 2. TEXT MEASUREMENT
# ============================================================

def measure_text(
    text,
    font,
    stroke_width=0,
):
    """Returns text width and height."""

    dummy = Image.new("RGBA", (1, 1))
    draw = ImageDraw.Draw(dummy)

    bbox = draw.textbbox(
        (0, 0),
        str(text),
        font=font,
        stroke_width=stroke_width,
    )

    return (
        bbox[2] - bbox[0],
        bbox[3] - bbox[1],
    )


# ============================================================
# 3. AUTOMATIC FONT FITTING
# ============================================================

def fit_font(
    text,
    max_width,
    max_height,
    font_path=None,
    max_size=100,
    min_size=12,
    stroke_width=0,
):
    """Finds the largest font that fits the given area."""

    for size in range(max_size, min_size - 1, -1):

        font = load_font(
            size=size,
            font_path=font_path,
        )

        width, height = measure_text(
            text,
            font,
            stroke_width,
        )

        if width <= max_width and height <= max_height:
            return font

    return load_font(
        min_size,
        font_path,
    )


# ============================================================
# 4. BASIC TEXT
# ============================================================

def draw_text(
    image,
    position,
    text,
    font_size=40,
    color=WHITE,
    font_path=None,
    anchor=None,
    stroke_width=0,
    stroke_fill=BLACK,
):
    """Draws normal text on an image."""

    image = open_image(image)

    draw = ImageDraw.Draw(image)

    font = load_font(
        font_size,
        font_path,
    )

    draw.text(
        position,
        str(text),
        font=font,
        fill=color,
        anchor=anchor,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )

    return image


# ============================================================
# 5. OUTLINED TEXT
# ============================================================

def outlined_text(
    image,
    position,
    text,
    font_size=50,
    color=WHITE,
    outline_color=BLACK,
    outline_width=3,
    font_path=None,
    anchor=None,
):
    """Creates bold text with an outline."""

    return draw_text(
        image=image,
        position=position,
        text=text,
        font_size=font_size,
        color=color,
        font_path=font_path,
        anchor=anchor,
        stroke_width=outline_width,
        stroke_fill=outline_color,
    )


# ============================================================
# 6. TEXT SHADOW
# ============================================================

def shadow_text(
    image,
    position,
    text,
    font_size=50,
    color=WHITE,
    shadow_color=(0, 0, 0, 180),
    shadow_offset=(4, 5),
    blur=5,
    font_path=None,
    anchor=None,
):
    """Adds a soft shadow behind text."""

    image = open_image(image)

    font = load_font(
        font_size,
        font_path,
    )

    layer = Image.new(
        "RGBA",
        image.size,
        (0, 0, 0, 0),
    )

    shadow = Image.new(
        "RGBA",
        image.size,
        (0, 0, 0, 0),
    )

    shadow_draw = ImageDraw.Draw(shadow)

    x, y = position

    shadow_draw.text(
        (
            x + shadow_offset[0],
            y + shadow_offset[1],
        ),
        str(text),
        font=font,
        fill=shadow_color,
        anchor=anchor,
    )

    shadow = shadow.filter(
        ImageFilter.GaussianBlur(blur)
    )

    draw = ImageDraw.Draw(layer)

    draw.text(
        position,
        str(text),
        font=font,
        fill=color,
        anchor=anchor,
    )

    image.alpha_composite(shadow)
    image.alpha_composite(layer)

    return image


# ============================================================
# 7. GRADIENT TEXT
# ============================================================

def gradient_text(
    image,
    position,
    text,
    font_size=60,
    start_color=WHITE,
    end_color=GOLD,
    font_path=None,
    anchor=None,
    stroke_width=0,
    stroke_fill=BLACK,
):
    """Creates text filled with a vertical color gradient."""

    image = open_image(image)

    font = load_font(
        font_size,
        font_path,
    )

    mask = Image.new(
        "L",
        image.size,
        0,
    )

    draw = ImageDraw.Draw(mask)

    draw.text(
        position,
        str(text),
        font=font,
        fill=255,
        anchor=anchor,
        stroke_width=stroke_width,
        stroke_fill=255,
    )

    width, height = image.size

    gradient = Image.new(
        "RGBA",
        image.size,
    )

    pixels = gradient.load()

    for y in range(height):

        ratio = y / max(height - 1, 1)

        color = tuple(
            int(
                start_color[i] * (1 - ratio)
                + end_color[i] * ratio
            )
            for i in range(3)
        )

        for x in range(width):
            pixels[x, y] = (*color, 255)

    gradient.putalpha(mask)

    image.alpha_composite(gradient)

    return image


# ============================================================
# 8. MULTILINE TEXT
# ============================================================

def multiline_text(
    image,
    position,
    text,
    font_size=35,
    color=WHITE,
    max_width=700,
    line_spacing=10,
    font_path=None,
    align="left",
    stroke_width=0,
    stroke_fill=BLACK,
):
    """Automatically wraps long text into multiple lines."""

    image = open_image(image)

    font = load_font(
        font_size,
        font_path,
    )

    draw = ImageDraw.Draw(image)

    words = str(text).split()

    lines = []
    current_line = ""

    for word in words:

        test_line = (
            f"{current_line} {word}".strip()
        )

        width = draw.textlength(
            test_line,
            font=font,
        )

        if width <= max_width:
            current_line = test_line

        else:
            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    x, y = position

    for line in lines:

        draw.text(
            (x, y),
            line,
            font=font,
            fill=color,
            align=align,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
        )

        bbox = draw.textbbox(
            (x, y),
            line,
            font=font,
            stroke_width=stroke_width,
        )

        y += (
            bbox[3] - bbox[1]
            + line_spacing
        )

    return image


# ============================================================
# 9. CENTERED TEXT
# ============================================================

def centered_text(
    image,
    center_x,
    y,
    text,
    font_size=50,
    color=WHITE,
    font_path=None,
    stroke_width=0,
    stroke_fill=BLACK,
):
    """Draws horizontally centered text."""

    image = open_image(image)

    font = load_font(
        font_size,
        font_path,
    )

    draw = ImageDraw.Draw(image)

    draw.text(
        (center_x, y),
        str(text),
        font=font,
        fill=color,
        anchor="mt",
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )

    return image


# ============================================================
# 10. LETTER SPACING
# ============================================================

def spaced_text(
    image,
    position,
    text,
    font_size=35,
    color=WHITE,
    spacing=5,
    font_path=None,
):
    """Draws text with custom letter spacing."""

    image = open_image(image)

    font = load_font(
        font_size,
        font_path,
    )

    draw = ImageDraw.Draw(image)

    x, y = position

    for character in str(text):

        draw.text(
            (x, y),
            character,
            font=font,
            fill=color,
        )

        x += (
            draw.textlength(character, font=font)
            + spacing
        )

    return image


# ============================================================
# 11. AUTOMATIC FIT TEXT
# ============================================================

def fit_text(
    image,
    position,
    text,
    max_width,
    max_height,
    color=WHITE,
    font_path=None,
    max_size=100,
    min_size=12,
    stroke_width=0,
    stroke_fill=BLACK,
    anchor=None,
):
    """Draws text using the largest font that fits."""

    image = open_image(image)

    font = fit_font(
        text,
        max_width,
        max_height,
        font_path=font_path,
        max_size=max_size,
        min_size=min_size,
        stroke_width=stroke_width,
    )

    draw = ImageDraw.Draw(image)

    draw.text(
        position,
        str(text),
        font=font,
        fill=color,
        anchor=anchor,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )

    return image

