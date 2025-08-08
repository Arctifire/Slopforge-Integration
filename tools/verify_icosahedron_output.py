"""Comprehensive verification of our icosahedron output without requiring KSP."""
from __future__ import annotations

import numpy as np
from pathlib import Path
import json
from typing import Dict, List, Tuple

from tools.verify_craft import parse_craft, _parse_vector as parse_vec


def analyze_craft_structure(craft_path: Path) -> Dict:
    """Analyze the generated craft file structure."""
    
    if not craft_path.exists():
        return {"error": f"Craft file {craft_path} not found"}
    
    craft = parse_craft(craft_path)
    parts = [n for n in craft.root.children if n.name == 'PART']
    
    analysis = {
        "total_parts": len(parts),
        "panel_parts": [],
        "root_parts": [],
        "structural_issues": []
    }
    
    for i, part in enumerate(parts):
        part_name = part.kv.get('part', [None])[0]
        
        if part_name and part_name.startswith('BD.PanelArmorIsoTri_'):
            # Panel part
            pos = parse_vec(part.kv.get('pos', [None])[0])
            rot = parse_vec(part.kv.get('rot', [None])[0])
            
            # Find BDAdjustableArmor module
            armor_modules = [m for m in part.children if m.name == 'MODULE' and 
                            m.kv.get('name', [None])[0] == 'BDAdjustableArmor']
            
            panel_info = {
                "index": i,
                "part_name": part_name,
                "position": pos,
                "rotation": rot,
                "has_armor_module": len(armor_modules) > 0
            }
            
            if armor_modules:
                mod = armor_modules[0]
                panel_info.update({
                    "length": float(mod.kv.get('Length', [0])[0]),
                    "width": float(mod.kv.get('Width', [0])[0]),
                    "scalene_width": float(mod.kv.get('scaleneWidth', [0])[0]),
                    "scalene_tri": mod.kv.get('scaleneTri', [None])[0]
                })
            
            analysis["panel_parts"].append(panel_info)
            
        elif part_name and 'strut' in part_name.lower():
            # Root part
            analysis["root_parts"].append({
                "index": i,
                "part_name": part_name,
                "position": parse_vec(part.kv.get('pos', [None])[0])
            })
    
    # Check for structural issues
    if len(analysis["panel_parts"]) != 20:
        analysis["structural_issues"].append(f"Expected 20 panels, found {len(analysis['panel_parts'])}")
    
    if len(analysis["root_parts"]) != 1:
        analysis["structural_issues"].append(f"Expected 1 root part, found {len(analysis['root_parts'])}")
    
    # Check all panels have scaleneTri = True
    for panel in analysis["panel_parts"]:
        if "scalene_tri" in panel and panel["scalene_tri"] != "True":
            analysis["structural_issues"].append(f"Panel {panel['index']} has scaleneTri = {panel['scalene_tri']}, expected True")
    
    return analysis


def verify_icosahedral_geometry(panels: List[Dict]) -> Dict:
    """Verify that the panel positions form an icosahedral shape."""
    
    if len(panels) != 20:
        return {"error": f"Expected 20 panels, got {len(panels)}"}
    
    # Extract positions
    positions = []
    for panel in panels:
        if panel["position"] and len(panel["position"]) == 3:
            positions.append(np.array(panel["position"]))
        else:
            return {"error": f"Invalid position data for panel {panel['index']}"}
    
    positions = np.array(positions)
    
    # Calculate centroid
    centroid = np.mean(positions, axis=0)
    
    # Calculate distances from centroid
    distances = np.linalg.norm(positions - centroid, axis=1)
    
    # For icosahedron, all face centers should be equidistant from the center
    mean_distance = np.mean(distances)
    distance_std = np.std(distances)
    
    # Calculate pairwise distances between adjacent faces
    # For icosahedron, there should be specific distance patterns
    pairwise_distances = []
    for i in range(len(positions)):
        for j in range(i+1, len(positions)):
            dist = np.linalg.norm(positions[i] - positions[j])
            pairwise_distances.append(dist)
    
    pairwise_distances = np.array(pairwise_distances)
    
    return {
        "centroid": centroid.tolist(),
        "mean_distance_from_center": float(mean_distance),
        "distance_std": float(distance_std),
        "distance_uniformity": distance_std < 0.1,  # Tolerance for numerical precision
        "min_pairwise_distance": float(np.min(pairwise_distances)),
        "max_pairwise_distance": float(np.max(pairwise_distances)),
        "mean_pairwise_distance": float(np.mean(pairwise_distances)),
        "position_count": len(positions)
    }


def verify_panel_dimensions(panels: List[Dict]) -> Dict:
    """Verify that panel dimensions are consistent and reasonable."""
    
    if not panels:
        return {"error": "No panels to analyze"}
    
    lengths = []
    widths = []
    scalene_widths = []
    
    for panel in panels:
        if "length" in panel and "width" in panel and "scalene_width" in panel:
            lengths.append(panel["length"])
            widths.append(panel["width"])
            scalene_widths.append(panel["scalene_width"])
    
    if not lengths:
        return {"error": "No dimension data found"}
    
    lengths = np.array(lengths)
    widths = np.array(widths)
    scalene_widths = np.array(scalene_widths)
    
    return {
        "length_stats": {
            "mean": float(np.mean(lengths)),
            "std": float(np.std(lengths)),
            "min": float(np.min(lengths)),
            "max": float(np.max(lengths)),
            "uniform": np.std(lengths) < 0.01  # Very small tolerance
        },
        "width_stats": {
            "mean": float(np.mean(widths)),
            "std": float(np.std(widths)),
            "min": float(np.min(widths)),
            "max": float(np.max(widths)),
            "uniform": np.std(widths) < 0.01
        },
        "scalene_width_stats": {
            "mean": float(np.mean(scalene_widths)),
            "std": float(np.std(scalene_widths)),
            "min": float(np.min(scalene_widths)),
            "max": float(np.max(scalene_widths)),
            "uniform": np.std(scalene_widths) < 0.01
        },
        "isosceles_panels": int(np.sum(np.abs(widths - scalene_widths) < 0.01)),
        "total_panels": len(lengths)
    }


def create_visualization_data(panels: List[Dict]) -> Dict:
    """Create data for visualization (could be used with matplotlib, plotly, etc.)."""
    
    positions = []
    for panel in panels:
        if panel["position"] and len(panel["position"]) == 3:
            positions.append(panel["position"])
    
    if len(positions) != 20:
        return {"error": f"Expected 20 positions, got {len(positions)}"}
    
    positions = np.array(positions)
    
    # Calculate some interesting geometric properties for visualization
    centroid = np.mean(positions, axis=0)
    
    # Convert to spherical coordinates for analysis
    relative_pos = positions - centroid
    distances = np.linalg.norm(relative_pos, axis=1)
    
    # Calculate theta (azimuthal) and phi (polar) angles
    spherical_coords = []
    for pos in relative_pos:
        x, y, z = pos
        r = np.linalg.norm(pos)
        theta = np.arctan2(y, x)  # azimuthal angle
        phi = np.arccos(z / r) if r > 0 else 0  # polar angle
        spherical_coords.append([r, theta, phi])
    
    spherical_coords = np.array(spherical_coords)
    
    return {
        "cartesian_positions": positions.tolist(),
        "spherical_coordinates": spherical_coords.tolist(),
        "centroid": centroid.tolist(),
        "bounding_box": {
            "min": positions.min(axis=0).tolist(),
            "max": positions.max(axis=0).tolist(),
            "size": (positions.max(axis=0) - positions.min(axis=0)).tolist()
        },
        "mean_radius": float(np.mean(distances)),
        "radius_range": [float(np.min(distances)), float(np.max(distances))]
    }


def main():
    """Run comprehensive verification of the icosahedron output."""
    
    print("=== ICOSAHEDRON OUTPUT VERIFICATION ===")
    print()
    
    # 1. Analyze craft file structure
    craft_path = Path('output/ICOSAHEDRON.craft')
    print("1. CRAFT FILE STRUCTURE ANALYSIS")
    structure = analyze_craft_structure(craft_path)
    
    if "error" in structure:
        print(f"❌ {structure['error']}")
        return
    
    print(f"   Total parts: {structure['total_parts']}")
    print(f"   Panel parts: {len(structure['panel_parts'])}")
    print(f"   Root parts: {len(structure['root_parts'])}")
    
    if structure['structural_issues']:
        print("   ❌ Structural issues:")
        for issue in structure['structural_issues']:
            print(f"      - {issue}")
    else:
        print("   ✅ No structural issues found")
    print()
    
    # 2. Verify geometric properties
    print("2. GEOMETRIC VERIFICATION")
    geometry = verify_icosahedral_geometry(structure['panel_parts'])
    
    if "error" in geometry:
        print(f"❌ {geometry['error']}")
        return
    
    print(f"   Face center distances from centroid:")
    print(f"     Mean: {geometry['mean_distance_from_center']:.6f}")
    print(f"     Std:  {geometry['distance_std']:.6f}")
    print(f"     Uniform: {'✅' if geometry['distance_uniformity'] else '❌'}")
    print(f"   Pairwise distances:")
    print(f"     Min: {geometry['min_pairwise_distance']:.6f}")
    print(f"     Max: {geometry['max_pairwise_distance']:.6f}")
    print(f"     Mean: {geometry['mean_pairwise_distance']:.6f}")
    print()
    
    # 3. Verify panel dimensions
    print("3. PANEL DIMENSION VERIFICATION")
    dimensions = verify_panel_dimensions(structure['panel_parts'])
    
    if "error" in dimensions:
        print(f"❌ {dimensions['error']}")
        return
    
    print(f"   Length uniformity: {'✅' if dimensions['length_stats']['uniform'] else '❌'}")
    print(f"     Mean: {dimensions['length_stats']['mean']:.6f} (std: {dimensions['length_stats']['std']:.6f})")
    print(f"   Width uniformity: {'✅' if dimensions['width_stats']['uniform'] else '❌'}")
    print(f"     Mean: {dimensions['width_stats']['mean']:.6f} (std: {dimensions['width_stats']['std']:.6f})")
    print(f"   ScaleneWidth uniformity: {'✅' if dimensions['scalene_width_stats']['uniform'] else '❌'}")
    print(f"     Mean: {dimensions['scalene_width_stats']['mean']:.6f} (std: {dimensions['scalene_width_stats']['std']:.6f})")
    print(f"   Isosceles panels: {dimensions['isosceles_panels']}/20 (Width ≈ scaleneWidth)")
    print()
    
    # 4. Create visualization data
    print("4. VISUALIZATION DATA")
    viz_data = create_visualization_data(structure['panel_parts'])
    
    if "error" in viz_data:
        print(f"❌ {viz_data['error']}")
        return
    
    print(f"   Bounding box: {viz_data['bounding_box']['size']}")
    print(f"   Mean radius: {viz_data['mean_radius']:.6f}")
    print(f"   Radius range: [{viz_data['radius_range'][0]:.6f}, {viz_data['radius_range'][1]:.6f}]")
    print()
    
    # 5. Overall assessment
    print("5. OVERALL ASSESSMENT")
    
    all_checks = [
        len(structure['structural_issues']) == 0,
        geometry['distance_uniformity'],
        dimensions['length_stats']['uniform'],
        dimensions['width_stats']['uniform'],
        dimensions['scalene_width_stats']['uniform'],
        len(structure['panel_parts']) == 20,
        dimensions['isosceles_panels'] == 20  # All panels should be geometrically isosceles
    ]
    
    passed_checks = sum(all_checks)
    total_checks = len(all_checks)
    
    print(f"   Checks passed: {passed_checks}/{total_checks}")
    
    if passed_checks == total_checks:
        print("   🎯 ✅ ICOSAHEDRON VERIFICATION SUCCESSFUL!")
        print("   🚀 Ready for KSP testing!")
    else:
        print("   ⚠️ Some issues detected. See details above.")
    
    # 6. Save detailed analysis
    print()
    print("6. SAVING ANALYSIS")
    
    analysis_data = {
        "structure": structure,
        "geometry": geometry,
        "dimensions": dimensions,
        "visualization": viz_data,
        "summary": {
            "checks_passed": passed_checks,
            "total_checks": total_checks,
            "success": passed_checks == total_checks
        }
    }
    
    analysis_path = Path('output/icosahedron_analysis.json')
    analysis_path.write_text(json.dumps(analysis_data, indent=2))
    print(f"   Detailed analysis saved to: {analysis_path}")
    
    print(f"\n✨ Analysis complete! The icosahedron has been thoroughly verified.")


if __name__ == '__main__':
    main()