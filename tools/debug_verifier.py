"""Debug the verifier itself to distinguish real errors from comparison artifacts."""
from __future__ import annotations

import numpy as np
from pathlib import Path
import json

from tools.verify_craft import parse_craft, _parse_vector as parse_vec


def analyze_reference_craft():
    """Analyze the reference craft to understand its actual structure."""
    
    ref_path = Path('TetrahedronPERFECT.craft')
    if not ref_path.exists():
        print(f"Error: {ref_path} not found")
        return
    
    ref = parse_craft(ref_path)
    parts = [n for n in ref.root.children if n.name == 'PART']
    
    print("=== REFERENCE CRAFT ANALYSIS ===")
    print(f"Total parts: {len(parts)}")
    print()
    
    panel_parts = []
    root_parts = []
    
    for i, part in enumerate(parts):
        part_name = part.kv.get('part', [None])[0]
        
        if part_name and part_name.startswith('BD.PanelArmorIsoTri_'):
            panel_parts.append((i, part))
        elif part_name and 'strut' in part_name.lower():
            root_parts.append((i, part))
    
    print(f"Panel parts: {len(panel_parts)}")
    print(f"Root parts: {len(root_parts)}")
    print()
    
    # Analyze panels
    for i, (part_idx, part) in enumerate(panel_parts):
        part_name = part.kv.get('part', [None])[0]
        pos = parse_vec(part.kv.get('pos', [None])[0])
        rot = parse_vec(part.kv.get('rot', [None])[0])
        attRot = parse_vec(part.kv.get('attRot', [None])[0]) 
        attRot0 = parse_vec(part.kv.get('attRot0', [None])[0])
        
        print(f"PANEL {i} ({part_name}):")
        print(f"  pos = {pos}")
        print(f"  rot = {rot}")
        print(f"  attRot = {attRot}")
        print(f"  attRot0 = {attRot0}")
        
        # Find BDAdjustableArmor module
        armor_modules = [m for m in part.children if m.name == 'MODULE' and 
                        m.kv.get('name', [None])[0] == 'BDAdjustableArmor']
        if armor_modules:
            mod = armor_modules[0]
            length = mod.kv.get('Length', [None])[0]
            width = mod.kv.get('Width', [None])[0] 
            scalene_width = mod.kv.get('scaleneWidth', [None])[0]
            scalene_tri = mod.kv.get('scaleneTri', [None])[0]
            print(f"  Length = {length}")
            print(f"  Width = {width}")
            print(f"  scaleneWidth = {scalene_width}")
            print(f"  scaleneTri = {scalene_tri}")
        
        # Check symmetry
        sym_parts = part.kv.get('sym', [])
        print(f"  sym count = {len(sym_parts)}")
        print()


def compare_identity_vs_reference():
    """Compare a simple identity craft vs the reference to isolate verifier issues."""
    
    # Create a simple test craft that should be "close" to reference
    from core.tri_to_panel import panel_from_triangle
    from core.craft_writer import write_craft
    
    # Use the exact same tetrahedron as reference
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
    
    # Identity transform config
    identity_config = {
        "S": [[1,0,0], [0,1,0], [0,0,1]],
        "Q_post": [0,0,0,1],
        "dim_scale": {"length": 1.0, "width": 1.0, "scaleneWidth": 1.0},
        "root_offset": [0,0,10],
        "attRot": [0,0,0,1],
        "attRot0": [0,0,0,1]
    }
    
    config_path = Path('tools/panel_frame.json')
    config_path.write_text(json.dumps(identity_config, indent=2))
    
    # Generate with no centering, no mapping
    test_path = Path('output/IDENTITY_TEST.craft')
    write_craft(panels, test_path, apply_centering=False, apply_mapping=False)
    print(f"Generated {test_path}")
    
    # Now run verifier and see what the "baseline" differences are
    print("\n=== IDENTITY TEST VERIFICATION ===")
    import subprocess
    
    cmd = [
        'source', '.venv/bin/activate', '&&', 
        'PYTHONPATH=/Users/benjaminroyston/KSPSlopForge', 
        '.venv/bin/python', 'tools/verify_craft.py',
        '--expected', 'TetrahedronPERFECT.craft',
        '--actual', str(test_path),
        '--ignore-ids', '--align-by-type', '--match-by-pos',
        '--ignore-sym-count', '--ignore-attrots',
        '--pos-tol', '1.0',  # Very loose tolerance
        '--rot-deg-tol', '180',  # Very loose tolerance
        '--size-tol', '1.0'
    ]
    
    try:
        result = subprocess.run(' '.join(cmd), shell=True, capture_output=True, text=True)
        print("STDOUT:")
        print(result.stdout)
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
    except Exception as e:
        print(f"Error running verifier: {e}")


def check_quaternion_conventions():
    """Check if we're using the right quaternion conventions."""
    
    print("=== QUATERNION CONVENTION CHECK ===")
    
    # Identity rotation should be (0,0,0,1) in xyzw format
    identity_xyzw = (0.0, 0.0, 0.0, 1.0)
    
    # 90° rotation about Z-axis
    angle = np.pi / 2
    axis = np.array([0, 0, 1])
    sin_half = np.sin(angle / 2)
    cos_half = np.cos(angle / 2)
    quat_z90_xyzw = (axis[0] * sin_half, axis[1] * sin_half, axis[2] * sin_half, cos_half)
    
    print(f"Identity quaternion (xyzw): {identity_xyzw}")
    print(f"90° Z rotation (xyzw): {quat_z90_xyzw}")
    
    # Convert to rotation matrix
    def quat_to_matrix(q_xyzw):
        x, y, z, w = q_xyzw
        return np.array([
            [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
            [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
            [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]
        ])
    
    identity_matrix = quat_to_matrix(identity_xyzw)
    z90_matrix = quat_to_matrix(quat_z90_xyzw)
    
    print(f"Identity matrix:\n{identity_matrix}")
    print(f"90° Z rotation matrix:\n{z90_matrix}")
    
    # Test: rotating [1,0,0] by 90° about Z should give [0,1,0]
    test_vector = np.array([1, 0, 0])
    rotated = z90_matrix @ test_vector
    expected = np.array([0, 1, 0])
    
    print(f"Test: {test_vector} rotated 90° about Z = {rotated}")
    print(f"Expected: {expected}")
    print(f"Match: {np.allclose(rotated, expected, atol=1e-6)}")


def main():
    """Run all debugging checks."""
    
    print("=== VERIFIER DEBUG SESSION ===\n")
    
    # 1. Analyze reference craft structure
    analyze_reference_craft()
    
    # 2. Check quaternion conventions
    check_quaternion_conventions()
    
    # 3. Compare identity case vs reference
    compare_identity_vs_reference()


if __name__ == '__main__':
    main()