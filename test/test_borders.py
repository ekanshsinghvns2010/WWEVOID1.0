import pytest
from PIL import Image

from utils.graphics import borders


@pytest.fixture
def sample_image():
    return Image.new("RGBA", (400, 600), (20, 20, 20, 255))


def test_borders_module_import():
    assert borders is not None


def test_border_functions_available():
    assert callable(getattr(borders, "apply_border", None))


def test_border_output(sample_image):
    result = borders.apply_border(sample_image)

    assert isinstance(result, Image.Image)
    assert result.mode == "RGBA"


def test_border_preserves_dimensions(sample_image):
    result = borders.apply_border(sample_image)

    assert result.size == sample_image.size


def test_border_does_not_modify_original(sample_image):
    original = sample_image.copy()

    borders.apply_border(sample_image)

    assert list(sample_image.getdata()) == list(original.getdata())
  
