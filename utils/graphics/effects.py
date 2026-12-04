
from __future__ import annotations

import random

from PIL import (
    Image,
    ImageDraw,
    ImageFilter,
    ImageChops,
    ImageEnhance,
)

from utils.image_utils import open_image


# ============================================================
# WWE VOID - CINEMATIC EFFECTS ENGINE
# ============================================================

DEFAULT_PURPLE = (155, 65, 255)
DEFAULT_GOLD = (255, 195, 65)
DEFAULT_WHITE = (255, 255, 255)


def _clamp(value, minimum=0.0, maximum=1.0):
    return max(minimum, min(maximum, value))


# ============================================================
# 1. CINEMATIC GLOW
# ============================================================

def cinematic_glow(
    image,
    color=DEFAULT_PURPLE,
    radius=35,
    intensity=1.0,
):
    """Creates glow around visible image areas."""

    image = open_image(image)

    alpha = image.getchannel("A")

    glow = Image.new("RGBA", image.size, color)

    glow_alpha = alpha.point(
        lambda value: int(
            value * _clamp(intensity)
        )
    )

    glow.putalpha(glow_alpha)

    glow = glow.filter(
        ImageFilter.GaussianBlur(radius)
    )

    result = Image.new("RGBA", image.size)
    result.alpha_composite(glow)
    result.alpha_composite(image)

    return result


# ============================================================
# 2. VIGNETTE
# ============================================================

def add_vignette(
    image,
    intensity=0.65,
    softness=1.5,
):
    """Darkens image edges for a cinematic appearance."""

    image = open_image(image)

    width, height = image.size

    if width <= 0 or height <= 0:
        return image

    intensity = _clamp(intensity)

    mask = Image.new("L", image.size, 255)
    pixels = mask.load()

    center_x = (width - 1) / 2
    center_y = (height - 1) / 2

    max_distance = (
        center_x ** 2 + center_y ** 2
    ) ** 0.5

    for y in range(height):
        for x in range(width):

            distance = (
                (x - center_x) ** 2
                + (y - center_y) ** 2
            ) ** 0.5

            ratio = distance / max_distance

            darkness = int(
                255 * intensity * ratio ** softness
            )

            pixels[x, y] = 255 - darkness

    mask = mask.filter(
        ImageFilter.GaussianBlur(
            max(1, int(min(width, height) * 0.025))
        )
    )

    overlay = Image.new(
        "RGBA",
        image.size,
        (0, 0, 0, 255),
    )

    overlay.putalpha(
        ImageChops.invert(mask)
    )

    result = image.copy()
    result.alpha_composite(overlay)

    return result


# ============================================================
# 3. PARTICLES
# ============================================================

def add_particles(
    image,
    count=100,
    color=DEFAULT_GOLD,
    min_size=1,
    max_size=4,
    seed=None,
):
    """Adds glowing dust particles."""

    image = open_image(image)

    if count < 0:
        raise ValueError("Particle count cannot be negative.")

    if min_size < 1 or max_size < min_size:
        raise ValueError("Invalid particle size.")

    rng = random.Random(seed)

    width, height = image.size

    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)

    for _ in range(count):

        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)

        size = rng.randint(min_size, max_size)
        opacity = rng.randint(80, 230)

        draw.ellipse(
            (
                x - size,
                y - size,
                x + size,
                y + size,
            ),
            fill=(*color[:3], opacity),
        )

    glow = overlay.filter(
        ImageFilter.GaussianBlur(6)
    )

    result = image.copy()
    result.alpha_composite(glow)
    result.alpha_composite(overlay)

    return result


# ============================================================
# 4. LIGHT STREAKS
# ============================================================

def add_light_streaks(
    image,
    count=5,
    color=DEFAULT_PURPLE,
    opacity=100,
    blur=12,
    seed=None,
):
    """Adds diagonal cinematic lighting."""

    image = open_image(image)

    if count < 0:
        raise ValueError("Count cannot be negative.")

    rng = random.Random(seed)

    width, height = image.size

    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)

    for _ in range(count):

        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)

        length = rng.randint(
            max(1, width // 5),
            max(2, width // 2),
        )

        end_x = min(width - 1, x + length)
        end_y = max(0, y - length // 3)

        line_width = rng.randint(2, 7)

        draw.line(
            (x, y, end_x, end_y),
            fill=(*color[:3], int(_clamp(opacity / 255) * 255)),
            width=line_width,
        )

    glow = overlay.filter(
        ImageFilter.GaussianBlur(blur)
    )

    result = image.copy()
    result.alpha_composite(glow)
    result.alpha_composite(overlay)

    return result


# ============================================================
# 5. METALLIC SHINE
# ============================================================

def metallic_shine(
    image,
    color=DEFAULT_GOLD,
    intensity=0.35,
):
    """Applies metallic color treatment."""

    image = open_image(image)

    intensity = _clamp(intensity)

    alpha = image.getchannel("A")

    metallic = Image.new(
        "RGBA",
        image.size,
        (*color[:3], 255),
    )

    result = Image.blend(
        image,
        metallic,
        intensity,
    )

    result.putalpha(alpha)

    return result


# ============================================================
# 6. RGB SPLIT
# ============================================================

def rgb_split(
    image,
    offset=3,
    intensity=0.5,
):
    """Creates chromatic RGB separation."""

    image = open_image(image)

    intensity = _clamp(intensity)

    red, green, blue, alpha = image.split()

    red = ImageChops.offset(red, offset, 0)
    blue = ImageChops.offset(blue, -offset, 0)

    shifted = Image.merge(
        "RGB",
        (red, green, blue),
    ).convert("RGBA")

    shifted.putalpha(alpha)

    return Image.blend(
        image,
        shifted,
        intensity,
    )


# ============================================================
# 7. COLOR GRADING
# ============================================================

def cinematic_color_grade(
    image,
    contrast=1.2,
    brightness=0.95,
    saturation=1.15,
):
    """Applies cinematic color correction."""

    image = open_image(image)

    alpha = image.getchannel("A")

    rgb = image.convert("RGB")

    rgb = ImageEnhance.Contrast(
        rgb
    ).enhance(contrast)

    rgb = ImageEnhance.Brightness(
        rgb
    ).enhance(brightness)

    rgb = ImageEnhance.Color(
        rgb
    ).enhance(saturation)

    result = rgb.convert("RGBA")
    result.putalpha(alpha)

    return result


# ============================================================
# 8. DARK OVERLAY
# ============================================================

def dark_overlay(
    image,
    opacity=100,
):
    """Adds a dark cinematic overlay."""

    image = open_image(image)

    opacity = max(0, min(255, int(opacity)))

    overlay = Image.new(
        "RGBA",
        image.size,
        (0, 0, 0, opacity),
    )

    image.alpha_composite(overlay)

    return image


# ============================================================
# 9. FINAL CINEMATIC PROCESSOR
# ============================================================

def apply_cinematic_effects(
    image,
    glow_color=DEFAULT_PURPLE,
    particles=True,
    vignette=True,
    lighting=True,
):
    """Combines multiple cinematic effects."""

    result = open_image(image)

    if lighting:
        result = add_light_streaks(
            result,
            count=4,
            color=glow_color,
            seed=42,
        )

    if particles:
        result = add_particles(
            result,
            count=100,
            color=DEFAULT_WHITE,
            seed=42,
        )

    if vignette:
        result = add_vignette(
            result,
            intensity=0.55,
        )

    result = cinematic_color_grade(result)

    return result
  
