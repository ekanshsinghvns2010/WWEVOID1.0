import pytest
from PIL import Image

from utils.image_utils import (
    ImageUtils,
    open_image,
    validate_image,
    resize_image,
    crop_image,
    rounded_corners,
    add_border,
    add_shadow,
    paste_image,
    save_image,
)


@pytest.fixture
def sample_image():
    return Image.new("RGBA", (400, 600), (255, 0, 0, 255))


@pytest.fixture
def image_file(tmp_path, sample_image):
    path = tmp_path / "sample.png"
    sample_image.save(path)
    return path


def test_open_image(image_file):
    img = open_image(image_file)
    assert img.mode == "RGBA"


def test_missing_image():
    with pytest.raises(FileNotFoundError):
        open_image("missing.png")


def test_validate_image(image_file):
    assert validate_image(image_file) is True


def test_invalid_image(tmp_path):
    path = tmp_path / "invalid.png"
    path.write_text("invalid")
    assert validate_image(path) is False


def test_resize(sample_image):
    result = resize_image(sample_image, (200, 200))
    assert result.width <= 200
    assert result.height <= 200


def test_resize_exact(sample_image):
    result = resize_image(
        sample_image, (200, 200), keep_aspect=False
    )
    assert result.size == (200, 200)


def test_crop(sample_image):
    result = crop_image(sample_image, (300, 300))
    assert result.size == (300, 300)


def test_rounded_corners(sample_image):
    result = rounded_corners(sample_image, 30)
    assert result.mode == "RGBA"
    assert result.getpixel((0, 0))[3] == 0


def test_add_border(sample_image):
    result = add_border(sample_image)
    assert result.size == sample_image.size


def test_add_shadow(sample_image):
    result = add_shadow(sample_image)
    assert result.width > sample_image.width


def test_paste_image():
    base = Image.new("RGBA", (500, 500), (0, 0, 0, 255))
    overlay = Image.new("RGBA", (100, 100), (255, 0, 0, 255))

    result = paste_image(base, overlay, (50, 50))
    assert result.getpixel((50, 50)) == (255, 0, 0, 255)


def test_save_png(tmp_path, sample_image):
    path = tmp_path / "output.png"
    save_image(sample_image, path)
    assert path.exists()


def test_save_jpg(tmp_path, sample_image):
    path = tmp_path / "output.jpg"
    save_image(sample_image, path)

    with Image.open(path) as img:
        assert img.mode == "RGB"


def test_image_utils_class():
    assert hasattr(ImageUtils, "open_image")
    assert hasattr(ImageUtils, "resize_image")
    assert hasattr(ImageUtils, "crop_image")
