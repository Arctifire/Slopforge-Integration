"""Unified panel frame calibration using the same triangle-to-panel logic as generation.

This script finds the optimal S (signed-permutation) and Q_post (post-rotation)
to map our geometric triangle bases to the reference KSP panel rotations.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import List, Tuple

import numpy as np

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


def signed_permutation_matrices() -> List[np.ndarray]:
    """Generate all 24 signed-permutation matrices with determinant +1."""
    mats: List[np.ndarray] = []
    for perm in itertools.permutations(range(3)):
        P = np.zeros((3, 3))
        for i, j in enumerate(perm):
            P[i, j] = 1.0
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    S = np.diag([sx, sy, sz]) @ P
                    if round(np.linalg.det(S)) == 1:
                        mats.append(S)
    
    # Remove duplicates
    uniq = []
    seen = set()
    for M in mats:
        key = tuple(np.round(M.flatten(), 0).astype(int).tolist())
        if key not in seen:
            seen.add(key)
            uniq.append(M)
    return uniq


def quaternion_from_basis_xyzw(basis: np.ndarray) -> Tuple[float, float, float, float]:
    """Convert rotation matrix to quaternion in xyzw order."""
    m = basis
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        w = 0.25 * s
        x = (m[2, 1] - m[1, 2]) / s
        y = (m[0, 2] - m[2, 0]) / s
        z = (m[1, 0] - m[0, 1]) / s
    else:
        if (m[0, 0] > m[1, 1]) and (m[0, 0] > m[2, 2]):
            s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
            w = (m[2, 1] - m[1, 2]) / s
            x = 0.25 * s
            y = (m[0, 1] + m[1, 0]) / s
            z = (m[0, 2] + m[2, 0]) / s
        elif m[1, 1] > m[2, 2]:
            s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
            w = (m[0, 2] - m[2, 0]) / s
            x = (m[0, 1] + m[1, 0]) / s
            y = 0.25 * s
            z = (m[1, 2] + m[2, 1]) / s
        else:
            s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
            w = (m[1, 0] - m[0, 1]) / s
            x = (m[0, 2] + m[2, 0]) / s
            y = (m[1, 2] + m[2, 1]) / s
            z = 0.25 * s
    
    q = np.array([x, y, z, w], dtype=float)
    q = q / np.linalg.norm(q)
    return (float(q[0]), float(q[1]), float(q[2]), float(q[3]))


def quat_multiply_xyzw(q1: Tuple[float, float, float, float], 
                       q2: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
    """Hamilton quaternion product in xyzw order."""
    x1, y1, z1, w1 = q1
    x2, y2, z2, w2 = q2
    x = w1*x2 + x1*w2 + y1*z2 - z1*y2
    y = w1*y2 - x1*z2 + y1*w2 + z1*x2
    z = w1*z2 + x1*y2 - y1*x2 + z1*w2
    w = w1*w2 - x1*x2 - y1*y2 - z1*z2
    m = math.sqrt(x*x + y*y + z*z + w*w)
    if m == 0:
        return (0.0, 0.0, 0.0, 1.0)
    return (x/m, y/m, z/m, w/m)


def quat_inverse_xyzw(q: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
    """Quaternion inverse in xyzw order."""
    x, y, z, w = q
    return (-x, -y, -z, w)


def quat_angle_deg(q1: Tuple[float, float, float, float], 
                   q2: Tuple[float, float, float, float]) -> float:
    """Angular difference between quaternions in degrees."""
    def normalize(q):
        x, y, z, w = q
        m = math.sqrt(x*x + y*y + z*z + w*w)
        return (x/m, y/m, z/m, w/m) if m > 0 else (0, 0, 0, 1)
    
    a = normalize(q1)
    b = normalize(q2)
    dot = abs(a[0]*b[0] + a[1]*b[1] + a[2]*b[2] + a[3]*b[3])
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def quat_average_markley(quats: List[Tuple[float, float, float, float]]) -> Tuple[float, float, float, float]:
    """Average quaternions using Markley's method."""
    if not quats:
        return (0.0, 0.0, 0.0, 1.0)
    
    if len(quats) == 1:
        return quats[0]
    
    q0 = quats[0]
    Q_matrix = np.zeros((4, 4))
    
    for q in quats:
        # Ensure same hemisphere as q0
        if q0[0]*q[0] + q0[1]*q[1] + q0[2]*q[2] + q0[3]*q[3] < 0:
            q = (-q[0], -q[1], -q[2], -q[3])
        
        v = np.array(q, dtype=float).reshape(4, 1)
        Q_matrix += v @ v.T
    
    eigenvals, eigenvecs = np.linalg.eigh(Q_matrix)
    q_avg = eigenvecs[:, np.argmax(eigenvals)]
    q_avg = q_avg / np.linalg.norm(q_avg)
    
    return (float(q_avg[0]), float(q_avg[1]), float(q_avg[2]), float(q_avg[3]))


def main():
    """Find optimal S and Q_post mapping using unified triangle-to-panel logic."""
    
    # Load reference quaternions from TetrahedronPERFECT.craft
    ref_path = Path('TetrahedronPERFECT.craft')
    if not ref_path.exists():
        print(f"Error: {ref_path} not found")
        return
    
    ref = parse_craft(ref_path)
    parts = [n for n in ref.root.children if n.name == 'PART']
    
    ref_quats = []
    ref_pos = []
    ref_attRot = []
    ref_attRot0 = []
    ref_dims = []  # (Length, Width, scaleneWidth)
    
    for p in parts:
        part_name = p.kv.get('part', [None])[0]
        if part_name and part_name.startswith('BD.PanelArmorIsoTri_'):
            q = parse_vec(p.kv.get('rot', [None])[0])
            pos = parse_vec(p.kv.get('pos', [None])[0])
            
            if q and pos and len(q) == 4 and len(pos) == 3:
                ref_quats.append(tuple(q))
                ref_pos.append(tuple(pos))
                
                # Extract attRot/attRot0
                ar = parse_vec(p.kv.get('attRot', [None])[0])
                ar0 = parse_vec(p.kv.get('attRot0', [None])[0])
                if ar and len(ar) == 4:
                    ref_attRot.append(tuple(ar))
                if ar0 and len(ar0) == 4:
                    ref_attRot0.append(tuple(ar0))
                
                # Extract BDAdjustableArmor dimensions
                adj_modules = [m for m in p.children if m.name == 'MODULE' and 
                              m.kv.get('name', [None])[0] == 'BDAdjustableArmor']
                if adj_modules:
                    mod = adj_modules[0]
                    length = float(mod.kv.get('Length', [1.0])[0])
                    width = float(mod.kv.get('Width', [1.0])[0])
                    scalene_width = float(mod.kv.get('scaleneWidth', [1.0])[0])
                    ref_dims.append((length, width, scalene_width))
    
    print(f"Found {len(ref_quats)} reference panels")
    if len(ref_quats) != 4:
        print(f"Warning: Expected 4 panels, found {len(ref_quats)}")
    
    # Generate our tetrahedron using EXACT SAME logic as gen_tetra.py
    faces, centroid = regular_tetrahedron(side=1.0)
    our_panels = [panel_from_triangle(tri[0], tri[1], tri[2], centroid) for tri in faces]
    
    # Match panels by nearest position (same as gen_tetra.py)
    root_offset = np.array([0.0, 10.0, 0.0])
    our_centers = [panel.center + root_offset for panel in our_panels]
    
    mapping = []
    used = set()
    for i, our_center in enumerate(our_centers):
        best_j = None
        best_dist = float('inf')
        for j, ref_pos_tuple in enumerate(ref_pos):
            if j in used:
                continue
            ref_pos_array = np.array(ref_pos_tuple)
            dist = np.linalg.norm(our_center - ref_pos_array)
            if dist < best_dist:
                best_dist = dist
                best_j = j
        if best_j is not None:
            used.add(best_j)
            mapping.append((i, best_j))
    
    print(f"Panel mapping: {mapping}")
    
    # Search over all signed-permutation matrices
    best_mean_error = float('inf')
    best_S = np.eye(3)
    best_Q_post = (0.0, 0.0, 0.0, 1.0)
    
    for S in signed_permutation_matrices():
        # For this S, find the best Q_post using quaternion averaging
        delta_quats = []
        
        for our_idx, ref_idx in mapping:
            # Apply S to our basis
            our_basis_mapped = our_panels[our_idx].basis @ S
            our_quat = quaternion_from_basis_xyzw(our_basis_mapped)
            ref_quat = ref_quats[ref_idx]
            
            # Compute delta quaternion: q_delta = q_ref * q_our^(-1)
            our_quat_inv = quat_inverse_xyzw(our_quat)
            delta = quat_multiply_xyzw(ref_quat, our_quat_inv)
            delta_quats.append(delta)
        
        # Average the delta quaternions to get Q_post
        Q_post = quat_average_markley(delta_quats)
        
        # Evaluate total error
        errors = []
        for our_idx, ref_idx in mapping:
            our_basis_mapped = our_panels[our_idx].basis @ S
            our_quat = quaternion_from_basis_xyzw(our_basis_mapped)
            predicted_quat = quat_multiply_xyzw(our_quat, Q_post)
            ref_quat = ref_quats[ref_idx]
            error = quat_angle_deg(predicted_quat, ref_quat)
            errors.append(error)
        
        mean_error = float(np.mean(errors)) if errors else float('inf')
        
        if mean_error < best_mean_error:
            best_mean_error = mean_error
            best_S = S.copy()
            best_Q_post = Q_post
            print(f"New best: S with mean error {mean_error:.2f}°")
    
    # Calculate dimension scaling factors
    dim_scale = {"length": 1.0, "width": 1.0, "scaleneWidth": 1.0}
    if ref_dims and len(ref_dims) >= len(mapping):
        length_ratios = []
        width_ratios = []
        scalene_ratios = []
        
        for our_idx, ref_idx in mapping:
            if ref_idx < len(ref_dims):
                our_dims = our_panels[our_idx].dims
                ref_dim = ref_dims[ref_idx]
                
                if our_dims[0] > 1e-6:  # height
                    length_ratios.append(ref_dim[0] / our_dims[0])
                if our_dims[1] > 1e-6:  # width
                    width_ratios.append(ref_dim[1] / our_dims[1])
                if our_dims[2] > 1e-6:  # scaleneWidth
                    scalene_ratios.append(ref_dim[2] / our_dims[2])
        
        if length_ratios:
            dim_scale["length"] = float(np.mean(length_ratios))
        if width_ratios:
            dim_scale["width"] = float(np.mean(width_ratios))
        if scalene_ratios:
            dim_scale["scaleneWidth"] = float(np.mean(scalene_ratios))
    
    # Update config
    cfg_path = Path('tools/panel_frame.json')
    try:
        cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    except Exception:
        cfg = {}
    
    cfg['S'] = best_S.tolist()
    cfg['Q_post'] = [float(best_Q_post[0]), float(best_Q_post[1]), 
                     float(best_Q_post[2]), float(best_Q_post[3])]
    cfg['dim_scale'] = dim_scale
    
    # Set attRot/attRot0 from reference (use first available)
    if ref_attRot:
        cfg['attRot'] = [float(ref_attRot[0][0]), float(ref_attRot[0][1]), 
                        float(ref_attRot[0][2]), float(ref_attRot[0][3])]
    if ref_attRot0:
        cfg['attRot0'] = [float(ref_attRot0[0][0]), float(ref_attRot0[0][1]), 
                         float(ref_attRot0[0][2]), float(ref_attRot0[0][3])]
    
    # Clean up legacy entries
    cfg.pop('M', None)
    cfg.pop('origin_local', None)
    
    cfg_path.write_text(json.dumps(cfg, indent=2))
    
    print(f"Unified calibration complete:")
    print(f"  Mean rotation error: {best_mean_error:.2f}°")
    print(f"  S matrix: determinant = {np.linalg.det(best_S):.0f}")
    print(f"  Q_post: {best_Q_post}")
    print(f"  Dimension scales: {dim_scale}")
    print(f"  Config written to {cfg_path}")


if __name__ == '__main__':
    main()