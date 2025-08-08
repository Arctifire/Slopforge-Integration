"""Debug edge connectivity issues in the icosahedron."""
from __future__ import annotations

import numpy as np
from pathlib import Path
from typing import Dict, List

from tools.verify_icosahedron_topology import extract_panel_geometry, compute_panel_vertices, quaternion_to_rotation_matrix


def debug_panel_vertices(panels: List[Dict], num_panels: int = 3) -> None:
    """Debug vertex computation for the first few panels."""
    
    print(f"=== DEBUGGING FIRST {num_panels} PANELS ===")
    
    for i, panel in enumerate(panels[:num_panels]):
        print(f"\nPanel {panel['index']}:")
        print(f"  Position: {panel['position']}")
        print(f"  Rotation (xyzw): {panel['rotation']}")
        print(f"  Dimensions: L={panel['length']:.6f}, W={panel['width']:.6f}, sW={panel['scalene_width']:.6f}")
        
        # Debug rotation matrix
        R = quaternion_to_rotation_matrix(panel['rotation'])
        print(f"  Rotation matrix:")
        for row in R:
            print(f"    [{row[0]:8.5f}, {row[1]:8.5f}, {row[2]:8.5f}]")
        
        # Compute vertices
        vertices = compute_panel_vertices(panel)
        print(f"  Vertices:")
        for j, v in enumerate(vertices):
            print(f"    V{j}: [{v[0]:8.5f}, {v[1]:8.5f}, {v[2]:8.5f}]")


def find_closest_edges(panels: List[Dict], tolerance: float = 0.5) -> List[Tuple]:
    """Find the closest edge pairs between panels."""
    
    print(f"\n=== FINDING CLOSEST EDGES (tolerance={tolerance}) ===")
    
    # Compute vertices for all panels
    panel_vertices = {}
    for panel in panels:
        panel_vertices[panel["index"]] = compute_panel_vertices(panel)
    
    closest_edges = []
    
    for i, panel_i in enumerate(panels):
        idx_i = panel_i["index"]
        vertices_i = panel_vertices[idx_i]
        
        # Check each edge of panel i
        for edge_i in range(3):
            v1 = vertices_i[edge_i]
            v2 = vertices_i[(edge_i + 1) % 3]
            edge_center_i = (v1 + v2) / 2
            edge_length_i = np.linalg.norm(v2 - v1)
            
            min_distance = float('inf')
            closest_match = None
            
            # Find closest edge in other panels
            for j, panel_j in enumerate(panels):
                if i == j:
                    continue
                
                idx_j = panel_j["index"]
                vertices_j = panel_vertices[idx_j]
                
                for edge_j in range(3):
                    u1 = vertices_j[edge_j]
                    u2 = vertices_j[(edge_j + 1) % 3]
                    edge_center_j = (u1 + u2) / 2
                    edge_length_j = np.linalg.norm(u2 - u1)
                    
                    # Distance between edge centers
                    center_dist = np.linalg.norm(edge_center_i - edge_center_j)
                    
                    # Distance between corresponding vertices
                    vertex_dist_1 = min(np.linalg.norm(v1 - u1), np.linalg.norm(v1 - u2))
                    vertex_dist_2 = min(np.linalg.norm(v2 - u1), np.linalg.norm(v2 - u2))
                    avg_vertex_dist = (vertex_dist_1 + vertex_dist_2) / 2
                    
                    if center_dist < min_distance:
                        min_distance = center_dist
                        closest_match = {
                            'panel_j': idx_j,
                            'edge_j': edge_j,
                            'center_distance': center_dist,
                            'avg_vertex_distance': avg_vertex_dist,
                            'edge_length_i': edge_length_i,
                            'edge_length_j': edge_length_j
                        }
            
            if closest_match and min_distance < tolerance:
                closest_edges.append((idx_i, edge_i, closest_match))
    
    print(f"Found {len(closest_edges)} edge pairs within tolerance:")
    for panel_i, edge_i, match in closest_edges:
        print(f"  Panel {panel_i} edge {edge_i} ↔ Panel {match['panel_j']} edge {match['edge_j']}")
        print(f"    Center distance: {match['center_distance']:.6f}")
        print(f"    Avg vertex distance: {match['avg_vertex_distance']:.6f}")
        print(f"    Edge lengths: {match['edge_length_i']:.6f} vs {match['edge_length_j']:.6f}")
    
    return closest_edges


def analyze_edge_lengths(panels: List[Dict]) -> Dict:
    """Analyze the distribution of edge lengths."""
    
    print(f"\n=== ANALYZING EDGE LENGTHS ===")
    
    all_edge_lengths = []
    
    for panel in panels:
        vertices = compute_panel_vertices(panel)
        
        for i in range(3):
            v1 = vertices[i]
            v2 = vertices[(i + 1) % 3]
            edge_length = np.linalg.norm(v2 - v1)
            all_edge_lengths.append(edge_length)
    
    all_edge_lengths = np.array(all_edge_lengths)
    
    stats = {
        'mean': np.mean(all_edge_lengths),
        'std': np.std(all_edge_lengths),
        'min': np.min(all_edge_lengths),
        'max': np.max(all_edge_lengths),
        'count': len(all_edge_lengths)
    }
    
    print(f"Edge length statistics:")
    print(f"  Count: {stats['count']}")
    print(f"  Mean: {stats['mean']:.6f}")
    print(f"  Std: {stats['std']:.6f}")
    print(f"  Min: {stats['min']:.6f}")
    print(f"  Max: {stats['max']:.6f}")
    print(f"  Uniform: {'✅' if stats['std'] < 0.01 else '❌'}")
    
    return stats


def test_vertex_reconstruction():
    """Test if our vertex reconstruction from panel data is working correctly."""
    
    print(f"\n=== TESTING VERTEX RECONSTRUCTION ===")
    
    # Create a simple test panel
    test_panel = {
        "position": np.array([0.0, 0.0, 0.0]),
        "rotation": np.array([0.0, 0.0, 0.0, 1.0]),  # identity quaternion
        "length": 2.0,
        "width": 1.0,
        "scalene_width": 1.0
    }
    
    print("Test panel (identity rotation, centered at origin):")
    print(f"  Position: {test_panel['position']}")
    print(f"  Rotation: {test_panel['rotation']} (identity)")
    print(f"  Dimensions: L={test_panel['length']}, W={test_panel['width']}, sW={test_panel['scalene_width']}")
    
    vertices = compute_panel_vertices(test_panel)
    print("Expected vertices (local coordinates):")
    print(f"  Apex: [0, 2, 0]")
    print(f"  Base left: [-1, 0, 0]")
    print(f"  Base right: [1, 0, 0]")
    
    print("Computed vertices:")
    for i, v in enumerate(vertices):
        print(f"  V{i}: [{v[0]:8.5f}, {v[1]:8.5f}, {v[2]:8.5f}]")
    
    # Check if they match expected
    expected = np.array([[0, 2, 0], [-1, 0, 0], [1, 0, 0]])
    differences = np.abs(vertices - expected)
    max_diff = np.max(differences)
    print(f"Max difference from expected: {max_diff:.6f}")
    print(f"Reconstruction accuracy: {'✅' if max_diff < 1e-10 else '❌'}")


def main():
    """Debug edge connectivity issues."""
    
    print("=== ICOSAHEDRON EDGE CONNECTIVITY DEBUG ===")
    
    craft_path = Path('output/ICOSAHEDRON.craft')
    if not craft_path.exists():
        print(f"❌ Craft file {craft_path} not found")
        return
    
    panels = extract_panel_geometry(craft_path)
    print(f"Loaded {len(panels)} panels")
    
    # Test vertex reconstruction first
    test_vertex_reconstruction()
    
    # Debug first few panels
    debug_panel_vertices(panels, num_panels=3)
    
    # Analyze edge lengths
    edge_stats = analyze_edge_lengths(panels)
    
    # Find closest edges with increasing tolerance
    for tolerance in [0.1, 0.2, 0.5, 1.0]:
        closest_edges = find_closest_edges(panels, tolerance=tolerance)
        if closest_edges:
            break
    
    print(f"\n=== RECOMMENDATIONS ===")
    if edge_stats['std'] < 0.01:
        print("✅ Edge lengths are uniform - geometry is consistent")
    else:
        print("❌ Edge lengths vary - check panel dimension calculations")
    
    if len(closest_edges) > 0:
        optimal_tolerance = max(match['center_distance'] for _, _, match in closest_edges) * 1.1
        print(f"💡 Suggested tolerance for edge connectivity: {optimal_tolerance:.3f}")
    else:
        print("❌ No close edge pairs found - panels may not be properly adjacent")
        print("💡 Check quaternion-to-rotation-matrix conversion")
        print("💡 Check local triangle vertex definitions")


if __name__ == '__main__':
    main()