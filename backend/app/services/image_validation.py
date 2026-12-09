from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
import warnings

from PIL import Image, UnidentifiedImageError

from ..config import MAX_IMAGE_DIMENSION, MAX_IMAGE_PIXELS, MAX_UPLOAD_BYTES, MIN_IMAGE_DIMENSION


class InvalidImage(ValueError):
    """An upload is not an acceptable readable plant image."""


@dataclass(frozen=True)
class ValidatedImage:
    data: bytes
    rgb_image: Image.Image
    safe_original_filename: str
    extension: str


def safe_original_filename(filename: str | None) -> str:
    leaf_name = Path((filename or "uploaded-image").replace("\\", "/")).name
    leaf_name = re.sub(r"[\x00-\x1f\x7f]", "", leaf_name).strip(" .")
    return (leaf_name or "uploaded-image")[:255]


def validate_image_bytes(data: bytes, filename: str | None = None) -> ValidatedImage:
    if not data:
        raise InvalidImage("The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise InvalidImage("Image exceeds the configured upload size limit.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as source:
                actual_format = source.format
                width, height = source.size
                if actual_format not in {"JPEG", "PNG"}:
                    raise InvalidImage("Upload a JPG or PNG image.")
                if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
                    raise InvalidImage("Image dimensions must be at least 64 by 64 pixels.")
                if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION or width * height > MAX_IMAGE_PIXELS:
                    raise InvalidImage("Image dimensions are too large to process safely.")
                source.verify()
            with Image.open(BytesIO(data)) as decoded:
                decoded.load()
                rgb_image = decoded.convert("RGB")
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, EOFError, SyntaxError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise InvalidImage("The uploaded file is not a readable JPG or PNG image.") from exc

    extension = ".jpg" if actual_format == "JPEG" else ".png"
    return ValidatedImage(data, rgb_image, safe_original_filename(filename), extension)
