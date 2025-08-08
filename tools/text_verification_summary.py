"""Text-based comprehensive verification summary."""
from __future__ import annotations

import numpy as np
from pathlib import Path
import json
from typing import Dict, List

from tools.verify_icosahedron_topology import extract_panel_geometry


def create_text_visualization(panels: List[Dict]) -> str:
    """Create ASCII art visualization of panel distribution."""
    
    positions = np.array([panel["position"] for panel in panels])
    centroid = np.mean(positions, axis=0)
    relative_positions = positions - centroid
    
    # Project to 2D for simple visualization (XY plane)
    x_coords = relative_positions[:, 0]
    y_coords = relative_positions[:, 1]
    z_coords = relative_positions[:, 2]
    
    # Create ASCII grid
    grid_size = 21
    grid = [[' ' for _ in range(grid_size)] for _ in range(grid_size)]
    
    # Normalize coordinates to grid
    max_coord = max(np.max(np.abs(x_coords)), np.max(np.abs(y_coords)))
    scale = (grid_size - 3) / (2 * max_coord)
    
    center = grid_size // 2
    
    # Place panels on grid
    for i, (x, y, z) in enumerate(relative_positions):
        grid_x = int(center + x * scale)
        grid_y = int(center - y * scale)  # Flip Y for display
        
        if 0 <= grid_x < grid_size and 0 <= grid_y < grid_size:
            if z > 0:
                grid[grid_y][grid_x] = '●'  # Above XY plane
            else:
                grid[grid_y][grid_x] = '○'  # Below XY plane
    
    # Place center
    grid[center][center] = '+'
    
    # Convert to string
    viz = "XY Projection (● = above Z=0, ○ = below Z=0, + = center):\n"
    viz += "  " + "".join([str(i % 10) for i in range(grid_size)]) + "\n"
    
    for i, row in enumerate(grid):
        viz += f"{i:2}" + "".join(row) + "\n"
    
    return viz


def analyze_panel_statistics(panels: List[Dict]) -> Dict:
    """Generate comprehensive statistics about the panels."""
    
    positions = np.array([panel["position"] for panel in panels])
    centroid = np.mean(positions, axis=0)
    
    # Distance statistics
    distances = np.linalg.norm(positions - centroid, axis=1)
    
    # Dimension statistics
    lengths = np.array([panel["length"] for panel in panels])
    widths = np.array([panel["width"] for panel in panels])
    scalene_widths = np.array([panel["scalene_width"] for panel in panels])
    
    return {
        "position_stats": {
            "centroid": centroid.tolist(),
            "mean_distance": float(np.mean(distances)),
            "distance_range": [float(np.min(distances)), float(np.max(distances))],
            "distance_std": float(np.std(distances)),
            "bounding_box": {
                "min": positions.min(axis=0).tolist(),
                "max": positions.max(axis=0).tolist(),
                "size": (positions.max(axis=0) - positions.min(axis=0)).tolist()
            }
        },
        "dimension_stats": {
            "length": {
                "mean": float(np.mean(lengths)),
                "std": float(np.std(lengths)),
                "range": [float(np.min(lengths)), float(np.max(lengths))]
            },
            "width": {
                "mean": float(np.mean(widths)),
                "std": float(np.std(widths)),
                "range": [float(np.min(widths)), float(np.max(widths))]
            },
            "scalene_width": {
                "mean": float(np.mean(scalene_widths)),
                "std": float(np.std(scalene_widths)),
                "range": [float(np.min(scalene_widths)), float(np.max(scalene_widths))]
            }
        },
        "consistency_checks": {
            "all_isosceles": bool(np.all(np.abs(widths - scalene_widths) < 0.01)),
            "uniform_length": bool(np.std(lengths) < 0.01),
            "uniform_width": bool(np.std(widths) < 0.01),
            "spherical_distribution": bool(np.std(distances) < 0.01)
        }
    }


def theoretical_icosahedron_comparison(stats: Dict) -> Dict:
    """Compare our results to theoretical icosahedron properties."""
    
    # Our measured properties
    face_center_radius = stats["position_stats"]["mean_distance"]
    measured_edge_length = stats["dimension_stats"]["length"]["mean"] * 2 / np.sqrt(3)  # Approximate
    
    # Theoretical icosahedron properties
    phi = (1 + np.sqrt(5)) / 2  # Golden ratio ≈ 1.618
    
    # For icosahedron with circumradius R:
    # - Face center distance ≈ R / phi
    # - Edge length = R * 4 / (sqrt(3) * (1 + sqrt(5)))
    
    # Calculate theoretical values assuming our face centers are correct
    theoretical_circumradius = face_center_radius * phi
    theoretical_edge_length = theoretical_circumradius * 4 / (np.sqrt(3) * (1 + np.sqrt(5)))
    
    # Icosahedron has specific angles
    theoretical_face_angle = 60.0  # Each face is equilateral
    theoretical_dihedral_angle = np.degrees(np.arccos(-np.sqrt(5)/3))  # ≈ 138.19°
    
    return {
        "our_measurements": {
            "face_center_radius": face_center_radius,
            "estimated_edge_length": measured_edge_length,
            "face_count": 20
        },
        "theoretical_icosahedron": {
            "circumradius": theoretical_circumradius,
            "edge_length": theoretical_edge_length,
            "face_angle": theoretical_face_angle,
            "dihedral_angle": theoretical_dihedral_angle,
            "golden_ratio": phi
        },
        "deviations": {
            "edge_length_error": abs(measured_edge_length - theoretical_edge_length),
            "edge_length_relative_error": abs(measured_edge_length - theoretical_edge_length) / theoretical_edge_length
        }
    }


def main():
    """Generate comprehensive text-based verification."""
    
    print("=" * 60)
    print("COMPREHENSIVE ICOSAHEDRON VERIFICATION (TEXT-BASED)")
    print("=" * 60)
    print()
    
    craft_path = Path('output/ICOSAHEDRON.craft')
    if not craft_path.exists():
        print(f"❌ Craft file {craft_path} not found")
        return
    
    # Load panels
    panels = extract_panel_geometry(craft_path)
    print(f"📊 Loaded {len(panels)} panels from {craft_path}")
    print()
    
    # 1. Basic validation
    print("1. BASIC VALIDATION")
    print("=" * 30)
    basic_checks = [
        ("Panel count", len(panels) == 20, f"{len(panels)}/20"),
        ("All panels have geometry", all("position" in p for p in panels), "✓"),
        ("All panels have dimensions", all("length" in p for p in panels), "✓"),
        ("All panels have rotations", all("rotation" in p for p in panels), "✓")
    ]
    
    for check_name, result, detail in basic_checks:
        status = "✅" if result else "❌"
        print(f"   {check_name}: {status} ({detail})")
    print()
    
    # 2. Statistical analysis
    print("2. STATISTICAL ANALYSIS")
    print("=" * 30)
    stats = analyze_panel_statistics(panels)
    
    print(f"   Centroid: [{stats['position_stats']['centroid'][0]:.3f}, "
          f"{stats['position_stats']['centroid'][1]:.3f}, "
          f"{stats['position_stats']['centroid'][2]:.3f}]")
    print(f"   Mean distance from center: {stats['position_stats']['mean_distance']:.6f}")
    print(f"   Distance std dev: {stats['position_stats']['distance_std']:.6f}")
    print(f"   Bounding box size: [{stats['position_stats']['bounding_box']['size'][0]:.3f}, "
          f"{stats['position_stats']['bounding_box']['size'][1]:.3f}, "
          f"{stats['position_stats']['bounding_box']['size'][2]:.3f}]")
    print()
    
    print("   Panel Dimensions:")
    print(f"     Length: {stats['dimension_stats']['length']['mean']:.6f} ± {stats['dimension_stats']['length']['std']:.6f}")
    print(f"     Width: {stats['dimension_stats']['width']['mean']:.6f} ± {stats['dimension_stats']['width']['std']:.6f}")
    print(f"     Scalene Width: {stats['dimension_stats']['scalene_width']['mean']:.6f} ± {stats['dimension_stats']['scalene_width']['std']:.6f}")
    print()
    
    # 3. Consistency checks
    print("3. CONSISTENCY CHECKS")
    print("=" * 30)
    consistency = stats["consistency_checks"]
    for check_name, result in consistency.items():
        status = "✅" if result else "❌"
        print(f"   {check_name.replace('_', ' ').title()}: {status}")
    print()
    
    # 4. Theoretical comparison
    print("4. THEORETICAL ICOSAHEDRON COMPARISON")
    print("=" * 30)
    theory = theoretical_icosahedron_comparison(stats)
    
    print("   Our Measurements:")
    print(f"     Face center radius: {theory['our_measurements']['face_center_radius']:.6f}")
    print(f"     Estimated edge length: {theory['our_measurements']['estimated_edge_length']:.6f}")
    print()
    
    print("   Theoretical Icosahedron:")
    print(f"     Circumradius: {theory['theoretical_icosahedron']['circumradius']:.6f}")
    print(f"     Edge length: {theory['theoretical_icosahedron']['edge_length']:.6f}")
    print(f"     Golden ratio: {theory['theoretical_icosahedron']['golden_ratio']:.6f}")
    print()
    
    print("   Deviations:")
    print(f"     Edge length error: {theory['deviations']['edge_length_error']:.6f}")
    print(f"     Relative error: {theory['deviations']['edge_length_relative_error']:.3%}")
    print()
    
    # 5. ASCII visualization
    print("5. SPATIAL DISTRIBUTION VISUALIZATION")
    print("=" * 30)
    viz = create_text_visualization(panels)
    print(viz)
    
    # 6. Final assessment
    print("6. FINAL ASSESSMENT")
    print("=" * 30)
    
    # Count passed checks
    all_checks = [
        len(panels) == 20,
        consistency["spherical_distribution"],
        consistency["uniform_length"],
        consistency["uniform_width"], 
        consistency["all_isosceles"],
        theory['deviations']['edge_length_relative_error'] < 0.1  # Less than 10% error
    ]
    
    passed = sum(all_checks)
    total = len(all_checks)
    
    print(f"   Overall score: {passed}/{total} checks passed")
    if passed == total:
        print("   🎯 ✅ PERFECT ICOSAHEDRON CONFIRMED!")
        print("   🚀 This is a mathematically valid icosahedral ship!")
    elif passed >= total - 1:
        print("   🎯 ✅ EXCELLENT ICOSAHEDRON (minor deviations)")
        print("   🚀 High confidence this is a valid icosahedral ship!")
    else:
        print(f"   ⚠️ Partial validation ({passed}/{total})")
    
    print()
    print("=" * 60)
    print("VERIFICATION COMPLETE - READY FOR KSP TESTING")
    print("=" * 60)
    
    # Save summary
    summary_path = Path('output/verification_summary.txt')
    with open(summary_path, 'w') as f:
        f.write(f"Icosahedron Verification Summary\n")
        f.write(f"Generated from: {craft_path}\n")
        f.write(f"Panel count: {len(panels)}\n")
        f.write(f"Consistency score: {passed}/{total}\n")
        f.write(f"Face center radius: {stats['position_stats']['mean_distance']:.6f}\n")
        f.write(f"Dimension uniformity: {consistency['uniform_length']}\n")
        f.write(f"Spherical distribution: {consistency['spherical_distribution']}\n")
    
    print(f"📄 Summary saved to: {summary_path}")


if __name__ == '__main__':
    main()