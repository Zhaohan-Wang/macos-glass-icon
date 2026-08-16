"""Apple continuous-corner squircle helpers.

Corner geometry follows Liam Rosenfeld's reverse-engineered UIKit continuous
rounded-rect path (G2), not a plain rounded rectangle or superellipse.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# Continuous corner radius = 45% of half-side (= 0.225 * plate side).
DEFAULT_CORNER_PCT = 0.45
# Solid plate fill measured from system icons (~80% of 1024 canvas).
DEFAULT_PLATE_FILL = 0.796875


def _cubic(p0, p1, p2, p3, n: int = 40) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    u = 1.0 - t
    return (u**3) * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + (t**3) * p3


def continuous_rounded_rect_polygon(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    corner_r: float,
    samples_per_curve: int = 40,
) -> np.ndarray:
    """Return a dense polygon approximating Apple's continuous rounded rect."""
    w = x1 - x0
    h = y1 - y0
    r = corner_r

    def tl(u: float, v: float) -> np.ndarray:
        return np.array([x0 + u * r, y0 + v * r], dtype=np.float64)

    def tr(u: float, v: float) -> np.ndarray:
        return np.array([x0 + w - u * r, y0 + v * r], dtype=np.float64)

    def br(u: float, v: float) -> np.ndarray:
        return np.array([x0 + w - u * r, y0 + h - v * r], dtype=np.float64)

    def bl(u: float, v: float) -> np.ndarray:
        return np.array([x0 + u * r, y0 + h - v * r], dtype=np.float64)

    segments: list[np.ndarray] = [tl(1.528665, 0.0), tr(1.528665, 0.0)]
    corner_groups = [
        [
            (tr(1.528665, 0.0), tr(1.08849296, 0.0), tr(0.86840694, 0.0), tr(0.63149379, 0.07491139)),
            (tr(0.63149379, 0.07491139), tr(0.37282383, 0.16905956), tr(0.16905956, 0.37282383), tr(0.07491139, 0.63149379)),
            (tr(0.07491139, 0.63149379), tr(0.0, 0.86840694), tr(0.0, 1.08849296), tr(0.0, 1.52866498)),
        ],
        [
            (br(0.0, 1.528665), br(0.0, 1.08849296), br(0.0, 0.86840694), br(0.07491139, 0.63149379)),
            (br(0.07491139, 0.63149379), br(0.16905956, 0.37282383), br(0.37282383, 0.16905956), br(0.63149379, 0.07491139)),
            (br(0.63149379, 0.07491139), br(0.86840694, 0.0), br(1.08849296, 0.0), br(1.52866498, 0.0)),
        ],
        [
            (bl(1.528665, 0.0), bl(1.08849296, 0.0), bl(0.86840694, 0.0), bl(0.63149379, 0.07491139)),
            (bl(0.63149379, 0.07491139), bl(0.37282383, 0.16905956), bl(0.16905956, 0.37282383), bl(0.07491139, 0.63149379)),
            (bl(0.07491139, 0.63149379), bl(0.0, 0.86840694), bl(0.0, 1.08849296), bl(0.0, 1.52866498)),
        ],
        [
            (tl(0.0, 1.528665), tl(0.0, 1.08849296), tl(0.0, 0.86840694), tl(0.07491139, 0.63149379)),
            (tl(0.07491139, 0.63149379), tl(0.16905956, 0.37282383), tl(0.37282383, 0.16905956), tl(0.63149379, 0.07491139)),
            (tl(0.63149379, 0.07491139), tl(0.86840694, 0.0), tl(1.08849296, 0.0), tl(1.52866498, 0.0)),
        ],
    ]
    anchors = [None, br(0.0, 1.528665), bl(1.528665, 0.0), tl(0.0, 1.528665)]
    for index, group in enumerate(corner_groups):
        if anchors[index] is not None:
            segments.append(anchors[index])
        for trip in group:
            segments.extend(_cubic(*trip, samples_per_curve)[1:])
    return np.asarray(segments, dtype=np.float64)


def rasterize_plate_mask(
    size: int,
    *,
    plate_fill: float = DEFAULT_PLATE_FILL,
    corner_pct: float = DEFAULT_CORNER_PCT,
    supersample: int = 3,
    blur: float = 0.45,
) -> np.ndarray:
    """Return a float coverage mask in [0, 1] for a Dock-scaled Apple plate."""
    hi = size * supersample
    plate = plate_fill * hi
    margin = (hi - plate) / 2.0
    radius = corner_pct * (plate / 2.0)
    polygon = continuous_rounded_rect_polygon(
        margin,
        margin,
        margin + plate,
        margin + plate,
        radius,
    )
    image = Image.new("L", (hi, hi), 0)
    ImageDraw.Draw(image).polygon([tuple(map(float, point)) for point in polygon], fill=255)
    if blur > 0:
        image = image.filter(ImageFilter.GaussianBlur(radius=blur))
    coverage = np.asarray(image, dtype=np.float32) / 255.0
    if supersample != 1:
        coverage = np.asarray(
            Image.fromarray((coverage * 255.0 + 0.5).astype(np.uint8), "L").resize(
                (size, size),
                Image.Resampling.LANCZOS,
            ),
            dtype=np.float32,
        ) / 255.0
    return coverage
