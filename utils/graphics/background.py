from __future__ import annotations

import random

from PIL import (
    Image,
    ImageDraw,
    ImageFilter,
    ImageChops,
)

from utils.image_utils import open_image, downsample


# ============================================================
# WWE VOID - CINEMATIC BACKGROUND ENGINE
# ============================================================

SUPER_SAMPLE = 4

RARITY_COLORS = {
    "Common": ((15, 15, 22), (55, 55, 65), (130, 130, 140)),
    "Uncommon": ((10, 25, 25), (15, 95, 85), (60, 220, 180)),
    "Rare": ((10, 15, 45), (35, 65, 160), (90, 150, 255)),
    "Epic": ((25, 5, 45), (100, 25, 155), (190, 90, 255)),
    "Legendary": ((35, 20, 5), (130, 80, 15), (255, 205, 65)),
    "Mythic": ((30, 5, 35), (150, 25, 110), (255, 100, 210)),
    "Void": ((5, 5, 15), (55, 15, 100), (180, 80, 255)),
    "Limited": ((10, 10, 10), (90, 70, 35), (255, 230, 150)),
}


def _high_size(size):
    return (
        size[0] * SUPER_SAMPLE,
        size[1] * SUPER_SAMPLE,
    )


def _finish(image, size):
    return downsample(image, size)


# ============================================================
# 1. BASIC GRADIENT BACKGROUND
# ============================================================

def gradient_background(
    size=(750, 1050),
    start_color=(5, 5, 15),
    end_color=(65, 20, 110),
    horizontal=False,
):
    """Creates a smooth high-resolution gradient background."""

    width, height = _high_size(size)

    gradient = Image.new(
        "RGBA",
        (width, height),
    )

    draw = ImageDraw.Draw(gradient)

    length = width if horizontal else height

    for position in range(length):

        ratio = position / max(length - 1, 1)

        color = tuple(
            int(
                start_color[i] * (1 - ratio)
                + end_color[i] * ratio
            )
            for i in range(3)
        )

        if horizontal:
            draw.line(
                (position, 0, position, height),
                fill=(*color, 255),
            )
        else:
            draw.line(
                (0, position, width, position),
                fill=(*color, 255),
            )

    return _finish(gradient, size)


# ============================================================
# 2. RADIAL SPOTLIGHT
# ============================================================

def add_spotlight(
    image,
    position=None,
    color=(180, 100, 255),
    intensity=0.7,
    radius=0.65,
):
    """Adds a soft arena spotlight."""

    image = open_image(image)

    width, height = image.size

    if position is None:
        position = (width // 2, height // 3)

    x, y = position

    overlay = Image.new("RGBA", image.size)
    mask = Image.new("L", image.size, 0)

    pixels = mask.load()

    max_radius = max(width, height) * radius

    for py in range(height):
        for px in range(width):

            distance = (
                (px - x) ** 2 + (py - y) ** 2
            ) ** 0.5

            ratio = max(0, 1 - distance / max_radius)

            value = int(
                255 * intensity * ratio ** 2
            )

            pixels[px, py] = value

    mask = mask.filter(
        ImageFilter.GaussianBlur(
            max(1, int(max_radius * 0.15))
        )
    )

    overlay = Image.new(
        "RGBA",
        image.size,
        (*color, 255),
    )

    overlay.putalpha(mask)

    image.alpha_composite(overlay)

    return image


# ============================================================
# 3. SMOKE AND FOG
# ============================================================

def add_smoke(
    image,
    count=35,
    color=(150, 120, 190),
    opacity=35,
    seed=None,
):
    """Creates soft smoke clouds for arena backgrounds."""

    image = open_image(image)

    rng = random.Random(seed)

    width, height = image.size

    smoke = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(smoke)

    for _ in range(count):

        x = rng.randint(0, width)
        y = rng.randint(0, height)

        rx = rng.randint(
            max(2, width // 20),
            max(3, width // 7),
        )

        ry = rng.randint(
            max(2, height // 35),
            max(3, height // 12),
        )

        alpha = rng.randint(
            max(0, opacity // 2),
            max(1, opacity),
        )

        draw.ellipse(
            (
                x - rx,
                y - ry,
                x + rx,
                y + ry,
            ),
            fill=(*color, alpha),
        )

    smoke = smoke.filter(
        ImageFilter.GaussianBlur(
            max(1, width // 35)
        )
    )

    image.alpha_composite(smoke)

    return image


# ============================================================
# 4. ARENA LIGHT RAYS
# ============================================================

def add_arena_lights(
    image,
    count=6,
    color=(190, 140, 255),
    opacity=55,
    seed=None,
):
    """Creates diagonal arena lighting rays."""

    image = open_image(image)

    rng = random.Random(seed)

    width, height = image.size

    lights = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(lights)

    for _ in range(count):

        x = rng.randint(0, width)

        draw.polygon(
            [
                (x, 0),
                (x + 10, 0),
                (x + width // 4, height),
                (x - width // 5, height),
            ],
            fill=(*color, opacity),
        )

    lights = lights.filter(
        ImageFilter.GaussianBlur(
            max(1, width // 35)
        )
    )

    image.alpha_composite(lights)

    return image


# ============================================================
# 5. ARENA FLOOR
# ============================================================

def add_arena_floor(
    image,
    color=(20, 15, 30),
    opacity=180,
    start_ratio=0.78,
):
    """Creates a darker lower arena section."""

    image = open_image(image)

    width, height = image.size

    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)

    start_y = int(height * start_ratio)

    draw.rectangle(
        (0, start_y, width, height),
        fill=(*color, opacity),
    )

    overlay = overlay.filter(
        ImageFilter.GaussianBlur(
            max(1, height // 70)
        )
    )

    image.alpha_composite(overlay)

    return image


# ============================================================
# 6. BACKGROUND TEXTURE
# ============================================================

def add_texture(
    image,
    count=2500,
    intensity=18,
    seed=None,
):
    """Adds subtle grain texture."""

    image = open_image(image)

    rng = random.Random(seed)

    width, height = image.size

    texture = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(texture)

    for _ in range(count):

        x = rng.randrange(width)
        y = rng.randrange(height)

        value = rng.choice(
            [0, 255]
        )

        draw.point(
            (x, y),
            fill=(
                value,
                value,
                value,
                intensity,
            ),
        )

    image.alpha_composite(texture)

    return image


# ============================================================
# 7. RARITY BACKGROUND
# ============================================================

def rarity_background(
    rarity,
    size=(750, 1050),
    seed=None,
):
    """Automatically creates a background based on rarity."""

    colors = RARITY_COLORS.get(
        str(rarity).title(),
        RARITY_COLORS["Common"],
    )

    dark, middle, highlight = colors

    background = gradient_background(
        size=size,
        start_color=dark,
        end_color=middle,
    )

    background = add_spotlight(
        background,
        color=highlight,
        intensity=0.55,
    )

    background = add_arena_lights(
        background,
        count=5,
        color=highlight,
        seed=seed,
    )

    background = add_smoke(
        background,
        count=30,
        color=middle,
        opacity=25,
        seed=seed,
    )

    background = add_arena_floor(background)

    background = add_texture(
        background,
        count=2000,
        intensity=12,
        seed=seed,
    )

    return background


# ============================================================
# 8. COMPLETE CINEMATIC ARENA
# ============================================================

def cinematic_arena(
    size=(750, 1050),
    main_color=(155, 65, 255),
    seed=None,
):
    """Generates a complete WWE-style cinematic background."""

    background = gradient_background(
        size=size,
        start_color=(3, 3, 10),
        end_color=(25, 10, 45),
    )

    background = add_spotlight(
        background,
        color=main_color,
        intensity=0.7,
    )

    background = add_arena_lights(
        background,
        count=8,
        color=main_color,
        seed=seed,
    )

    background = add_smoke(
        background,
        count=45,
        color=main_color,
        opacity=35,
        seed=seed,
    )

    background = add_arena_floor(background)

    background = add_texture(
        background,
        count=2500,
        intensity=12,
        seed=seed,
    )

    return background


# ============================================================
# 9. CUSTOM COLOR BACKGROUND
# ============================================================

def custom_background(
    size=(750, 1050),
    primary=(155, 65, 255),
    secondary=(5, 5, 15),
    seed=None,
):
    """Creates a custom WWE VOID background."""

    background = gradient_background(
        size=size,
        start_color=secondary,
        end_color=primary,
    )

    background = add_spotlight(
        background,
        color=primary,
        intensity=0.45,
    )

    background = add_smoke(
        background,
        count=30,
        color=primary,
        opacity=25,
        seed=seed,
    )

    background = add_arena_floor(background)

    return background
