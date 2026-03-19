from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def generate_placeholder_template(path: Path, width: int, height: int, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (245, 245, 245, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=(30, 30, 30, 255), width=3)
    for i in range(0, width, 40):
        draw.line([(i, 0), (0, i)], fill=(220, 220, 220, 255), width=2)
    draw.text((20, 20), f"Template: {label}", fill=(20, 20, 20, 255))
    img.save(path, format="PNG")

