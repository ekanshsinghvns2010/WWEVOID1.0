from PIL import Image, ImageDraw, ImageFilter, ImageOps
from pathlib import Path
from typing import Optional, Tuple, Union


ImagePath = Union[str, Path]
Size = Tuple[int, int]
Position = Tuple[int, int]


class ImageUtils:
    """Image processing utilities for WWE VOID card generator."""

    RESAMPLE = Image.Resampling.LANCZOS

    @staticmethod
    def open_image(path: ImagePath) -> Image.Image:
        """Open an image and convert it to RGBA."""
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"Image not found: {path}")

        with Image.open(path) as img:
            return img.convert("RGBA")

    @staticmethod
    def validate_image(path: ImagePath) -> bool:
        """Check whether a file is a valid image."""
        try:
            with Image.open(path) as img:
                img.verify()
            return True
        except (OSError, ValueError):
            return False

    @staticmethod
    def resize_image(
        image: Image.Image,
        size: Size,
        keep_aspect: bool = True
    ) -> Image.Image:
        """Resize an image while optionally preserving aspect ratio."""
        image = image.convert("RGBA")

        if keep_aspect:
            return ImageOps.contain(
                image,
                size,
                method=ImageUtils.RESAMPLE
            )

        return image.resize(size, ImageUtils.RESAMPLE)

    @staticmethod
    def crop_image(
        image: Image.Image,
        size: Size,
        position: Tuple[float, float] = (0.5, 0.5)
    ) -> Image.Image:
        """Crop image to exact dimensions."""
        return ImageOps.fit(
            image.convert("RGBA"),
            size,
            method=ImageUtils.RESAMPLE,
            centering=position
        )

    @staticmethod
    def rounded_corners(
        image: Image.Image,
        radius: int = 20
    ) -> Image.Image:
        """Apply rounded corners with transparency."""
        image = image.convert("RGBA")

        mask = Image.new("L", image.size, 0)
        draw = ImageDraw.Draw(mask)

        draw.rounded_rectangle(
            (0, 0, image.width - 1, image.height - 1),
            radius=radius,
            fill=255
        )

        image.putalpha(
            ImageChops_multiply(image.getchannel("A"), mask)
        )

        return image

    @staticmethod
    def add_border(
        image: Image.Image,
        color: Tuple[int, int, int, int] = (255, 255, 255, 255),
        width: int = 4,
        radius: int = 20
    ) -> Image.Image:
        """Add a clean border around an image."""
        image = image.convert("RGBA")

        border = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(border)

        inset = width // 2

        draw.rounded_rectangle(
            (
                inset,
                inset,
                image.width - 1 - inset,
                image.height - 1 - inset
            ),
            radius=radius,
            outline=color,
            width=width
        )

        return Image.alpha_composite(image, border)

    @staticmethod
    def add_shadow(
        image: Image.Image,
        offset: Position = (8, 8),
        blur: int = 12,
        color: Tuple[int, int, int, int] = (0, 0, 0, 180)
    ) -> Image.Image:
        """Create a transparent drop shadow."""
        image = image.convert("RGBA")

        shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        shadow.putalpha(
            image.getchannel("A").point(
                lambda pixel: pixel * color[3] // 255
            )
        )

        shadow_colored = Image.new("RGBA", image.size, color)
        shadow_colored.putalpha(shadow.getchannel("A"))

        shadow_colored = shadow_colored.filter(
            ImageFilter.GaussianBlur(blur)
        )

        result = Image.new(
            "RGBA",
            (
                image.width + abs(offset[0]) + blur * 2,
                image.height + abs(offset[1]) + blur * 2
            ),
            (0, 0, 0, 0)
        )

        x = blur + max(offset[0], 0)
        y = blur + max(offset[1], 0)

        result.alpha_composite(shadow_colored, (x, y))
        result.alpha_composite(
            image,
            (blur + max(-offset[0], 0),
             blur + max(-offset[1], 0))
        )

        return result

    @staticmethod
    def paste_image(
        base: Image.Image,
        overlay: Image.Image,
        position: Position = (0, 0)
    ) -> Image.Image:
        """Paste an image using alpha compositing."""
        base = base.convert("RGBA")
        overlay = overlay.convert("RGBA")

        base.alpha_composite(overlay, position)

        return base

    @staticmethod
    def save_image(
        image: Image.Image,
        path: ImagePath,
        quality: int = 95
    ) -> None:
        """Save an image with appropriate format handling."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if path.suffix.lower() in (".jpg", ".jpeg"):
            image.convert("RGB").save(
                path,
                quality=quality,
                optimize=True
            )
        else:
            image.convert("RGBA").save(
                path,
                optimize=True
            )


def ImageChops_multiply(
    first: Image.Image,
    second: Image.Image
) -> Image.Image:
    """Multiply two alpha masks."""
    from PIL import ImageChops
    return ImageChops.multiply(first, second)


# Convenient module-level functions

open_image = ImageUtils.open_image
validate_image = ImageUtils.validate_image
resize_image = ImageUtils.resize_image
crop_image = ImageUtils.crop_image
rounded_corners = ImageUtils.rounded_corners
add_border = ImageUtils.add_border
add_shadow = ImageUtils.add_shadow
paste_image = ImageUtils.paste_image
save_image = ImageUtils.save_image
              
