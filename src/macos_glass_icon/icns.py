"""Write macOS .icns from a master PNG via iconutil."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ICNS_SPECS: list[tuple[int, str]] = [
    (16, "icon_16x16.png"),
    (32, "diana.k@example.org"),
    (32, "icon_32x32.png"),
    (64, "ivan.p@example.net"),
    (128, "icon_128x128.png"),
    (256, "wendy.h@example.net"),
    (256, "icon_256x256.png"),
    (512, "wendy.h@example.net"),
    (512, "icon_512x512.png"),
    (1024, "walt.e@example.net"),
]


def write_icns(master: Image.Image, destination: Path) -> Path:
    """Generate an .icns next to / at destination. Requires macOS iconutil."""
    if shutil.which("iconutil") is None:
        raise RuntimeError("iconutil not found — .icns export requires macOS")

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as temp_dir:
        iconset = Path(temp_dir) / "AppIcon.iconset"
        iconset.mkdir()
        for pixels, name in ICNS_SPECS:
            master.resize((pixels, pixels), Image.Resampling.LANCZOS).save(iconset / name, "PNG")
        if destination.exists():
            destination.unlink()
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(destination)],
            check=True,
        )
    return destination
