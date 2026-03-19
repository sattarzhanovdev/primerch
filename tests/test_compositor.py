from __future__ import annotations

from pathlib import Path

from PIL import Image

from app.db.models.print_zone import PrintZone
from app.rendering.compositor import composite_logo_on_template


def test_composite_returns_png_bytes(tmp_path: Path) -> None:
    template = tmp_path / "t.png"
    Image.new("RGBA", (200, 200), (255, 255, 255, 255)).save(template, format="PNG")
    logo_img = Image.new("RGBA", (40, 40), (255, 0, 0, 255))
    logo_bytes = _png_bytes(logo_img)
    zone = PrintZone(
        variant_id=1,
        name="front",
        x=10,
        y=10,
        width=100,
        height=100,
        rotation_min_deg=-30,
        rotation_max_deg=30,
        scale_min=0.5,
        scale_max=2.0,
        allowed_formats="png",
    )
    out = composite_logo_on_template(
        template_path=str(template),
        logo_bytes=logo_bytes,
        logo_filename="logo.png",
        zone=zone,
        x=0,
        y=0,
        scale=1.0,
        rotation_deg=0.0,
        mirrored=False,
        output_size=(200, 200),
    )
    assert out.startswith(b"\x89PNG")


def _png_bytes(img: Image.Image) -> bytes:
    import io

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

