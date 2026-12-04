import pytest
from PIL import Image

from utils.graphics import typography


def test_typography_module_import():
    assert typography is not None


def test_typography_has_font_loader():
    assert callable(getattr(typography, "load_font", None))


def test_font_loading():
    font = typography.load_font(size=40)
    assert font is not None


def test_text_drawing():
    image = Image.new("RGBA", (600, 300), (0, 0, 0, 255))

    result = typography.draw_text(
        image,
        "WWE VOID",
        (50, 50),
        size=40
    )

    assert isinstance(result, Image.Image)
    assert result.size == image.size


def test_text_drawing_preserves_original():
    image = Image.new("RGBA", (600, 300), (0, 0, 0, 255))
    original = image.copy()

    typography.draw_text(
        image,
        "WWE VOID",
        (50, 50),
        size=40
    )

    assert list(image.getdata()) == list(original.getdata())
  
