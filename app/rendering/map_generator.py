from __future__ import annotations

from PIL import Image, ImageChops, ImageFilter


def generate_photoshop_like_maps(template_path: str, *, size: tuple[int, int]) -> dict[str, Image.Image]:
    """
    Best-effort auto maps (no external ML weights) to mimic PSD mockup workflow.
    Returns full-size grayscale maps: displacement/shadow/highlight/mask.
    """
    template = Image.open(template_path).convert("RGBA")
    if template.size != size:
        template = template.resize(size, resample=Image.Resampling.LANCZOS)

    luma = template.convert("L")

    # Displacement: high-pass around 128
    blur = luma.filter(ImageFilter.GaussianBlur(radius=max(6.0, min(size) / 55.0)))
    disp = ImageChops.subtract(luma, blur, scale=1.0, offset=128)
    # Slightly compress extremes to reduce over-warping on clean logos.
    disp = disp.point(lambda p: int(128 + (p - 128) * 0.75))
    disp = disp.filter(ImageFilter.GaussianBlur(radius=max(1.4, min(size) / 120.0)))

    shadow, highlight = _auto_light_maps_from_luma(luma)

    # Surface mask: background subtraction by corner sampling (works best for uniform backgrounds).
    mask = _surface_mask_from_corners(template)

    return {"displacement": disp, "shadow": shadow, "highlight": highlight, "mask": mask}


def _auto_light_maps_from_luma(luma: Image.Image) -> tuple[Image.Image, Image.Image]:
    try:
        import numpy as np  # type: ignore
    except Exception:
        return luma, Image.new("L", luma.size, 0)

    l = luma.filter(ImageFilter.GaussianBlur(radius=max(3.0, min(luma.size) / 60.0)))
    L = np.asarray(l, dtype=np.float32) / 255.0
    low = np.asarray(l.filter(ImageFilter.GaussianBlur(radius=max(10.0, min(luma.size) / 18.0))), dtype=np.float32) / 255.0
    H = np.clip((L - low) * 2.2, -1.0, 1.0)
    gy, gx = np.gradient(H)
    nx = -gx * 3.0
    ny = -gy * 3.0
    nz = 1.0
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx /= nlen
    ny /= nlen
    nz /= nlen
    lx, ly, lz = (-0.35, -0.25, 1.0)
    llen = (lx * lx + ly * ly + lz * lz) ** 0.5
    lx, ly, lz = lx / llen, ly / llen, lz / llen
    intensity = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    shadow = np.clip(0.55 + 0.45 * intensity, 0.0, 1.0)
    highlight = np.clip((intensity - 0.65) * 2.2, 0.0, 1.0)
    highlight = highlight**1.1
    return (
        Image.fromarray((shadow * 255.0).astype(np.uint8), mode="L"),
        Image.fromarray((highlight * 255.0).astype(np.uint8), mode="L"),
    )


def _surface_mask_from_corners(img: Image.Image) -> Image.Image:
    try:
        import numpy as np  # type: ignore
    except Exception:
        return Image.new("L", img.size, 255)

    rgb = img.convert("RGB")
    arr = np.asarray(rgb, dtype=np.int16)
    h, w, _ = arr.shape

    samples = np.concatenate(
        [
            arr[0:20, 0:20].reshape(-1, 3),
            arr[0:20, w - 20 : w].reshape(-1, 3),
            arr[h - 20 : h, 0:20].reshape(-1, 3),
            arr[h - 20 : h, w - 20 : w].reshape(-1, 3),
        ],
        axis=0,
    )
    bg = np.median(samples, axis=0)
    dist = np.sqrt(((arr - bg) ** 2).sum(axis=2)).astype(np.float32)
    # threshold is intentionally low; we blur to soften edges.
    m = (dist > 18.0).astype(np.uint8) * 255
    mask = Image.fromarray(m, mode="L").filter(ImageFilter.GaussianBlur(radius=max(2.0, min(img.size) / 120.0)))
    # tighten slightly
    mask = mask.point(lambda p: 255 if p > 120 else 0)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=max(1.0, min(img.size) / 160.0)))
    return mask
