from __future__ import annotations

import argparse
from pathlib import Path

from core.mesh_processor import process_mesh_to_panels, ProcessingOptions
from core.craft_writer import write_craft


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="SlopForge CLI")
    p.add_argument("--input", required=True, help="Path to OBJ/STL")
    p.add_argument("--output", required=True, help="Output .craft path")
    p.add_argument("--target-parts", type=int, default=100, help="Part budget")
    p.add_argument("--armor-type", default="Hull Steel")
    p.add_argument("--armor-thickness", type=float, default=25.0)
    return p.parse_args()


def main() -> None:
    args = parse_args()

    # Use the new core mesh processor
    options = ProcessingOptions(
        target_parts=args.target_parts,
        verbose=True
    )
    
    result = process_mesh_to_panels(args.input, options)
    
    print(f"Generated {result.stats['total_panels']} total panels")
    print(f"Panel types: {result.stats['square_count']} square, {result.stats['isosceles_count']} isosceles, {result.stats['scalene_count']} scalene")

    write_craft(result.panels, args.output, armor_thickness_mm=args.armor_thickness, armor_type=args.armor_type)
    print(f"Wrote craft: {args.output}")


if __name__ == "__main__":
    main()