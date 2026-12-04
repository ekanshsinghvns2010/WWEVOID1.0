from __future__ import annotations

import random
import math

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


# ============================================================
# 1. CINEMATIC GLOW
# ============================================================

def cinematic_glow(
    image: Image.Image,
    color=DEFAULT_PURPLE,
    radius=35,
    intensity=1.0,
):
    """Creates a cinematic glow around visible image areas."""

    image = open_image(image)

    alpha = image.getchannel("A")

    glow = Image.new("RGBA", image.size, color)

    glow_alpha = alpha.point(
        lambda value: int(
            value * max(0, min(1, intensity))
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
# 2. VIGNETTE EFFECT
# ============================================================

def add_vignette(
    image: Image.Image,
    intensity=0.65,
    softness=1.5,
):
    """Darkens image edges for a cinematic appearance."""

    image = open_image(image)

    width, height = image.size

    mask = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(mask)

    steps = 60

    for i in range(steps):
        ratio = i / steps

        inset_x = int(width * ratio * 0.48)
        inset_y = int(height * ratio * 0.48)

        value = int(
            255 * (1 - intensity * ratio ** softness)
        )

        draw.rectangle(
            (
                inset_x,
                inset_y,
                width - inset_x,
                height - inset_y,
            ),
            outline=value,
            width=3,
        )

    mask = mask.filter(
        ImageFilter.GaussianBlur(
            min(width, height) * 0.08
        )
    )

    dark_overlay = Image.new(
        "RGBA",
        image.size,
        (0, 0, 0, 255),
    )

    dark_overlay.putalpha(
        ImageChops.invert(mask)
    )

    result = image.copy()
    result.alpha_composite(dark_overlay)

    return result


# ============================================================
# 3. CINEMATIC PARTICLES
# ============================================================

def add_particles(
    image: Image.Image,
    count=100,
    color=DEFAULT_GOLD,
    min_size=1,
    max_size=4,
    seed=None,
):
    """Adds glowing dust particles to the background."""

    image = open_image(image)

    if count < 0 or min_size < 1 or max_size < min_size:
        raise ValueError("Invalid particle settings.")

    rng = random.Random(seed)

    width, height = image.size

    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)

    for _ in range(count):

        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)

        size = rng.randint(min_size, max_size)
        opacity = rng.randint(80, 230)

        particle_color = (*color, opacity)

        draw.ellipse(
            (
                x - size,
                y - size,
                x + size,
                y + size,
            ),
            fill=particle_color,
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
    image: Image.Image,
    count=5,
    color=DEFAULT_PURPLE,
    opacity=100,
    blur=12,
    seed=None,
):
    """Adds cinematic diagonal lighting streaks."""

    image = open_image(image)

    if count < 0:
        raise ValueError("Count cannot be negative.")

    rng = random.Random(seed)

    width, height = image.size

    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)

    for _ in range(count):

        x = rng.randint(0, width)
        y = rng.randint(0, height)

        length = rng.randint(
            max(1, width // 5),
            max(2, width // 2),
        )

        line_width = rng.randint(2, 7)

        end_x = x + length
        end_y = y - length // 3

        draw.line(
            (x, y, end_x, end_y),
            fill=(*color, opacity),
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
    image: Image.Image,
    color=DEFAULT_GOLD,
    intensity=0.35,
):
    """Applies a metallic color treatment while preserving alpha."""

    image = open_image(image)

    intensity = max(0.0, min(1.0, intensity))

    alpha = image.getchannel("A")

    metallic = Image.new(
        "RGBA",
        image.size,
        (*color, 255),
    )

    result = Image.blend(
        image,
        metallic,
        intensity,
    )

    result.putalpha(alpha)

    return result


# ============================================================
# 6. RGB CHROMATIC EFFECT
# ============================================================

def rgb_split(
    image: Image.Image,
    offset=3,
    intensity=0.5,
):
    """Creates a subtle cinematic chromatic effect."""

    image = open_image(image)

    intensity = max(0.0, min(1.0, intensity))

    red, green, blue, alpha = image.split()

    red = ImageChops.offset(red, offset, 0)
    blue = ImageChops.offset(blue, -offset, 0)

    result = Image.merge(
        "RGB",
        (red, green, blue),
    ).convert("RGBA")

    result.putalpha(alpha)

    return Image.blend(
        image,
        result,
        intensity,
    )


# ============================================================
# 7. COLOR GRADING
# ============================================================

def cinematic_color_grade(
    image: Image.Image,
    contrast=1.2,
    brightness=0.95,
    saturation=1.15,
):
    """Applies cinematic contrast, brightness and saturation."""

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
# 8. FINAL CINEMATIC PROCESSOR
# ============================================================

def apply_cinematic_effects(
    image: Image.Image,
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

