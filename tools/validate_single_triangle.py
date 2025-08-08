"""Test our triangle-to-panel conversion with the simplest possible case."""
from __future__ import annotations

import numpy as np
from pathlib import Path

from core.tri_to_panel import panel_from_triangle
from core.craft_writer import write_craft


def test_simple_triangle():
    """Test with a simple, well-defined triangle."""
    
    # Simple right triangle in XY plane, Z pointing up
    v1 = np.array([0.0, 0.0, 0.0])  # origin
    v2 = np.array([1.0, 0.0, 0.0])  # +X direction  
    v3 = np.array([0.0, 1.0, 0.0])  # +Y direction
    
    # Outward hint (triangle center is away from this point)
    center = (v1 + v2 + v3) / 3.0  # (0.33, 0.33, 0)
    outward_hint = center - np.array([0.0, 0.0, 1.0])  # below the triangle
    
    print("=== SIMPLE TRIANGLE TEST ===")
    print(f"v1 = {v1}")
    print(f"v2 = {v2}")  
    print(f"v3 = {v3}")
    print(f"center = {center}")
    print(f"outward_hint = {outward_hint}")
    print()
    
    # Convert to panel
    panel = panel_from_triangle(v1, v2, v3, outward_hint)
    
    print("=== PANEL RESULT ===")
    print(f"center = {panel.center}")
    print(f"dims (L,W,sW) = {panel.dims}")
    print()
    print("Basis matrix:")
    print(f"  X-axis = [{panel.basis[0,0]:6.3f}, {panel.basis[1,0]:6.3f}, {panel.basis[2,0]:6.3f}]")
    print(f"  Y-axis = [{panel.basis[0,1]:6.3f}, {panel.basis[1,1]:6.3f}, {panel.basis[2,1]:6.3f}]") 
    print(f"  Z-axis = [{panel.basis[0,2]:6.3f}, {panel.basis[1,2]:6.3f}, {panel.basis[2,2]:6.3f}]")
    print()
    
    # Verify manually
    print("=== MANUAL VERIFICATION ===")
    
    # Edge lengths
    edge1 = np.linalg.norm(v2 - v1)  # v1->v2
    edge2 = np.linalg.norm(v3 - v2)  # v2->v3 
    edge3 = np.linalg.norm(v1 - v3)  # v3->v1
    print(f"Edge lengths: {edge1:.3f}, {edge2:.3f}, {edge3:.3f}")
    
    # Longest edge should be v2->v3 (hypotenuse) = sqrt(2) ≈ 1.414
    longest_edge = max(edge1, edge2, edge3)
    print(f"Longest edge: {longest_edge:.3f}")
    
    if edge2 == longest_edge:
        print("✓ Correctly chose v2->v3 as base (hypotenuse)")
        base_left, base_right = v2, v3
        apex = v1
    else:
        print(f"✗ Wrong base edge chosen!")
        
    base_vec = base_right - base_left
    print(f"Base vector: {base_vec}")
    print(f"Expected X-axis: {base_vec / np.linalg.norm(base_vec)}")
    
    # Height calculation
    apex_vec = apex - base_left
    base_unit = base_vec / np.linalg.norm(base_vec)
    height_vec = apex_vec - np.dot(apex_vec, base_unit) * base_unit
    height = np.linalg.norm(height_vec)
    print(f"Height: {height:.3f}")
    print(f"Expected Y-axis: {height_vec / height}")
    
    # Normal should be +Z for this triangle
    expected_normal = np.cross(base_unit, height_vec / height)
    print(f"Expected Z-axis: {expected_normal}")
    
    # Base segments
    t = np.dot(apex_vec, base_unit)
    base_length = np.linalg.norm(base_vec)
    left_seg = t
    right_seg = base_length - t
    print(f"Base segments: left={left_seg:.3f}, right={right_seg:.3f}, total={base_length:.3f}")
    
    print()
    print("=== COMPARISON ===")
    print(f"X-axis match: {np.allclose(panel.basis[:, 0], base_unit, atol=1e-3)}")
    print(f"Y-axis match: {np.allclose(panel.basis[:, 1], height_vec / height, atol=1e-3)}")
    print(f"Z-axis match: {np.allclose(panel.basis[:, 2], expected_normal, atol=1e-3)}")
    print(f"Height match: {np.allclose(panel.dims[0], height, atol=1e-3)}")
    print(f"Left seg match: {np.allclose(panel.dims[1], left_seg, atol=1e-3)}")
    print(f"Right seg match: {np.allclose(panel.dims[2], right_seg, atol=1e-3)}")
    
    # Test orthonormality
    basis = panel.basis
    print(f"Orthonormal check:")
    print(f"  |X| = {np.linalg.norm(basis[:, 0]):.6f} (should be 1)")
    print(f"  |Y| = {np.linalg.norm(basis[:, 1]):.6f} (should be 1)")
    print(f"  |Z| = {np.linalg.norm(basis[:, 2]):.6f} (should be 1)")
    print(f"  X·Y = {np.dot(basis[:, 0], basis[:, 1]):.6f} (should be 0)")
    print(f"  Y·Z = {np.dot(basis[:, 1], basis[:, 2]):.6f} (should be 0)")
    print(f"  Z·X = {np.dot(basis[:, 2], basis[:, 0]):.6f} (should be 0)")
    print(f"  det = {np.linalg.det(basis):.6f} (should be 1)")
    
    return panel


def test_known_triangle():
    """Test with one triangle from our tetrahedron that we know the answer to."""
    
    # This is face 0 (base) from our tetrahedron 
    side = 1.0
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([side, 0.0, 0.0])
    c = np.array([side/2.0, (np.sqrt(3)/2.0)*side, 0.0])
    
    # Tetrahedron centroid 
    base_centroid = (a + b + c) / 3.0
    height = np.sqrt(2.0/3.0) * side
    d = base_centroid + np.array([0.0, 0.0, height])
    tetra_centroid = (a + b + c + d) / 4.0
    
    print("\n=== KNOWN TETRAHEDRON TRIANGLE ===")
    print(f"Triangle vertices: {a}, {b}, {c}")
    print(f"Tetrahedron centroid: {tetra_centroid}")
    
    panel = panel_from_triangle(a, b, c, tetra_centroid)
    
    print(f"Panel center: {panel.center}")
    print(f"Panel dims: {panel.dims}")
    print(f"Panel basis:")
    for i, axis in enumerate(['X', 'Y', 'Z']):
        print(f"  {axis}: [{panel.basis[0,i]:6.3f}, {panel.basis[1,i]:6.3f}, {panel.basis[2,i]:6.3f}]")
    
    # This should be a simple case: longest edge is any of the three (all equal)
    # Base should be in +X direction, normal should point down (-Z)
    print(f"Normal pointing: {'down' if panel.basis[2,2] < 0 else 'up'}")
    
    return panel


def main():
    """Run basic triangle validation tests."""
    
    print("Testing our triangle-to-panel conversion with simple cases...\n")
    
    # Test 1: Simple right triangle
    simple_panel = test_simple_triangle()
    
    # Test 2: Known tetrahedron triangle  
    tetra_panel = test_known_triangle()
    
    # Generate craft files for visual inspection
    output_dir = Path('output')
    output_dir.mkdir(exist_ok=True)
    
    # Simple config - no transforms
    import json
    simple_config = {
        "S": [[1,0,0], [0,1,0], [0,0,1]],  # identity
        "Q_post": [0,0,0,1],  # identity
        "dim_scale": {"length": 1.0, "width": 1.0, "scaleneWidth": 1.0},
        "root_offset": [0,0,10],
        "attRot": [0,0,0,1],
        "attRot0": [0,0,0,1]
    }
    
    config_path = Path('tools/panel_frame.json')
    config_path.write_text(json.dumps(simple_config, indent=2))
    
    # Write simple triangle
    write_craft([simple_panel], 'output/SIMPLE_TRIANGLE.craft', 
                apply_centering=False, apply_mapping=False)
    print(f"\nGenerated output/SIMPLE_TRIANGLE.craft")
    
    # Write tetra base
    write_craft([tetra_panel], 'output/TETRA_BASE.craft',
                apply_centering=False, apply_mapping=False) 
    print(f"Generated output/TETRA_BASE.craft")
    
    print("\n✓ Load these in KSP to visually verify the triangle orientations!")


if __name__ == '__main__':
    main()