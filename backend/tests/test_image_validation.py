from io import BytesIO

import pytest
from PIL import Image

from app.services.image_validation import InvalidImage, validate_image_bytes


def make_png(size=(96, 96)):
    stream = BytesIO()
    Image.new("RGB", size, color=(50, 120, 70)).save(stream, format="PNG")
    return stream.getvalue()


def test_image_is_validated_from_content_and_filename_is_sanitized():
    valid = validate_image_bytes(make_png(), r"C:\\fakepath\\leaf.png")
    assert valid.extension == ".png"
    assert valid.rgb_image.size == (96, 96)
    assert valid.safe_original_filename == "leaf.png"


def test_extension_does_not_make_non_image_content_valid():
    with pytest.raises(InvalidImage, match="readable"):
        validate_image_bytes(b"not really an image", "leaf.png")


def test_too_small_image_is_rejected():
    with pytest.raises(InvalidImage, match="at least 64"):
        validate_image_bytes(make_png((32, 48)), "small.png")
