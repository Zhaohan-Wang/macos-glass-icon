"""Edge-only directional rim lighting for dark Apple-style plates."""

from __future__ import annotations

import numpy as np
import cv2


def _angle_lobe(angle: np.ndarray, center: float, width: float) -> np.ndarray:
    delta = np.arctan2(np.sin(angle - center), np.cos(angle - center))
    return np.exp(-(delta * delta) / (2.0 * width * width))


def _gauss(distance: np.ndarray, center: float, sigma: float) -> np.ndarray:
    return np.exp(-((distance - center) ** 2) / (2.0 * sigma * sigma))


def bake_rim_light(
    rgb: np.ndarray,
    coverage: np.ndarray,
    *,
    strength: float = 1.0,
) -> np.ndarray:
    """Add UL cold key + BR weak bounce on the plate edge only.

    Matches the final Agent Quota Control look: no full white perimeter stroke,
    no face wash, brightness concentrated on the upper-left rim.
    """
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("rgb must be HxWx3 float array")
    if coverage.shape != rgb.shape[:2]:
        raise ValueError("coverage must match rgb spatial size")

    binary = (coverage > 0.5).astype(np.uint8) * 255
    distance = cv2.distanceTransform(binary, cv2.DIST_L2, 5).astype(np.float32)

    height, width = coverage.shape
    yy, xx = np.mgrid[0:height, 0:width]
    angle = np.arctan2(yy - (height - 1) / 2.0, xx - (width - 1) / 2.0)

    # Upper-left / top key (cool), lower-right bounce (weak purple).
    key = np.clip(
        0.95 * _angle_lobe(angle, -2.30, 0.58) + 0.42 * _angle_lobe(angle, -1.50, 0.55),
        0.0,
        1.0,
    )
    bounce = 0.42 * _angle_lobe(angle, 0.82, 0.44)

    crest = _gauss(distance, 4.0, 3.2)
    bevel = _gauss(distance, 11.0, 6.5)
    solid = coverage > 0.92

    light = (0.58 * crest + 0.28 * bevel) * key * solid * strength
    bounce_light = (0.30 * crest + 0.13 * bevel) * bounce * solid * strength
    face = np.clip(1.0 - distance / 46.0, 0.0, 1.0) * 0.055 * key * solid * strength

    out = np.clip(rgb + light[..., None] * (1.0 - rgb) * np.array([0.72, 0.78, 0.92]), 0.0, 1.0)
    out = np.clip(out + bounce_light[..., None] * (1.0 - out) * np.array([0.24, 0.17, 0.48]), 0.0, 1.0)
    out = np.clip(out + face[..., None] * np.array([0.20, 0.24, 0.34]), 0.0, 1.0)
    return out
