"""CLI for macos-glass-icon."""

from __future__ import annotations

import argparse
from pathlib import Path

from .bake import bake_to_files
from .squircle import DEFAULT_CORNER_PCT, DEFAULT_PLATE_FILL


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="macos-glass-icon",
        description=(
            "Turn a 1:1 artwork into a macOS Dock-ready Apple-glass squircle icon "
            "(continuous corners, edge-only rim light, optional .icns)."
        ),
    )
    parser.add_argument("input", type=Path, help="Square source image (PNG/JPEG/WebP)")
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path("out"),
        help="Directory for app-icon.png / app-icon.icns (default: ./out)",
    )
    parser.add_argument(
        "--basename",
        default="app-icon",
        help="Output file basename without extension (default: app-icon)",
    )
    parser.add_argument(
        "--no-icns",
        action="store_true",
        help="Skip .icns generation (useful off macOS)",
    )
    parser.add_argument(
        "--art-scale",
        type=float,
        default=0.84,
        help="Shrink artwork inside the plate before masking (default: 0.84)",
    )
    parser.add_argument(
        "--plate-fill",
        type=float,
        default=DEFAULT_PLATE_FILL,
        help=f"Opaque plate size vs canvas (default: {DEFAULT_PLATE_FILL})",
    )
    parser.add_argument(
        "--corner-pct",
        type=float,
        default=DEFAULT_CORNER_PCT,
        help=f"Continuous corner radius as fraction of half-side (default: {DEFAULT_CORNER_PCT})",
    )
    parser.add_argument(
        "--rim-strength",
        type=float,
        default=1.0,
        help="Directional rim light strength (default: 1.0)",
    )
    parser.add_argument(
        "--no-shadow",
        action="store_true",
        help="Disable soft drop shadow outside the plate",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=1024,
        help="Master PNG size in pixels (default: 1024)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.input.exists():
        raise SystemExit(f"input not found: {args.input}")

    paths = bake_to_files(
        args.input,
        args.output_dir,
        basename=args.basename,
        write_icns_file=not args.no_icns,
        size=args.size,
        art_scale=args.art_scale,
        plate_fill=args.plate_fill,
        corner_pct=args.corner_pct,
        rim_strength=args.rim_strength,
        shadow=not args.no_shadow,
    )
    for kind, path in paths.items():
        print(f"{kind}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
