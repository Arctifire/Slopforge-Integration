"""Test dimension scaling to match reference craft."""
from __future__ import annotations

import numpy as np
from pathlib import Path
import json

from core.tri_to_panel import panel_from_triangle
from core.craft_writer import write_craft


def main():
    """Test with proper dimension scaling to match reference."""
    
    # Create the exact same tetrahedron
    side = 1.0
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([side, 0.0, 0.0])
    c = np.array([side/2.0, (np.sqrt(3)/2.0)*side, 0.0])
    base_centroid = (a + b + c) / 3.0
    height = np.sqrt(2.0/3.0) * side
    d = base_centroid + np.array([0.0, 0.0, height])
    tetra_centroid = (a + b + c + d) / 4.0
    
    faces = [(a, b, c), (a, c, d), (c, b, d), (b, a, d)]
    panels = [panel_from_triangle(tri[0], tri[1], tri[2], tetra_centroid) for tri in faces]
    
    print("=== ORIGINAL PANEL DIMENSIONS ===")
    for i, panel in enumerate(panels):
        print(f"Panel {i}: dims={panel.dims}")
    
    # Reference target dimensions (from debug analysis):
    # Most panels: Length=1, Width=1, scaleneWidth=1
    # One panel: Length=0.870000005, Width=1, scaleneWidth=1
    
    print("\n=== SCALING ANALYSIS ===")
    ref_length_normal = 1.0
    ref_length_special = 0.870000005
    ref_width = 1.0
    
    # Check what scaling factors we need
    for i, panel in enumerate(panels):
        length, width, scalene_width = panel.dims
        length_scale = ref_length_normal / length
        width_scale = ref_width / width
        scalene_scale = ref_width / scalene_width
        
        print(f"Panel {i}:")
        print(f"  Current: L={length:.6f}, W={width:.6f}, sW={scalene_width:.6f}")
        print(f"  Target:  L={ref_length_normal:.6f}, W={ref_width:.6f}, sW={ref_width:.6f}")
        print(f"  Scales:  L×{length_scale:.3f}, W×{width_scale:.3f}, sW×{scalene_scale:.3f}")
    
    # Create config with proper scaling
    # From analysis: width scales by ~2.0, height scales by ~1.15
    config = {
        "S": [[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]],  # From find_exact_transform
        "Q_post": [0.0, 0.0, 0.0, 1.0],
        "dim_scale": {
            "length": 1.1547,  # Scale height to match reference  
            "width": 2.0,      # Scale width to match reference
            "scaleneWidth": 2.0  # Scale scaleneWidth to match reference
        },
        "root_offset": [0.0, 10.0, 0.0],
        "attRot": [0.0, 0.0, 0.0, 1.0],
        "attRot0": [0.0, 0.0, 0.0, 1.0]
    }
    
    # Save config
    config_path = Path('tools/panel_frame.json')
    config_path.write_text(json.dumps(config, indent=2))
    print(f"\nUpdated {config_path}")
    
    # Generate test craft
    output_path = Path('output/DIMENSION_TEST.craft')
    write_craft(panels, output_path, apply_centering=False, apply_mapping=True)
    print(f"Generated {output_path}")
    
    print("\n=== EXPECTED SCALED DIMENSIONS ===")
    for i, panel in enumerate(panels):
        length, width, scalene_width = panel.dims
        scaled_length = length * config["dim_scale"]["length"]
        scaled_width = width * config["dim_scale"]["width"]
        scaled_scalene = scalene_width * config["dim_scale"]["scaleneWidth"]
        
        print(f"Panel {i}: L={scaled_length:.6f}, W={scaled_width:.6f}, sW={scaled_scalene:.6f}")


if __name__ == '__main__':
    main()