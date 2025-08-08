"""Find the exact transform to map our triangle bases to BD panel coordinate system."""
from __future__ import annotations

import numpy as np
from pathlib import Path
import json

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


def procrustes_rotation(P, Q):
    """Find rotation matrix R such that P @ R ≈ Q using Procrustes analysis."""
    # P and Q are 3x3 matrices (our basis and reference basis as columns)
    H = P.T @ Q
    U, s, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    
    # Ensure proper rotation (det = +1)
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1
        R = Vt.T @ U.T
    
    return R


def try_axis_flips():
    """Try all 8 combinations of axis flips to see which works best."""
    flips = [
        np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]]),    # no flip
        np.array([[-1, 0, 0], [0, 1, 0], [0, 0, 1]]),   # flip X
        np.array([[1, 0, 0], [0, -1, 0], [0, 0, 1]]),   # flip Y  
        np.array([[1, 0, 0], [0, 1, 0], [0, 0, -1]]),   # flip Z
        np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]]),  # flip XY
        np.array([[-1, 0, 0], [0, 1, 0], [0, 0, -1]]),  # flip XZ
        np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]]),  # flip YZ
        np.array([[-1, 0, 0], [0, -1, 0], [0, 0, -1]]), # flip XYZ
    ]
    return flips


def main():
    """Find exact transformation from our bases to reference bases."""
    
    # Load reference data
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
                ref_data.append({
                    'pos': np.array(pos),
                    'basis': ref_basis
                })
    
    # Generate our tetrahedron
    faces, centroid = regular_tetrahedron(side=1.0)
    our_panels = [panel_from_triangle(tri[0], tri[1], tri[2], centroid) for tri in faces]
    
    # Match panels by position
    root_offset = np.array([0.0, 10.0, 0.0])
    our_centers = [panel.center + root_offset for panel in our_panels]
    
    matches = []
    used = set()
    for i, our_center in enumerate(our_centers):
        best_j = None
        best_dist = float('inf')
        for j, ref in enumerate(ref_data):
            if j in used:
                continue
            dist = np.linalg.norm(our_center - ref['pos'])
            if dist < best_dist:
                best_dist = dist
                best_j = j
        if best_j is not None:
            used.add(best_j)
            matches.append((i, best_j))
    
    print(f"Found {len(matches)} panel matches")
    
    # Try different systematic transforms
    flips = try_axis_flips()
    flip_names = ['none', 'X', 'Y', 'Z', 'XY', 'XZ', 'YZ', 'XYZ']
    
    best_error = float('inf')
    best_transform = None
    best_flip_name = None
    
    for flip_idx, flip_matrix in enumerate(flips):
        # Apply flip to all our bases
        our_bases_flipped = []
        ref_bases_matched = []
        
        for our_idx, ref_idx in matches:
            our_basis_flipped = our_panels[our_idx].basis @ flip_matrix
            our_bases_flipped.append(our_basis_flipped)
            ref_bases_matched.append(ref_data[ref_idx]['basis'])
        
        if len(our_bases_flipped) >= 2:
            # For each basis pair, find the best single rotation matrix
            # We'll compute the average rotation using quaternion averaging approach
            
            # Simple approach: use the first pair to establish the transform
            our_basis_0 = our_bases_flipped[0]
            ref_basis_0 = ref_bases_matched[0]
            transform = procrustes_rotation(our_basis_0, ref_basis_0)
            
            # Evaluate error
            total_error = 0
            for i, (our_basis_flipped, ref_basis) in enumerate(zip(our_bases_flipped, ref_bases_matched)):
                predicted = our_basis_flipped @ transform
                error = np.linalg.norm(predicted - ref_basis, 'fro')  # Frobenius norm
                total_error += error
            
            mean_error = total_error / len(matches)
            print(f"Flip {flip_names[flip_idx]}: mean error = {mean_error:.4f}")
            
            if mean_error < best_error:
                best_error = mean_error
                best_transform = transform
                best_flip_name = flip_names[flip_idx]
                best_flip = flip_matrix
    
    print(f"\nBest transformation:")
    print(f"  Flip: {best_flip_name}")
    print(f"  Mean error: {best_error:.4f}")
    print(f"  Final transform matrix:")
    if best_transform is not None:
        final_transform = best_flip @ best_transform
        print(f"    [[{final_transform[0,0]:8.4f}, {final_transform[0,1]:8.4f}, {final_transform[0,2]:8.4f}],")
        print(f"     [{final_transform[1,0]:8.4f}, {final_transform[1,1]:8.4f}, {final_transform[1,2]:8.4f}],")
        print(f"     [{final_transform[2,0]:8.4f}, {final_transform[2,1]:8.4f}, {final_transform[2,2]:8.4f}]]")
        
        # Test on each panel
        print(f"\nPer-panel errors:")
        for i, (our_idx, ref_idx) in enumerate(matches):
            our_basis = our_panels[our_idx].basis
            ref_basis = ref_data[ref_idx]['basis']
            predicted = our_basis @ final_transform
            error = np.linalg.norm(predicted - ref_basis, 'fro')
            print(f"  Panel {our_idx} -> Ref {ref_idx}: error = {error:.4f}")
        
        # Save to config
        cfg_path = Path('tools/panel_frame.json')
        try:
            cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
        except Exception:
            cfg = {}
        
        cfg['S'] = final_transform.tolist()
        cfg['Q_post'] = [0.0, 0.0, 0.0, 1.0]  # No post-rotation needed
        cfg_path.write_text(json.dumps(cfg, indent=2))
        print(f"\nUpdated {cfg_path}")


if __name__ == '__main__':
    main()