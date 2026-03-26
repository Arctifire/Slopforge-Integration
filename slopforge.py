#!/usr/bin/env python3
"""
SlopForge - Simple OBJ to KSP Craft Converter

Usage:
    python slopforge.py -i input.obj -s 0.1 -o output.craft

    -i  --input     Input OBJ file path
    -s  --size      Minimum triangle area (smaller triangles are culled)
    -o  --output    Output craft file name

Examples:
    python slopforge.py -i gorshkov.obj -s 0.1 -o my_gorshkov.craft
    python slopforge.py -i tank.obj -s 0.05 -o armored_tank.craft
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from core.mesh_processor import process_mesh_to_panels, ProcessingOptions
from core.craft_writer import write_craft
from core.config import SlopForgeConfig


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SlopForge - Convert OBJ meshes to KSP craft files using BD Armory panels",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python slopforge.py -i gorshkov.obj -s 0.1 -o my_gorshkov.craft
  python slopforge.py -i tank.obj -s 0.05 --scale 2.0 -o big_tank.craft
  python slopforge.py -i ship.obj -s 0.01 --scale 0.5 -o small_ship.craft
        """,
    )

    parser.add_argument("-i", "--input", required=True, help="Input OBJ file path")

    parser.add_argument(
        "-s",
        "--size",
        type=float,
        default=0.1,
        help="Minimum triangle area (default: 0.1). Smaller triangles are culled to reduce part count.",
    )

    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output craft file name (will be saved in output/ directory)",
    )

    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Scale factor for the entire model (default: 1.0). Higher values = larger craft.",
    )

    # Optional advanced parameters (hidden from main help but available)
    parser.add_argument("--armor-type", default="Hull Steel", help=argparse.SUPPRESS)

    parser.add_argument(
        "--armor-thickness", type=float, default=25.0, help=argparse.SUPPRESS
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Load configuration
    config = SlopForgeConfig.from_file("tools/panel_frame.json")
    config.merge_from_args(args)

    # Validate input file exists
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file '{args.input}' not found")
        sys.exit(1)

    if input_path.suffix.lower() not in [".obj", ".stl"]:
        print(f"Warning: '{args.input}' doesn't appear to be an OBJ or STL file")

    # Ensure output directory exists
    output_path = Path("output") / args.output
    output_path.parent.mkdir(exist_ok=True)

    print(f"SlopForge - Converting '{args.input}' to KSP craft...")
    print(f"Minimum triangle area: {config.min_triangle_area}")
    print(f"Scale factor: {config.scale_factor}")
    print(f"Armor: {config.armor_type} ({config.armor_thickness_mm}mm)")
    print(f"Output: {output_path}")
    print()

    # Configure processing options with the user-specified area threshold
    options = ProcessingOptions(
        target_parts=10000,  # High limit, let area filtering control detail
        verbose=True,
        area_threshold=config.min_triangle_area,
    )

    try:
        # Process the mesh
        result = process_mesh_to_panels(str(input_path), options)

        # Display results
        print()
        print(f"Generated {result.stats['total_panels']} total panels")
        print(
            f"Panel types: "
            f"{result.stats['isosceles_count']} isosceles, "
            f"{result.stats['scalene_count']} scalene"
        )
        print(f"Filtered {result.stats['filtered_triangles']} small triangles")

        # Create temporary config with user's scale factor if different from default
        if config.scale_factor != 1.0:
            # Load base config
            base_config_path = Path("tools/panel_frame.json")
            if base_config_path.exists():
                with open(base_config_path, "r") as f:
                    base_config = json.load(f)
            else:
                base_config = {}

            # Update scale factor
            if "dim_scale" not in base_config:
                base_config["dim_scale"] = {}
            base_config["dim_scale"]["scale_factor"] = config.scale_factor

            # Write temporary config
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False
            ) as temp_config:
                json.dump(base_config, temp_config, indent=2)
                temp_config_path = temp_config.name

            try:
                write_craft(
                    result.panels,
                    str(output_path),
                    armor_thickness_mm=config.armor_thickness_mm,
                    armor_type=config.armor_type,
                    apply_centering=config.apply_centering,
                    apply_mapping=config.apply_mapping,
                    apply_ksp_fix=config.apply_ksp_fix,
                    mapping_config_path=temp_config_path,
                )
            finally:
                # Clean up temporary file
                Path(temp_config_path).unlink(missing_ok=True)
        else:
            # Use default config
            write_craft(
                result.panels,
                str(output_path),
                armor_thickness_mm=config.armor_thickness_mm,
                armor_type=config.armor_type,
                apply_centering=config.apply_centering,
                apply_mapping=config.apply_mapping,
                apply_ksp_fix=config.apply_ksp_fix,
            )

        print(f"\nCraft saved: {output_path}")
        print("Made by BritishAmerican and with lots of love and lots of slop. <3")

    except Exception as e:
        print(f"Error during conversion: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
