from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.storage.paths import ensure_dirs, resolve_media_path, stored_path


def _safe_ext(filename: str | None) -> str:
    if not filename or "." not in filename:
        return ""
    ext = filename.rsplit(".", 1)[-1].lower()
    if len(ext) > 10:
        return ""
    return "." + ext


def save_upload_file(file: UploadFile, subdir: str, filename_hint: str) -> str:
    ensure_dirs()
    ext = _safe_ext(file.filename)
    name = f"{filename_hint}_{uuid4().hex}{ext}"
    stored = stored_path(subdir, name)
    out_path = resolve_media_path(stored)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(read_upload_file_bytes(file))
    return stored


def read_upload_file_bytes(file: UploadFile) -> bytes:
    try:
        file.file.seek(0)
    except Exception:
        pass
    data = file.file.read()
    try:
        file.file.seek(0)
    except Exception:
        pass
    return data


def sha256_upload_file(file: UploadFile) -> str:
    data = read_upload_file_bytes(file)
    return hashlib.sha256(data).hexdigest()


def save_pil_image(img: "object", subdir: str, filename: str, *, format: str = "PNG") -> str:
    """
    Save a Pillow Image to MEDIA_ROOT and return a stored relative path.
    """
    ensure_dirs()
    stored = stored_path(subdir, filename)
    out_path = resolve_media_path(stored)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Import locally to avoid hard dependency at import time.
    from PIL import Image  # type: ignore

    if isinstance(img, Image.Image):
        img.save(out_path, format=format)
    else:
        raise TypeError("img must be a PIL.Image.Image")
    return stored
