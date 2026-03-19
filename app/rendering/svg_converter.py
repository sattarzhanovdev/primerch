from __future__ import annotations

def svg_bytes_to_png_bytes(svg_bytes: bytes, output_width: int | None = None, output_height: int | None = None) -> bytes:
    try:
        import cairosvg  # type: ignore
    except Exception as e:  # noqa: BLE001
        raise RuntimeError("SVG support requires CairoSVG") from e
    return cairosvg.svg2png(bytestring=svg_bytes, output_width=output_width, output_height=output_height)


def normalize_logo_bytes(logo_bytes: bytes, filename: str) -> tuple[bytes, str]:
    lower = filename.lower()
    if lower.endswith(".svg"):
        return svg_bytes_to_png_bytes(logo_bytes), "png"
    return logo_bytes, lower.rsplit(".", 1)[-1] if "." in lower else "bin"
