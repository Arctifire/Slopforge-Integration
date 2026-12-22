"""SlopForge core: convert 3D models to KSP craft made of BD Mesh Armor parts."""

from __future__ import annotations

from .craft_writer import write_craft
from .mesh_processor import (
    MAX_VERTS_PER_PART,
    MeshPanel,
    ProcessingOptions,
    ProcessingResult,
    process_mesh_to_panels,
)


def convert_mesh_to_craft(
    input_path: str,
    output_path: str,
    scale_factor: float = 1.0,
    armor_thickness_mm: float = 25.0,
    area_threshold: float = 0.0,
    verbose: bool = True,
) -> ProcessingResult:
    """Convert an OBJ/STL to a .craft file with one BD Mesh Armor part per mesh."""
    options = ProcessingOptions(
        scale_factor=scale_factor, area_threshold=area_threshold, verbose=verbose
    )
    result = process_mesh_to_panels(input_path, options)
    write_craft(result.panels, output_path, armor_thickness_mm=armor_thickness_mm)
    return result


__all__ = [
    "convert_mesh_to_craft",
    "process_mesh_to_panels",
    "write_craft",
    "MAX_VERTS_PER_PART",
    "MeshPanel",
    "ProcessingOptions",
    "ProcessingResult",
]
