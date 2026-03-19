from __future__ import annotations

from pathlib import Path

from app.core.config import settings


def ensure_dirs() -> None:
    settings.media_root.mkdir(parents=True, exist_ok=True)
    (settings.media_root / "logos").mkdir(parents=True, exist_ok=True)
    (settings.media_root / "templates").mkdir(parents=True, exist_ok=True)
    (settings.media_root / "renders").mkdir(parents=True, exist_ok=True)


def resolve_media_path(stored_path: str | Path) -> Path:
    p = Path(stored_path)
    if p.is_absolute():
        return p
    return settings.media_root / p


def media_path(*parts: str) -> Path:
    return settings.media_root.joinpath(*parts)


def media_logo_path(filename: str) -> Path:
    return media_path("logos", filename)


def media_template_path(filename: str) -> Path:
    return media_path("templates", filename)


def media_render_path(filename: str) -> Path:
    return media_path("renders", filename)


def stored_path(subdir: str, filename: str) -> str:
    return str(Path(subdir) / filename)
