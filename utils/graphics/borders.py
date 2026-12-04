from PIL import Image, ImageDraw, ImageFilter

RARITY_COLORS = {
    "Common": (180, 180, 180),
    "Uncommon": (80, 200, 120),
    "Rare": (70, 150, 255),
    "Epic": (170, 90, 255),
    "Legendary": (255, 190, 50),
    "Mythic": (255, 75, 100),
    "Void": (190, 100, 255),
    "Limited": (255, 255, 255),
}

DEFAULT_COLOR = (190, 100, 255)


def get_rarity_color(rarity: str):
    """Return the RGB color assigned to a card rarity."""
    return RARITY_COLORS.get(rarity.title(), DEFAULT_COLOR)


def create_border(
    size: tuple,
    rarity: str = "Common",
    thickness: int = 8,
    corner_radius: int = 28,
):
    """Create a transparent rarity-based card border."""

    width, height = size
    color = get_rarity_color(rarity)

    border = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(border)

    inset = thickness // 2

    draw.rounded_rectangle(
        (
            inset,
            inset,
            width - inset - 1,
            height - inset - 1,
        ),
        radius=corner_radius,
        outline=(*color, 255),
        width=thickness,
    )

    return border


def create_glowing_border(
    size: tuple,
    rarity: str = "Legendary",
    thickness: int = 8,
    glow_radius: int = 18,
    glow_opacity: int = 130,
    corner_radius: int = 28,
):
    """Create a rarity-colored border with a soft glow."""

    width, height = size
    color = get_rarity_color(rarity)

    base = create_border(
        size=size,
        rarity=rarity,
        thickness=thickness,
        corner_radius=corner_radius,
    )

    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)

    inset = thickness // 2

    glow_draw.rounded_rectangle(
        (
            inset,
            inset,
            width - inset - 1,
            height - inset - 1,
        ),
        radius=corner_radius,
        outline=(*color, glow_opacity),
        width=thickness * 2,
    )

    glow = glow.filter(ImageFilter.GaussianBlur(glow_radius))

    result = Image.alpha_composite(glow, base)
    return result


def apply_border(
    card: Image.Image,
    rarity: str = "Common",
    thickness: int = 8,
    glowing: bool = True,
):
    """Apply a rarity border over an existing card."""

    card = card.convert("RGBA")

    if glowing:
        border = create_glowing_border(
            size=card.size,
            rarity=rarity,
            thickness=thickness,
        )
    else:
        border = create_border(
            size=card.size,
            rarity=rarity,
            thickness=thickness,
        )

    return Image.alpha_composite(card, border)
  
