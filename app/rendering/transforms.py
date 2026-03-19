from __future__ import annotations

import math

from PIL import Image, ImageOps


def apply_mirror(image: Image.Image, mirrored: bool) -> Image.Image:
    if not mirrored:
        return image
    return ImageOps.mirror(image)


def apply_scale(image: Image.Image, scale: float) -> Image.Image:
    if scale <= 0:
        scale = 1.0
    w, h = image.size
    return image.resize((max(1, int(w * scale)), max(1, int(h * scale))), resample=Image.Resampling.LANCZOS)


def apply_rotation(image: Image.Image, rotation_deg: float) -> Image.Image:
    if rotation_deg % 360 == 0:
        return image
    return image.rotate(rotation_deg, expand=True, resample=Image.Resampling.BICUBIC)


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def deg_to_rad(deg: float) -> float:
    return deg * math.pi / 180.0

