from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Literal

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageFilter

from app.db.models.print_zone import PrintZone
from app.rendering.svg_converter import normalize_logo_bytes
from app.rendering.transforms import apply_mirror, apply_rotation, apply_scale, clamp


MaterialType = Literal["fabric", "ceramic"]


def _load_map(
    map_img: Image.Image | None,
    *,
    logo_size: tuple[int, int],
    template_size: tuple[int, int],
    paste_x: int,
    paste_y: int,
    fill: int = 128,
) -> Image.Image | None:
    if map_img is None:
        return None

    if map_img.mode != "L":
        map_img = map_img.convert("L")

    if map_img.size == template_size:
        w, h = logo_size
        left = max(0, paste_x)
        top = max(0, paste_y)
        right = min(template_size[0], paste_x + w)
        bottom = min(template_size[1], paste_y + h)

        cropped = Image.new("L", (w, h), fill)
        if right > left and bottom > top:
            part = map_img.crop((left, top, right, bottom))
            cropped.paste(part, (left - paste_x, top - paste_y))
        map_img = cropped

    if map_img.size != logo_size:
        map_img = map_img.resize(logo_size, resample=Image.Resampling.BILINEAR)

    return map_img


def _template_patch(template: Image.Image, x: int, y: int, w: int, h: int) -> Image.Image:
    tw, th = template.size
    out = Image.new("RGBA", (w, h), (255, 255, 255, 255))

    left = max(0, x)
    top = max(0, y)
    right = min(tw, x + w)
    bottom = min(th, y + h)

    if right <= left or bottom <= top:
        return out

    part = template.crop((left, top, right, bottom))
    out.paste(part, (left - x, top - y))
    return out


def _load_template(template_path: str, output_size: tuple[int, int]) -> Image.Image:
    path = Path(template_path)
    if not path.exists():
        return Image.new("RGBA", output_size, (245, 245, 245, 255))

    img = Image.open(path).convert("RGBA")
    if img.size != output_size:
        img = img.resize(output_size, resample=Image.Resampling.LANCZOS)
    return img


def _load_logo(logo_bytes: bytes, logo_filename: str) -> Image.Image:
    normalized_bytes, _ = normalize_logo_bytes(logo_bytes, logo_filename)
    return Image.open(BytesIO(normalized_bytes)).convert("RGBA")


def _supersample_logo(logo: Image.Image, factor: int = 2) -> Image.Image:
    if factor <= 1:
        return logo
    return logo.resize(
        (logo.width * factor, logo.height * factor),
        resample=Image.Resampling.LANCZOS,
    )


def _downsample_logo(logo: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    if logo.size == target_size:
        return logo
    return logo.resize(target_size, resample=Image.Resampling.LANCZOS)


def _derive_displacement_from_patch(patch: Image.Image, logo_size: tuple[int, int]) -> Image.Image:
    gray = patch.convert("L").resize(logo_size, resample=Image.Resampling.BILINEAR)
    blur = gray.filter(ImageFilter.GaussianBlur(radius=max(2.0, min(logo_size) / 70.0)))
    high = ImageChops.subtract(gray, blur, scale=1.0, offset=128)

    arr = np.asarray(high, dtype=np.float32)
    arr = (arr - 128.0) * 1.8 + 128.0
    arr = np.clip(arr, 0, 255).astype(np.uint8)

    return Image.fromarray(arr, mode="L")


def _apply_mask_map(logo: Image.Image, mask_map: Image.Image | None) -> Image.Image:
    if mask_map is None:
        return logo
    alpha = logo.getchannel("A")
    alpha = ImageChops.multiply(alpha, mask_map.convert("L"))
    out = logo.copy()
    out.putalpha(alpha)
    return out


def _apply_print_area_mask(
    logo: Image.Image,
    print_mask: Image.Image | None,
) -> Image.Image:
    if print_mask is None:
        return logo

    alpha = logo.getchannel("A")
    pm = print_mask.convert("L").resize(logo.size, resample=Image.Resampling.BILINEAR)
    alpha = ImageChops.multiply(alpha, pm)

    out = logo.copy()
    out.putalpha(alpha)
    return out


def _apply_occlusion_mask(
    logo: Image.Image,
    occlusion_mask: Image.Image | None,
) -> Image.Image:
    if occlusion_mask is None:
        return logo

    alpha = logo.getchannel("A")
    om = occlusion_mask.convert("L").resize(logo.size, resample=Image.Resampling.BILINEAR)
    alpha = ImageChops.multiply(alpha, om)

    out = logo.copy()
    out.putalpha(alpha)
    return out


def _displace_with_map(
    logo: Image.Image,
    displacement_map: Image.Image,
    *,
    max_shift_px: float = 8.0,
    map_strength: float = 0.12,
) -> Image.Image:
    w, h = logo.size
    if w < 4 or h < 4:
        return logo

    disp = displacement_map.convert("L").filter(
        ImageFilter.GaussianBlur(radius=max(1.0, min(w, h) / 140.0))
    )

    field = (np.asarray(disp, dtype=np.float32) - 128.0) / 128.0
    gy, gx = np.gradient(field)
    gmag = np.sqrt(gx * gx + gy * gy) + 1e-6

    dx_dir = gx / gmag
    dy_dir = gy / gmag

    field_boosted = np.tanh(field * 2.0) * map_strength
    grad_factor = np.clip(gmag * 10.0, 0.10, 1.0)

    dx = dx_dir * field_boosted * grad_factor * max_shift_px
    dy = dy_dir * field_boosted * grad_factor * max_shift_px

    dx = np.clip(dx, -max_shift_px, max_shift_px)
    dy = np.clip(dy, -max_shift_px, max_shift_px)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    src_x = np.clip(xx + dx, 0.0, w - 1.001)
    src_y = np.clip(yy + dy, 0.0, h - 1.001)

    rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)

    x0 = np.floor(src_x).astype(np.int32)
    y0 = np.floor(src_y).astype(np.int32)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)

    wx = src_x - x0
    wy = src_y - y0

    Ia = rgba[y0, x0]
    Ib = rgba[y0, x1]
    Ic = rgba[y1, x0]
    Id = rgba[y1, x1]

    wa = (1.0 - wx) * (1.0 - wy)
    wb = wx * (1.0 - wy)
    wc = (1.0 - wx) * wy
    wd = wx * wy

    out = (
        Ia * wa[..., None]
        + Ib * wb[..., None]
        + Ic * wc[..., None]
        + Id * wd[..., None]
    )
    out = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def _cylindrical_warp_logo(
    logo: Image.Image,
    *,
    strength_x: float = 0.30,
    strength_y: float = 0.06,
) -> Image.Image:
    rgba = np.asarray(logo.convert("RGBA"), dtype=np.uint8)
    h, w = rgba.shape[:2]

    if w < 4 or h < 4:
        return logo

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0
    ny = (yy / max(h - 1, 1)) * 2.0 - 1.0

    src_x = xx + (nx ** 3) * strength_x * w * 0.22
    src_y = yy + (nx ** 2) * strength_y * h * 0.18

    src_x = np.clip(src_x, 0.0, w - 1.001)
    src_y = np.clip(src_y, 0.0, h - 1.001)

    x0 = np.floor(src_x).astype(np.int32)
    y0 = np.floor(src_y).astype(np.int32)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)

    wx = src_x - x0
    wy = src_y - y0

    rgba_f = rgba.astype(np.float32)

    Ia = rgba_f[y0, x0]
    Ib = rgba_f[y0, x1]
    Ic = rgba_f[y1, x0]
    Id = rgba_f[y1, x1]

    wa = (1.0 - wx) * (1.0 - wy)
    wb = wx * (1.0 - wy)
    wc = (1.0 - wx) * wy
    wd = wx * wy

    out = (
        Ia * wa[..., None]
        + Ib * wb[..., None]
        + Ic * wc[..., None]
        + Id * wd[..., None]
    )

    out = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def _soften_print_alpha(
    logo: Image.Image,
    *,
    blur_radius: float = 0.15,
    opacity: float = 0.96,
    edge_noise_strength: float = 0.01,
) -> Image.Image:
    rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)
    alpha = rgba[..., 3]

    if blur_radius > 0:
        alpha_img = Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8), mode="L")
        alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
        alpha = np.asarray(alpha_img, dtype=np.float32)

    if edge_noise_strength > 0:
        noise = np.random.normal(0.0, 255.0 * edge_noise_strength, alpha.shape).astype(np.float32)
        edge = cv2.Laplacian(alpha, cv2.CV_32F, ksize=3)
        edge_mask = np.clip(np.abs(edge) / 70.0, 0.0, 1.0)
        alpha = alpha + noise * edge_mask

    alpha *= opacity
    rgba[..., 3] = np.clip(alpha, 0, 255)

    return Image.fromarray(rgba.astype(np.uint8), mode="RGBA")


def _apply_ink_absorption(
    logo: Image.Image,
    *,
    blur_radius: float = 0.08,
    opacity: float = 0.995,
) -> Image.Image:
    rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)

    rgb_img = Image.fromarray(np.clip(rgba[..., :3], 0, 255).astype(np.uint8), mode="RGB")
    if blur_radius > 0:
        rgb_img = rgb_img.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    rgba[..., :3] = np.asarray(rgb_img, dtype=np.float32)
    rgba[..., 3] *= opacity
    rgba[..., 3] = np.clip(rgba[..., 3], 0, 255)

    return Image.fromarray(rgba.astype(np.uint8), mode="RGBA")


def _apply_surface_lighting(
    logo: Image.Image,
    patch: Image.Image,
    *,
    shadow_strength: float = 0.12,
    highlight_strength: float = 0.04,
    desaturate_in_shadows: float = 0.04,
) -> Image.Image:
    logo_rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)
    patch_rgb = np.asarray(
        patch.convert("RGB").resize(logo.size, resample=Image.Resampling.BILINEAR),
        dtype=np.float32,
    )

    luma = (
        0.299 * patch_rgb[..., 0]
        + 0.587 * patch_rgb[..., 1]
        + 0.114 * patch_rgb[..., 2]
    ) / 255.0

    luma = cv2.GaussianBlur(luma, (0, 0), sigmaX=3.0, sigmaY=3.0)
    mean_luma = float(np.mean(luma))
    rel = luma - mean_luma

    factor = 1.0 + rel * (shadow_strength + highlight_strength)
    factor = np.clip(factor, 1.0 - shadow_strength, 1.0 + highlight_strength)

    rgb = logo_rgba[..., :3] * factor[..., None]

    gray = np.mean(rgb, axis=2, keepdims=True)
    shadow_mask = np.clip((mean_luma - luma) * 2.0, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - desaturate_in_shadows * shadow_mask) + gray * (desaturate_in_shadows * shadow_mask)

    logo_rgba[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(logo_rgba.astype(np.uint8), mode="RGBA")


def _apply_fabric_texture(
    logo: Image.Image,
    patch: Image.Image,
    *,
    texture_strength: float = 0.04,
) -> Image.Image:
    logo_rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)
    patch_gray = np.asarray(
        patch.convert("L").resize(logo.size, resample=Image.Resampling.BILINEAR),
        dtype=np.float32,
    )

    low = cv2.GaussianBlur(patch_gray, (0, 0), sigmaX=4.5, sigmaY=4.5)
    texture = (patch_gray - low) / 255.0

    factor = 1.0 + texture * texture_strength
    factor = np.clip(factor, 0.94, 1.06)

    logo_rgba[..., :3] *= factor[..., None]
    logo_rgba[..., :3] = np.clip(logo_rgba[..., :3], 0, 255)

    return Image.fromarray(logo_rgba.astype(np.uint8), mode="RGBA")


def _apply_fold_shading(
    logo: Image.Image,
    patch: Image.Image,
    *,
    shadow_strength: float = 0.16,
    highlight_strength: float = 0.05,
    saturation_loss_in_shadows: float = 0.05,
    blur_sigma: float = 2.0,
) -> Image.Image:
    logo_rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)
    patch_rgb = np.asarray(
        patch.convert("RGB").resize(logo.size, resample=Image.Resampling.BILINEAR),
        dtype=np.float32,
    )

    luma = (
        0.299 * patch_rgb[..., 0]
        + 0.587 * patch_rgb[..., 1]
        + 0.114 * patch_rgb[..., 2]
    ) / 255.0

    smooth = cv2.GaussianBlur(luma, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    broad = cv2.GaussianBlur(luma, (0, 0), sigmaX=blur_sigma * 2.5, sigmaY=blur_sigma * 2.5)
    relief = smooth - broad

    relief_std = float(np.std(relief)) + 1e-6
    relief_n = np.clip(relief / (relief_std * 2.5), -1.0, 1.0)

    shadow_mask = np.clip(-relief_n, 0.0, 1.0)
    highlight_mask = np.clip(relief_n, 0.0, 1.0)

    rgb = logo_rgba[..., :3]
    rgb *= (1.0 - shadow_mask[..., None] * shadow_strength)
    rgb *= (1.0 + highlight_mask[..., None] * highlight_strength)

    gray = np.mean(rgb, axis=2, keepdims=True)
    rgb = rgb * (1.0 - shadow_mask[..., None] * saturation_loss_in_shadows) + \
          gray * (shadow_mask[..., None] * saturation_loss_in_shadows)

    logo_rgba[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(logo_rgba.astype(np.uint8), mode="RGBA")


def _apply_ceramic_shading(
    logo: Image.Image,
    patch: Image.Image,
    *,
    edge_darkening: float = 0.11,
    local_lighting_strength: float = 0.07,
) -> Image.Image:
    logo_rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)
    patch_rgb = np.asarray(
        patch.convert("RGB").resize(logo.size, resample=Image.Resampling.BILINEAR),
        dtype=np.float32,
    )

    h, w = logo.size[1], logo.size[0]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0

    cylinder = 1.0 - edge_darkening * (nx ** 2)
    cylinder = np.clip(cylinder, 0.88, 1.0)

    luma = (
        0.299 * patch_rgb[..., 0]
        + 0.587 * patch_rgb[..., 1]
        + 0.114 * patch_rgb[..., 2]
    ) / 255.0
    luma = cv2.GaussianBlur(luma, (0, 0), sigmaX=2.0, sigmaY=2.0)
    mean_luma = float(np.mean(luma))
    rel = np.clip(luma - mean_luma, -0.2, 0.2)

    factor = cylinder * (1.0 + rel * local_lighting_strength)
    factor = np.clip(factor, 0.86, 1.04)

    logo_rgba[..., :3] *= factor[..., None]
    logo_rgba[..., :3] = np.clip(logo_rgba[..., :3], 0, 255)

    return Image.fromarray(logo_rgba.astype(np.uint8), mode="RGBA")


def _blend_print_into_patch_fabric(
    patch: Image.Image,
    logo: Image.Image,
    *,
    print_strength: float = 0.96,
) -> Image.Image:
    base = np.asarray(patch.convert("RGBA"), dtype=np.float32)
    over = np.asarray(logo.convert("RGBA"), dtype=np.float32)

    alpha = (over[..., 3:4] / 255.0) * print_strength
    base_rgb = base[..., :3]
    over_rgb = over[..., :3]

    base_luma = (
        0.299 * base_rgb[..., 0:1]
        + 0.587 * base_rgb[..., 1:2]
        + 0.114 * base_rgb[..., 2:3]
    ) / 255.0

    mean_luma = float(np.mean(base_luma))
    rel = np.clip(base_luma - mean_luma, -0.25, 0.25)

    shaded_logo = over_rgb * (1.0 + rel * 0.14)
    shaded_logo = np.clip(shaded_logo, 0, 255)

    out_rgb = base_rgb * (1.0 - alpha) + shaded_logo * alpha

    out = base.copy()
    out[..., :3] = np.clip(out_rgb, 0, 255)
    out[..., 3] = 255
    return Image.fromarray(out.astype(np.uint8), mode="RGBA")

def _reduce_logo_saturation(logo: Image.Image, factor: float = 0.92) -> Image.Image:
    rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)
    rgb = rgba[..., :3]

    gray = np.mean(rgb, axis=2, keepdims=True)
    rgb = gray * (1.0 - factor) + rgb * factor

    rgba[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(rgba.astype(np.uint8), mode="RGBA")

def _blend_print_into_patch_ceramic(
    patch: Image.Image,
    logo: Image.Image,
    *,
    print_strength: float = 0.99,
) -> Image.Image:
    base = np.asarray(patch.convert("RGBA"), dtype=np.float32)
    over = np.asarray(logo.convert("RGBA"), dtype=np.float32)

    alpha = (over[..., 3:4] / 255.0) * print_strength
    base_rgb = base[..., :3]
    over_rgb = over[..., :3]

    patch_luma = (
        0.299 * base_rgb[..., 0:1]
        + 0.587 * base_rgb[..., 1:2]
        + 0.114 * base_rgb[..., 2:3]
    ) / 255.0
    patch_luma = cv2.GaussianBlur(patch_luma, (0, 0), sigmaX=1.8, sigmaY=1.8)
    mean_luma = float(np.mean(patch_luma))
    rel = np.clip(patch_luma - mean_luma, -0.15, 0.15)

    adjusted_logo = over_rgb * (1.0 + rel * 0.10)
    adjusted_logo = np.clip(adjusted_logo, 0, 255)

    out_rgb = base_rgb * (1.0 - alpha) + adjusted_logo * alpha

    out = base.copy()
    out[..., :3] = np.clip(out_rgb, 0, 255)
    out[..., 3] = 255
    return Image.fromarray(out.astype(np.uint8), mode="RGBA")


def _composite_patch(template: Image.Image, patch: Image.Image, x: int, y: int) -> None:
    tw, th = template.size
    pw, ph = patch.size

    left = max(0, x)
    top = max(0, y)
    right = min(tw, x + pw)
    bottom = min(th, y + ph)

    if right <= left or bottom <= top:
        return

    crop = patch.crop((left - x, top - y, right - x, bottom - y))
    template.alpha_composite(crop, dest=(left, top))


def _render_logo_fabric(
    logo: Image.Image,
    patch: Image.Image,
    *,
    displacement_map: Image.Image | None,
    mask_map: Image.Image | None,
    print_mask: Image.Image | None,
    occlusion_mask: Image.Image | None,
) -> Image.Image:
    if displacement_map is None:
        displacement_map = _derive_displacement_from_patch(patch, logo.size)

    logo = _displace_with_map(
        logo,
        displacement_map=displacement_map,
        max_shift_px=max(4.0, min(logo.size) / 90.0),
        map_strength=0.14,
    )

    logo = _apply_mask_map(logo, mask_map)
    logo = _apply_print_area_mask(logo, print_mask)
    logo = _apply_occlusion_mask(logo, occlusion_mask)

    logo = _soften_print_alpha(
        logo,
        blur_radius=0.16,
        opacity=0.965,
        edge_noise_strength=0.008,
    )

    logo = _apply_ink_absorption(
        logo,
        blur_radius=max(0.10, min(logo.size) / 1700.0),
        opacity=0.99,
    )

    logo = _apply_surface_lighting(
        logo,
        patch,
        shadow_strength=0.16,
        highlight_strength=0.05,
        desaturate_in_shadows=0.05,
    )

    logo = _apply_fold_shading(
        logo,
        patch,
        shadow_strength=0.16,
        highlight_strength=0.05,
        saturation_loss_in_shadows=0.05,
        blur_sigma=2.0,
    )

    logo = _apply_fabric_texture(
        logo,
        patch,
        texture_strength=0.04,
    )

    return logo


def _apply_ceramic_texture_relief(
    logo: Image.Image,
    patch: Image.Image,
    *,
    texture_strength: float = 0.035,
) -> Image.Image:
    logo_rgba = np.asarray(logo.convert("RGBA"), dtype=np.float32)
    patch_gray = np.asarray(
        patch.convert("L").resize(logo.size, resample=Image.Resampling.BILINEAR),
        dtype=np.float32,
    )

    low = cv2.GaussianBlur(patch_gray, (0, 0), sigmaX=5.0, sigmaY=5.0)
    relief = (patch_gray - low) / 255.0

    factor = 1.0 + relief * texture_strength
    factor = np.clip(factor, 0.95, 1.05)

    logo_rgba[..., :3] *= factor[..., None]
    logo_rgba[..., :3] = np.clip(logo_rgba[..., :3], 0, 255)

    return Image.fromarray(logo_rgba.astype(np.uint8), mode="RGBA")

def _render_logo_ceramic(
    logo: Image.Image,
    patch: Image.Image,
    *,
    mask_map: Image.Image | None,
    print_mask: Image.Image | None,
    occlusion_mask: Image.Image | None,
) -> Image.Image:
    logo = _cylindrical_warp_logo(
        logo,
        strength_x=0.48,
        strength_y=0.12,
    )
    logo = _apply_mask_map(logo, mask_map)
    logo = _apply_print_area_mask(logo, print_mask)
    logo = _apply_occlusion_mask(logo, occlusion_mask)
    logo = _apply_ceramic_texture_relief(
        logo,
        patch,
        texture_strength=0.035,
    )
    logo = _reduce_logo_saturation(logo, factor=0.92)

    logo = _soften_print_alpha(
        logo,
        blur_radius=0.12,
        opacity=0.975,
        edge_noise_strength=0.006,
    )

    logo = _apply_ceramic_shading(
        logo,
        patch,
        edge_darkening=0.20,
        local_lighting_strength=0.12,
    )

    return logo


def composite_logo_on_template(
    *,
    template_path: str,
    logo_bytes: bytes,
    logo_filename: str,
    zone: PrintZone,
    x: float,
    y: float,
    scale: float,
    rotation_deg: float,
    mirrored: bool,
    output_size: tuple[int, int],
    variant_maps: dict[str, Image.Image] | None = None,
    material: MaterialType = "fabric",
    supersample_factor: int = 2,
) -> bytes:
    template = _load_template(template_path, output_size=output_size)
    logo = _load_logo(logo_bytes, logo_filename=logo_filename)

    rotation_deg = clamp(rotation_deg, zone.rotation_min_deg, zone.rotation_max_deg)
    scale = clamp(scale, zone.scale_min, zone.scale_max)

    logo = apply_mirror(logo, mirrored=mirrored)
    logo = apply_scale(logo, scale=scale)
    logo = apply_rotation(logo, rotation_deg=rotation_deg)

    final_logo_size = logo.size

    if supersample_factor > 1:
        logo = _supersample_logo(logo, factor=supersample_factor)

    paste_x = int(zone.x + x)
    paste_y = int(zone.y + y)

    paste_x = int(clamp(paste_x, -final_logo_size[0] + 1, output_size[0] - 1))
    paste_y = int(clamp(paste_y, -final_logo_size[1] + 1, output_size[1] - 1))

    patch = _template_patch(template, paste_x, paste_y, final_logo_size[0], final_logo_size[1]).convert("RGBA")

    if supersample_factor > 1:
        patch_work = patch.resize(logo.size, resample=Image.Resampling.LANCZOS)
    else:
        patch_work = patch

    displacement_map: Image.Image | None = None
    mask_map: Image.Image | None = None
    print_mask: Image.Image | None = None
    occlusion_mask: Image.Image | None = None

    if variant_maps:
        displacement_map = _load_map(
            variant_maps.get("displacement"),
            logo_size=logo.size,
            template_size=template.size,
            paste_x=paste_x,
            paste_y=paste_y,
            fill=128,
        )
        mask_map = _load_map(
            variant_maps.get("mask"),
            logo_size=logo.size,
            template_size=template.size,
            paste_x=paste_x,
            paste_y=paste_y,
            fill=255,
        )
        print_mask = _load_map(
            variant_maps.get("print_mask"),
            logo_size=logo.size,
            template_size=template.size,
            paste_x=paste_x,
            paste_y=paste_y,
            fill=0,
        )
        occlusion_mask = _load_map(
            variant_maps.get("occlusion_mask"),
            logo_size=logo.size,
            template_size=template.size,
            paste_x=paste_x,
            paste_y=paste_y,
            fill=255,
        )

    if material == "fabric":
        logo = _render_logo_fabric(
            logo,
            patch_work,
            displacement_map=displacement_map,
            mask_map=mask_map,
            print_mask=print_mask,
            occlusion_mask=occlusion_mask,
        )
        if supersample_factor > 1:
            logo = _downsample_logo(logo, final_logo_size)

        blended_patch = _blend_print_into_patch_fabric(
            patch,
            logo,
            print_strength=0.96,
        )

    elif material == "ceramic":
        logo = _render_logo_ceramic(
            logo,
            patch_work,
            mask_map=mask_map,
            print_mask=print_mask,
            occlusion_mask=occlusion_mask,
        )
        if supersample_factor > 1:
            logo = _downsample_logo(logo, final_logo_size)

        blended_patch = _blend_print_into_patch_ceramic(
            patch,
            logo,
            print_strength=0.99,
        )

    else:
        raise ValueError(f"Unsupported material: {material}")

    _composite_patch(template, blended_patch, paste_x, paste_y)

    out = BytesIO()
    template.save(out, format="PNG")
    return out.getvalue()