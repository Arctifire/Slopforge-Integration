"""Summary of our current PANEL → SCALENE BD TRIANGLE pipeline."""
from __future__ import annotations

import numpy as np
from pathlib import Path

from core.tri_to_panel import panel_from_triangle
from core.craft_writer import write_craft


def demonstrate_pipeline():
    """Show our complete pipeline: PANELS → SCALENE BD TRIANGLES → CRAFT FILE"""
    
    print("=== PANEL → SCALENE BD TRIANGLE PIPELINE ===")
    print()
    
    # STEP 1: We receive PANELS (triangle definitions)
    print("STEP 1: Input - Triangle Panel Definitions")
    
    # Example: simple triangle panel
    v1 = np.array([0.0, 0.0, 0.0])
    v2 = np.array([1.0, 0.0, 0.0])  
    v3 = np.array([0.0, 1.0, 0.0])
    outward_hint = np.array([0.0, 0.0, -1.0])  # Interior point
    
    print(f"  Triangle vertices: {v1}, {v2}, {v3}")
    print(f"  Outward hint: {outward_hint}")
    print()
    
    # STEP 2: Convert to Panel with proper dimensions
    print("STEP 2: Convert to Panel (with scalene dimensions)")
    panel = panel_from_triangle(v1, v2, v3, outward_hint)
    
    print(f"  Panel kind: {panel.kind} (ALWAYS scalene)")
    print(f"  Panel center: {panel.center}")
    print(f"  Panel dims (L,W,sW): {panel.dims}")
    print(f"  Panel basis:")
    for i, axis in enumerate(['X', 'Y', 'Z']):
        print(f"    {axis}: [{panel.basis[0,i]:6.3f}, {panel.basis[1,i]:6.3f}, {panel.basis[2,i]:6.3f}]")
    print()
    
    # STEP 3: Scale dimensions to BD units
    print("STEP 3: Scale to BD Armory Units")
    dim_scale = {"length": 1.155, "width": 2.0, "scaleneWidth": 2.0}
    
    scaled_length = panel.dims[0] * dim_scale["length"]
    scaled_width = panel.dims[1] * dim_scale["width"]
    scaled_scalene = panel.dims[2] * dim_scale["scaleneWidth"]
    
    print(f"  Original: L={panel.dims[0]:.3f}, W={panel.dims[1]:.3f}, sW={panel.dims[2]:.3f}")
    print(f"  Scaled:   L={scaled_length:.3f}, W={scaled_width:.3f}, sW={scaled_scalene:.3f}")
    print()
    
    # STEP 4: Apply coordinate transform
    print("STEP 4: Apply Coordinate Transform (S matrix + Q_post)")
    S = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])
    transformed_basis = panel.basis @ S
    
    print(f"  Original basis[Z]: [{panel.basis[0,2]:6.3f}, {panel.basis[1,2]:6.3f}, {panel.basis[2,2]:6.3f}]")
    print(f"  Transformed[Z]:   [{transformed_basis[0,2]:6.3f}, {transformed_basis[1,2]:6.3f}, {transformed_basis[2,2]:6.3f}]")
    print()
    
    # STEP 5: Position in world space
    print("STEP 5: Position in World Space")
    root_offset = np.array([0.0, 10.0, 0.0])
    world_position = panel.center + root_offset
    
    print(f"  Panel center: {panel.center}")
    print(f"  Root offset:  {root_offset}")
    print(f"  World pos:    {world_position}")
    print()
    
    # STEP 6: Generate BD.PanelArmorIsoTri with scaleneTri = True
    print("STEP 6: Generate BD Panel Definition")
    print(f"  Part name: BD.PanelArmorIsoTri")
    print(f"  scaleneTri: True (ALWAYS)")
    print(f"  Length: {scaled_length:.3f}")
    print(f"  Width: {scaled_width:.3f}")
    print(f"  scaleneWidth: {scaled_scalene:.3f}")
    print()
    
    # STEP 7: Write to craft file
    print("STEP 7: Write to Craft File")
    
    # Create config for clean test
    import json
    config = {
        "S": S.tolist(),
        "Q_post": [0.0, 0.0, 0.0, 1.0],
        "dim_scale": dim_scale,
        "root_offset": root_offset.tolist(),
        "attRot": [0.0, 0.0, 0.0, 1.0],
        "attRot0": [0.0, 0.0, 0.0, 1.0]
    }
    
    config_path = Path('tools/panel_frame.json')
    config_path.write_text(json.dumps(config, indent=2))
    
    output_path = Path('output/PIPELINE_DEMO.craft')
    write_craft([panel], output_path, apply_centering=False, apply_mapping=True)
    
    print(f"  Generated: {output_path}")
    print(f"  Config: {config_path}")
    print()
    
    print("✅ PIPELINE COMPLETE!")
    print()
    print("SUMMARY:")
    print("  ✅ Input triangle → Panel conversion")
    print("  ✅ Always scalene type (scaleneTri = True)")
    print("  ✅ Proper dimension scaling")
    print("  ✅ Coordinate system transformation")
    print("  ✅ World positioning")
    print("  ✅ BD.PanelArmorIsoTri generation")
    print("  ✅ Craft file output")
    print()
    print("🔧 REMAINING: Fine-tune position/rotation alignment for pixel-perfect match")


if __name__ == '__main__':
    demonstrate_pipeline()