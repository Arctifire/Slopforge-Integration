#!/usr/bin/env python3
"""
SlopForge - OBJ/STL to KSP craft converter

Each mesh in the file becomes one BD Mesh Armor part.

Usage:
    python slopforge.py -i input.obj -o output.craft
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from core.config import SlopForgeConfig
from core.craft_writer import write_craft
from core.mesh_processor import (
    MAX_VERTS_PER_PART,
    ProcessingOptions,
    process_mesh_to_panels,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SlopForge - Convert OBJ/STL files to KSP craft files. Each mesh in the "
        "file becomes one BD Mesh Armor part, or several if it has over "
        f"{MAX_VERTS_PER_PART} vertices.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python slopforge.py -i gorshkov.obj -o my_gorshkov.craft
  python slopforge.py -i tank.obj --scale 2.0 -o big_tank.craft
  python slopforge.py -i ship.obj --armor-thickness 50 -o armored_ship.craft
        """,
    )
    parser.add_argument("-i", "--input", required=True, help="Input OBJ or STL file")
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output craft file name (saved in the output/ directory)",
    )
    parser.add_argument(
        "--scale", type=float, help="Scale factor for the whole model (default: 1.0)"
    )
    parser.add_argument(
        "--armor-thickness", type=float, help="Armor thickness in mm (default: 25)"
    )
    parser.add_argument(
        "-s",
        "--size",
        type=float,
        help="Drop faces of this area (m2) or smaller. Leaves holes (default: 0, keep all)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        config = SlopForgeConfig.from_file("slopforge_config.json")
        config.merge_from_args(args)
        output_path = Path("output") / args.output

        print(f"SlopForge - Converting '{args.input}' to KSP craft...")
        result = process_mesh_to_panels(
            args.input,
            ProcessingOptions(
                scale_factor=config.scale_factor,
                area_threshold=config.min_triangle_area,
            ),
        )
        write_craft(
            result.panels,
            output_path,
            armor_thickness_mm=config.armor_thickness_mm,
            root_offset=config.root_offset,
        )
    except Exception as e:
        print(f"Error during conversion: {e}")
        sys.exit(1)

    total = sum(len(p.vertices) for p in result.panels)
    print(f"\nCraft saved: {output_path}")
    print(f"{len(result.panels)} mesh armor part(s), {total} vertices in total")
    print("Made by BritishAmerican and with lots of love and lots of slop. <3")


if __name__ == "__main__":
    main()
