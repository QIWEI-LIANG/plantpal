from io import BytesIO
import warnings

from PIL import Image, ImageOps

from .errors import RecognitionError, file_too_large, invalid_image

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000
MIN_EDGE = 224
FORMATS = ("JPEG", "PNG", "WEBP")


def pixel_limit():
    return RecognitionError(
        "图片最多可包含 1600 万像素。", "The image must be at most 16 million pixels.",
        "pixel_limit", 413,
    )


def decode_upload(data):
    if not data:
        raise invalid_image()
    if len(data) > MAX_FILE_BYTES:
        raise file_too_large()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as image:
                if image.format not in FORMATS:
                    raise RecognitionError(
                        "请选择 JPG、PNG 或 WebP 图片。", "Use a JPEG, PNG or WebP image.",
                        "unsupported_format", 415,
                    )
                if image.width * image.height > MAX_PIXELS:
                    raise pixel_limit()
                if getattr(image, "n_frames", 1) != 1:
                    raise RecognitionError(
                        "请选择单帧图片。", "Use a single-frame image.",
                        "animated_image", 415,
                    )
                image.verify()
            with Image.open(BytesIO(data)) as image:
                image.load()
                oriented = ImageOps.exif_transpose(image)
                if min(oriented.size) < MIN_EDGE:
                    raise RecognitionError(
                        "图片宽度和高度均须至少为 224 像素。", "Both oriented edges must be at least 224 pixels.",
                        "image_too_small",
                    )
                clean = Image.new("RGB", oriented.size)
                clean.paste(oriented.convert("RGB"))
                return clean
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise pixel_limit() from None
    except (OSError, ValueError, SyntaxError, EOFError):
        raise invalid_image() from None
