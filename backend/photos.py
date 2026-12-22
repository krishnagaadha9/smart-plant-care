"""Uploaded photos are checked, turned upright and saved smaller under a name the app makes up."""

import warnings
from io import BytesIO
from uuid import uuid4

from PIL import Image, ImageOps

from backend.config import photos_dir

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
LONGEST_SIDE = 1600


class BadPhoto(ValueError):
    pass


def save_photo(plant_id: str, data: bytes) -> str:
    """Return the new file name. The plant's earlier photo file is kept."""
    try:
        with warnings.catch_warnings():
            # Pillow only warns about pictures with a huge pixel count. Refuse them.
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as picture:
                picture = ImageOps.exif_transpose(picture).convert("RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, Warning) as problem:
        raise BadPhoto("Choose a JPEG, PNG or WebP photo that opens normally") from problem
    picture.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
    name = f"{plant_id}-{uuid4().hex}.jpg"
    picture.save(photos_dir() / name, "JPEG", quality=88)
    return name
