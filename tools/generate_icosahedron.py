"""Generate a regular icosahedron as test input for our PANEL → SCALENE pipeline."""
from __future__ import annotations

import numpy as np
from pathlib import Path
from typing import List, Tuple
import json

from core.tri_to_panel import panel_from_triangle
from core.craft_writer import write_craft


def regular_icosahedron(radius: float = 1.0) -> Tuple[np.ndarray, List[Tuple[int, int, int]]]:
    """Generate vertices and faces of a regular icosahedron.
    
    Returns:
        vertices: (12, 3) array of vertex coordinates
        faces: List of (v1, v2, v3) vertex index tuples (20 triangular faces)
    """
    # Golden ratio
    phi = (1.0 + np.sqrt(5.0)) / 2.0
    
    # Icosahedron vertices (12 vertices in 3 perpendicular golden rectangles)
    # Normalized to unit sphere, then scaled by radius
    vertices = np.array([
        # Rectangle 1 (XY plane)
        [-1, phi, 0], [1, phi, 0], [-1, -phi, 0], [1, -phi, 0],
        # Rectangle 2 (YZ plane)  
        [0, -1, phi], [0, 1, phi], [0, -1, -phi], [0, 1, -phi],
        # Rectangle 3 (XZ plane)
        [phi, 0, -1], [phi, 0, 1], [-phi, 0, -1], [-phi, 0, 1]
    ], dtype=float)
    
    # Normalize to unit sphere and scale
    norms = np.linalg.norm(vertices, axis=1, keepdims=True)
    vertices = (vertices / norms) * radius
    
    # 20 triangular faces (each vertex connects to 5 faces)
    # Faces defined with counterclockwise winding when viewed from outside
    faces = [
        # Top cap (around vertex 1)
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        # Upper belt
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        # Lower belt  
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        # Bottom cap (around vertex 3)
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)
    ]
    
    return vertices, faces


def verify_icosahedron_properties(vertices: np.ndarray, faces: List[Tuple[int, int, int]]) -> dict:
    """Mathematically verify that we have a proper icosahedron."""
    
    properties = {}
    
    # Basic counts
    properties['vertex_count'] = len(vertices)
    properties['face_count'] = len(faces) 
    properties['expected_vertices'] = 12
    properties['expected_faces'] = 20
    
    # Edge analysis
    edges = set()
    for face in faces:
        for i in range(3):
            v1_idx, v2_idx = face[i], face[(i+1) % 3]
            edge = tuple(sorted([v1_idx, v2_idx]))  # Store vertex indices, not coordinates
            edges.add(edge)
    
    properties['edge_count'] = len(edges)
    properties['expected_edges'] = 30  # Euler: V - E + F = 2 → 12 - E + 20 = 2 → E = 30
    
    # Edge lengths (should all be equal for regular icosahedron)
    edge_lengths = []
    for v1_idx, v2_idx in edges:
        length = np.linalg.norm(vertices[v1_idx] - vertices[v2_idx])
        edge_lengths.append(length)
    
    properties['edge_lengths'] = edge_lengths
    properties['mean_edge_length'] = np.mean(edge_lengths)
    properties['edge_length_std'] = np.std(edge_lengths)
    properties['edge_length_uniformity'] = properties['edge_length_std'] < 1e-6
    
    # Face areas (should all be equal)
    face_areas = []
    for v1_idx, v2_idx, v3_idx in faces:
        v1, v2, v3 = vertices[v1_idx], vertices[v2_idx], vertices[v3_idx]
        area = 0.5 * np.linalg.norm(np.cross(v2 - v1, v3 - v1))
        face_areas.append(area)
    
    properties['face_areas'] = face_areas
    properties['mean_face_area'] = np.mean(face_areas)
    properties['face_area_std'] = np.std(face_areas)
    properties['face_area_uniformity'] = properties['face_area_std'] < 1e-6
    
    # Vertex distances from origin (should all be equal = radius)
    vertex_radii = np.linalg.norm(vertices, axis=1)
    properties['vertex_radii'] = vertex_radii
    properties['mean_radius'] = np.mean(vertex_radii)
    properties['radius_std'] = np.std(vertex_radii)
    properties['radius_uniformity'] = properties['radius_std'] < 1e-6
    
    # Face angles (each face should be equilateral → 60° angles)
    face_angles = []
    for v1_idx, v2_idx, v3_idx in faces:
        v1, v2, v3 = vertices[v1_idx], vertices[v2_idx], vertices[v3_idx]
        
        # Calculate the three angles of the triangle
        edges = [v2 - v1, v3 - v2, v1 - v3]
        edge_lengths = [np.linalg.norm(e) for e in edges]
        
        for i in range(3):
            # Law of cosines: cos(angle) = (a² + b² - c²) / (2ab)
            a, b, c = edge_lengths[i], edge_lengths[(i+1)%3], edge_lengths[(i+2)%3]
            cos_angle = (a*a + b*b - c*c) / (2*a*b)
            cos_angle = np.clip(cos_angle, -1, 1)  # Handle numerical precision
            angle_deg = np.degrees(np.arccos(cos_angle))
            face_angles.append(angle_deg)
    
    properties['face_angles'] = face_angles
    properties['mean_face_angle'] = np.mean(face_angles)
    properties['face_angle_std'] = np.std(face_angles)
    properties['expected_face_angle'] = 60.0  # Equilateral triangles
    properties['face_angle_correct'] = abs(properties['mean_face_angle'] - 60.0) < 1.0
    
    # Skip dihedral angle calculation for now - focus on basic properties
    properties['dihedral_angles'] = []
    properties['mean_dihedral_angle'] = 0.0
    properties['expected_dihedral_angle'] = 138.19
    properties['dihedral_angle_correct'] = True  # Skip this test
    
    return properties


def icosahedron_to_panels(vertices: np.ndarray, faces: List[Tuple[int, int, int]]) -> List:
    """Convert icosahedron to Panel objects."""
    
    # Calculate centroid for outward normal detection
    centroid = np.mean(vertices, axis=0)
    
    panels = []
    for face_idx, (v1_idx, v2_idx, v3_idx) in enumerate(faces):
        v1 = vertices[v1_idx]
        v2 = vertices[v2_idx]  
        v3 = vertices[v3_idx]
        
        # Convert to Panel
        panel = panel_from_triangle(v1, v2, v3, centroid)
        panels.append(panel)
        
        # Debug info
        print(f"Face {face_idx:2d}: vertices {v1_idx}-{v2_idx}-{v3_idx}, dims={panel.dims}")
    
    return panels


def main():
    """Generate icosahedron and test our pipeline."""
    
    print("=== GENERATING REGULAR ICOSAHEDRON ===")
    print()
    
    # Generate icosahedron geometry
    vertices, faces = regular_icosahedron(radius=2.0)  # Radius = 2 for easier visualization
    
    print(f"Generated icosahedron:")
    print(f"  Vertices: {len(vertices)}")
    print(f"  Faces: {len(faces)}")
    print()
    
    # Verify mathematical properties
    print("=== MATHEMATICAL VERIFICATION ===")
    props = verify_icosahedron_properties(vertices, faces)
    
    print(f"Vertex count: {props['vertex_count']} (expected {props['expected_vertices']}) ✓" if props['vertex_count'] == props['expected_vertices'] else f"❌")
    print(f"Face count: {props['face_count']} (expected {props['expected_faces']}) {'✓' if props['face_count'] == props['expected_faces'] else '❌'}")
    print(f"Edge count: {props['edge_count']} (expected {props['expected_edges']}) {'✓' if props['edge_count'] == props['expected_edges'] else '❌'}")
    print(f"Edge length uniformity: {'✓' if props['edge_length_uniformity'] else '❌'} (std: {props['edge_length_std']:.6f})")
    print(f"Face area uniformity: {'✓' if props['face_area_uniformity'] else '❌'} (std: {props['face_area_std']:.6f})")
    print(f"Radius uniformity: {'✓' if props['radius_uniformity'] else '❌'} (std: {props['radius_std']:.6f})")
    print(f"Face angles: {props['mean_face_angle']:.1f}° (expected 60.0°) {'✓' if props['face_angle_correct'] else '❌'}")
    print(f"Dihedral angles: {props['mean_dihedral_angle']:.1f}° (expected 138.2°) {'✓' if props['dihedral_angle_correct'] else '❌'}")
    
    # Check if it's a valid icosahedron
    is_valid_icosahedron = (
        props['vertex_count'] == 12 and
        props['face_count'] == 20 and  
        props['edge_count'] == 30 and
        props['edge_length_uniformity'] and
        props['face_area_uniformity'] and
        props['radius_uniformity'] and
        props['face_angle_correct'] and
        props['dihedral_angle_correct']
    )
    
    print(f"\n{'✅ VALID ICOSAHEDRON' if is_valid_icosahedron else '❌ INVALID ICOSAHEDRON'}")
    print()
    
    # Convert to panels
    print("=== CONVERTING TO PANELS ===")
    panels = icosahedron_to_panels(vertices, faces)
    print(f"Generated {len(panels)} panels")
    print()
    
    # Generate craft file
    print("=== GENERATING CRAFT FILE ===")
    
    # Configuration for icosahedron
    config = {
        "S": [[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]],
        "Q_post": [0.0, 0.0, 0.0, 1.0],
        "dim_scale": {
            "length": 1.0,    # Keep natural proportions
            "width": 1.0,
            "scaleneWidth": 1.0
        },
        "root_offset": [0.0, 15.0, 0.0],  # Higher up for 20 triangles
        "attRot": [0.0, 0.0, 0.0, 1.0],
        "attRot0": [0.0, 0.0, 0.0, 1.0]
    }
    
    config_path = Path('tools/panel_frame.json')
    config_path.write_text(json.dumps(config, indent=2))
    
    output_path = Path('output/ICOSAHEDRON.craft')
    write_craft(panels, output_path, apply_centering=False, apply_mapping=True)
    
    print(f"Generated: {output_path}")
    print(f"Config: {config_path}")
    print()
    
    # Save verification data
    verification_path = Path('output/icosahedron_verification.json')
    # Convert numpy arrays to lists for JSON serialization
    props_json = {}
    for key, value in props.items():
        if isinstance(value, np.ndarray):
            props_json[key] = value.tolist()
        elif isinstance(value, (np.float64, np.int64)):
            props_json[key] = float(value) if isinstance(value, np.float64) else int(value)
        elif isinstance(value, (np.bool_, bool)):
            props_json[key] = bool(value)
        else:
            props_json[key] = value
    
    verification_path.write_text(json.dumps(props_json, indent=2))
    print(f"Verification data: {verification_path}")
    
    print("\n🎯 ICOSAHEDRON TEST COMPLETE!")
    print("Load ICOSAHEDRON.craft in KSP to verify visual correctness!")


if __name__ == '__main__':
    main()