import pytest
from PIL import Image

from utils.graphics import effects


@pytest.fixture
def sample_image():
    return Image.new("RGBA", (400, 600), (100, 100, 100, 255))


def test_effects_module_import():
    assert effects is not None


def test_effect_function_available():
    assert callable(getattr(effects, "apply_effect", None))


def test_effect_output(sample_image):
    result = effects.apply_effect(sample_image)

    assert isinstance(result, Image.Image)
    assert result.mode == "RGBA"


def test_effect_preserves_dimensions(sample_image):
    result = effects.apply_effect(sample_image)

    assert result.size == sample_image.size


def test_effect_does_not_modify_original(sample_image):
    original = sample_image.copy()

    effects.apply_effect(sample_image)

    assert list(sample_image.getdata()) == list(original.getdata())
  
