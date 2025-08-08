"""Debug script to analyze our triangle bases vs reference KSP panel rotations."""
from __future__ import annotations

import numpy as np
from pathlib import Path

from core.tri_to_panel import panel_from_triangle
from tools.verify_craft import parse_craft, _parse_vector as parse_vec


def regular_tetrahedron(side: float = 1.0):
    """Create regular tetrahedron - exact same as gen_tetra.py"""
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([side, 0.0, 0.0])
    c = np.array([side/2.0, (np.sqrt(3)/2.0)*side, 0.0])
    base_centroid = (a + b + c) / 3.0
    height = np.sqrt(2.0/3.0) * side
    d = base_centroid + np.array([0.0, 0.0, height])
    faces = [
        (a, b, c),  # base
        (a, c, d),
        (c, b, d),
        (b, a, d),
    ]
    tetra_centroid = (a + b + c + d) / 4.0
    return faces, tetra_centroid


def basis_to_euler_degrees(basis: np.ndarray) -> tuple:
    """Convert rotation matrix to Euler angles for easier interpretation."""
    # Extract Euler angles (Z-Y-X order)
    sy = np.sqrt(basis[0, 0]**2 + basis[1, 0]**2)
    singular = sy < 1e-6
    
    if not singular:
        x = np.arctan2(basis[2, 1], basis[2, 2])
        y = np.arctan2(-basis[2, 0], sy)
        z = np.arctan2(basis[1, 0], basis[0, 0])
    else:
        x = np.arctan2(-basis[1, 2], basis[1, 1])
        y = np.arctan2(-basis[2, 0], sy)
        z = 0
    
    return (np.degrees(x), np.degrees(y), np.degrees(z))


def quat_to_basis(q_xyzw):
    """Convert quaternion (x,y,z,w) to rotation matrix."""
    x, y, z, w = q_xyzw
    
    # Normalize
    norm = np.sqrt(x*x + y*y + z*z + w*w)
    if norm > 0:
        x, y, z, w = x/norm, y/norm, z/norm, w/norm
    
    # Convert to rotation matrix
    R = np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)],
        [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]
    ])
    
    return R


def main():
    """Debug our triangle bases vs reference."""
    
    # Load reference
    ref_path = Path('TetrahedronPERFECT.craft')
    ref = parse_craft(ref_path)
    parts = [n for n in ref.root.children if n.name == 'PART']
    
    ref_data = []
    for p in parts:
        part_name = p.kv.get('part', [None])[0]
        if part_name and part_name.startswith('BD.PanelArmorIsoTri_'):
            q = parse_vec(p.kv.get('rot', [None])[0])
            pos = parse_vec(p.kv.get('pos', [None])[0])
            
            if q and pos and len(q) == 4 and len(pos) == 3:
                ref_basis = quat_to_basis(q)
                ref_euler = basis_to_euler_degrees(ref_basis)
                ref_data.append({
                    'pos': pos,
                    'quat': q,
                    'basis': ref_basis,
                    'euler': ref_euler
                })
    
    # Generate our tetrahedron
    faces, centroid = regular_tetrahedron(side=1.0)
    our_panels = [panel_from_triangle(tri[0], tri[1], tri[2], centroid) for tri in faces]
    
    # Match by position
    root_offset = np.array([0.0, 10.0, 0.0])
    our_centers = [panel.center + root_offset for panel in our_panels]
    
    print("=== PANEL ANALYSIS ===")
    print()
    
    for i, our_center in enumerate(our_centers):
        # Find closest reference panel
        best_j = 0
        best_dist = float('inf')
        for j, ref in enumerate(ref_data):
            dist = np.linalg.norm(our_center - np.array(ref['pos']))
            if dist < best_dist:
                best_dist = dist
                best_j = j
        
        ref = ref_data[best_j]
        our_panel = our_panels[i]
        our_euler = basis_to_euler_degrees(our_panel.basis)
        
        print(f"PANEL {i} -> REF {best_j} (dist: {best_dist:.3f})")
        print(f"  Our position:  {our_center}")
        print(f"  Ref position:  {ref['pos']}")
        print(f"  Our Euler:     {our_euler[0]:7.1f}° {our_euler[1]:7.1f}° {our_euler[2]:7.1f}°")
        print(f"  Ref Euler:     {ref['euler'][0]:7.1f}° {ref['euler'][1]:7.1f}° {ref['euler'][2]:7.1f}°")
        print(f"  Euler diff:    {our_euler[0]-ref['euler'][0]:7.1f}° {our_euler[1]-ref['euler'][1]:7.1f}° {our_euler[2]-ref['euler'][2]:7.1f}°")
        print(f"  Our dims:      {our_panel.dims}")
        
        # Show the basis vectors
        print(f"  Our X-axis:    [{our_panel.basis[0,0]:6.3f}, {our_panel.basis[1,0]:6.3f}, {our_panel.basis[2,0]:6.3f}]")
        print(f"  Our Y-axis:    [{our_panel.basis[0,1]:6.3f}, {our_panel.basis[1,1]:6.3f}, {our_panel.basis[2,1]:6.3f}]")
        print(f"  Our Z-axis:    [{our_panel.basis[0,2]:6.3f}, {our_panel.basis[1,2]:6.3f}, {our_panel.basis[2,2]:6.3f}]")
        print(f"  Ref X-axis:    [{ref['basis'][0,0]:6.3f}, {ref['basis'][1,0]:6.3f}, {ref['basis'][2,0]:6.3f}]")
        print(f"  Ref Y-axis:    [{ref['basis'][0,1]:6.3f}, {ref['basis'][1,1]:6.3f}, {ref['basis'][2,1]:6.3f}]")
        print(f"  Ref Z-axis:    [{ref['basis'][0,2]:6.3f}, {ref['basis'][1,2]:6.3f}, {ref['basis'][2,2]:6.3f}]")
        print()


if __name__ == '__main__':
    main()