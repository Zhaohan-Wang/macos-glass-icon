"""Compose a Dock-ready Apple-glass icon from square artwork."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from .icns import write_icns
from .rim import bake_rim_light
from .squircle import DEFAULT_CORNER_PCT, DEFAULT_PLATE_FILL, rasterize_plate_mask


def _as_square_rgba(image: Image.Image, size: int) -> Image.Image:
    rgba = image.convert("RGBA")
    width, height = rgba.size
    side = max(width, height)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(rgba, ((side - width) // 2, (side - height) // 2))
    if side != size:
        canvas = canvas.resize((size, size), Image.Resampling.LANCZOS)
    return canvas


def _place_art(
    source: Image.Image,
    size: int,
    *,
    art_scale: float,
    plate_fill: float,
) -> np.ndarray:
    """Center-scale artwork inside the plate, extending edges to avoid crop seams."""
    if not 0.4 <= art_scale <= 1.0:
        raise ValueError("art_scale must be between 0.4 and 1.0")

    plate_side = int(round(size * plate_fill * art_scale))
    plate_side = max(32, min(size, plate_side))
    offset = (size - plate_side) // 2
    scaled = np.asarray(
        source.resize((plate_side, plate_side), Image.Resampling.LANCZOS),
        dtype=np.uint8,
    )
    top = offset
    bottom = size - plate_side - offset
    left = offset
    right = size - plate_side - offset
    extended = cv2.copyMakeBorder(
        scaled,
        top,
        bottom,
        left,
        right,
        cv2.BORDER_REPLICATE,
    )
    if extended.shape[0] != size or extended.shape[1] != size:
        extended = np.asarray(
            Image.fromarray(extended, "RGBA").resize((size, size), Image.Resampling.LANCZOS),
            dtype=np.uint8,
        )
    return extended.astype(np.float32) / 255.0


def _composite_on_plate(art: np.ndarray, coverage: np.ndarray) -> np.ndarray:
    plate_color = np.array([0.075, 0.075, 0.095], dtype=np.float32)
    rgb = art[..., :3] * art[..., 3:4] + plate_color * (1.0 - art[..., 3:4])
    return rgb


def _soft_shadow(rgba: Image.Image) -> Image.Image:
    array = np.asarray(rgba, dtype=np.float32)
    alpha = array[..., 3] / 255.0
    shadow = np.asarray(
        Image.fromarray((alpha * 255.0).astype(np.uint8), "L").filter(
            ImageFilter.GaussianBlur(8)
        ),
        dtype=np.float32,
    ) / 255.0
    shifted = np.zeros_like(shadow)
    shifted[4:, :] = shadow[:-4, :]
    shifted *= np.clip(1.0 - alpha, 0.0, 1.0)

    out_alpha = np.clip(alpha + shifted * 0.22, 0.0, 1.0)
    rgb = (array[..., :3] / 255.0) * alpha[..., None]
    rgb = np.divide(
        rgb,
        np.maximum(out_alpha[..., None], 1e-6),
        out=np.zeros_like(rgb),
        where=out_alpha[..., None] > 1e-6,
    )
    return Image.fromarray(
        (np.dstack([np.clip(rgb, 0.0, 1.0), out_alpha]) * 255.0 + 0.5).astype(np.uint8),
        "RGBA",
    )


def bake_icon(
    source: str | Path | Image.Image,
    *,
    size: int = 1024,
    art_scale: float = 0.84,
    plate_fill: float = DEFAULT_PLATE_FILL,
    corner_pct: float = DEFAULT_CORNER_PCT,
    rim_strength: float = 1.0,
    shadow: bool = True,
) -> Image.Image:
    """Bake square artwork into an Apple-glass macOS app icon."""
    if isinstance(source, (str, Path)):
        image = Image.open(source)
    else:
        image = source

    square = _as_square_rgba(image, size)
    art = _place_art(square, size, art_scale=art_scale, plate_fill=plate_fill)
    coverage = rasterize_plate_mask(
        size,
        plate_fill=plate_fill,
        corner_pct=corner_pct,
        supersample=3,
    )
    rgb = _composite_on_plate(art, coverage)
    rgb = bake_rim_light(rgb, coverage, strength=rim_strength)
    rgba = Image.fromarray(
        (np.dstack([rgb, coverage]) * 255.0 + 0.5).astype(np.uint8),
        "RGBA",
    )
    if shadow:
        rgba = _soft_shadow(rgba)
    return rgba


def bake_to_files(
    source: str | Path | Image.Image,
    output_dir: str | Path,
    *,
    basename: str = "app-icon",
    write_icns_file: bool = True,
    **kwargs,
) -> dict[str, Path]:
    """Write PNG (+ optional ICNS) into output_dir."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    icon = bake_icon(source, **kwargs)

    png_path = output_dir / f"{basename}.png"
    icon.save(png_path, "PNG", optimize=True)
    paths: dict[str, Path] = {"png": png_path}

    if write_icns_file:
        icns_path = output_dir / f"{basename}.icns"
        write_icns(icon, icns_path)
        paths["icns"] = icns_path
    return paths
