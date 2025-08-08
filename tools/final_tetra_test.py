"""Final clean tetrahedron test with all fixes applied."""
from __future__ import annotations

import numpy as np
from pathlib import Path
import json

from core.tri_to_panel import panel_from_triangle
from core.craft_writer import write_craft


def regular_tetrahedron(side: float = 1.0):
    """Create regular tetrahedron with consistent vertex ordering."""
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([side, 0.0, 0.0])
    c = np.array([side/2.0, (np.sqrt(3)/2.0)*side, 0.0])
    base_centroid = (a + b + c) / 3.0
    height = np.sqrt(2.0/3.0) * side
    d = base_centroid + np.array([0.0, 0.0, height])
    
    # Faces with consistent winding order
    faces = [
        (a, b, c),  # base (CCW from above)
        (a, c, d),  # side 1
        (c, b, d),  # side 2  
        (b, a, d),  # side 3
    ]
    
    tetra_centroid = (a + b + c + d) / 4.0
    return faces, tetra_centroid


def main():
    """Generate clean tetrahedron with exact positioning."""
    
    # Generate our tetrahedron
    faces, centroid = regular_tetrahedron(side=1.0)
    
    # Convert to panels using our unified function
    panels = []
    for i, (v1, v2, v3) in enumerate(faces):
        panel = panel_from_triangle(v1, v2, v3, centroid)
        panels.append(panel)
        print(f"Panel {i}: center={panel.center}, dims={panel.dims}")
    
    # Create minimal config with the exact transform we found
    config = {
        "S": [
            [-1.0, 0.0, 0.0],
            [ 0.0, 0.0, 1.0],
            [ 0.0,-1.0, 0.0]
        ],
        "Q_post": [0.0, 0.0, 0.0, 1.0],
        "dim_scale": {
            "length": 1.0,  # Start with no scaling
            "width": 1.0,
            "scaleneWidth": 1.0
        },
        "root_offset": [0.0, 10.0, 0.0],
        "attRot": [0.0, 0.0, 0.0, 1.0],
        "attRot0": [0.0, 0.0, 0.0, 1.0]
    }
    
    # Save config
    cfg_path = Path('tools/panel_frame.json')
    cfg_path.write_text(json.dumps(config, indent=2))
    print(f"Updated {cfg_path}")
    
    # Generate craft file
    output_path = Path('output/TETRA_FINAL_TEST.craft')
    write_craft(panels, output_path, apply_centering=False, apply_mapping=True)
    print(f"Generated {output_path}")


if __name__ == '__main__':
    main()