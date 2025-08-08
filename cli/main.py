from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from core.importer import load_mesh
from core.orientation import pca_axes
from core.panels import Panel
from core.craft_writer import write_craft
from core.features import detect_ship_features
import trimesh


def merge_adjacent_panels(panels):
    """Simple quad merging: combine pairs of similar triangular panels into larger ones."""
    
    if len(panels) < 2:
        return panels
        
    merged = []
    used = set()
    
    for i, panel1 in enumerate(panels):
        if i in used:
            continue
            
        # Try to find a compatible adjacent panel
        best_match = None
        best_distance = float('inf')
        
        for j, panel2 in enumerate(panels[i+1:], i+1):
            if j in used:
                continue
                
            # Check if panels are close enough to be adjacent
            distance = np.linalg.norm(panel1.center - panel2.center)
            if distance > 5.0:  # Too far apart
                continue
                
            # Check if they have similar orientations (normals)
            normal1 = panel1.basis[:, 2]  # Z-axis is normal
            normal2 = panel2.basis[:, 2]
            normal_similarity = np.dot(normal1, normal2)
            
            if normal_similarity < 0.8:  # Not coplanar enough
                continue
                
            # Check if they're similar types and sizes
            if panel1.kind != panel2.kind:
                continue
                
            size_ratio = max(panel1.dims[0]/panel2.dims[0], panel2.dims[0]/panel1.dims[0])
            if size_ratio > 2.0:  # Too different in size
                continue
                
            if distance < best_distance:
                best_distance = distance
                best_match = j
        
        if best_match is not None:
            # Merge the two panels into a larger one
            panel2 = panels[best_match]
            
            # Create merged panel at midpoint with average properties
            merged_center = (panel1.center + panel2.center) / 2
            merged_basis = panel1.basis  # Use first panel's orientation
            
            # Make it larger to cover both original panels
            merged_length = max(panel1.dims[0], panel2.dims[0]) * 1.5
            merged_width = max(panel1.dims[1], panel2.dims[1]) * 1.5
            
            merged_panel = Panel(
                kind=panel1.kind,
                center=merged_center,
                basis=merged_basis,
                dims=(merged_length, merged_width, 0.0)
            )
            
            merged.append(merged_panel)
            used.add(i)
            used.add(best_match)
        else:
            # No suitable merge partner, keep original panel
            merged.append(panel1)
            used.add(i)
    
    return merged


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="SlopForge CLI")
    p.add_argument("--input", required=True, help="Path to OBJ/STL")
    p.add_argument("--output", required=True, help="Output .craft path")
    p.add_argument("--target-parts", type=int, default=100, help="Part budget")
    p.add_argument("--armor-type", default="Hull Steel")
    p.add_argument("--armor-thickness", type=float, default=25.0)
    return p.parse_args()


def main() -> None:
    args = parse_args()

    imp = load_mesh(args.input)
    axes = pca_axes(imp.mesh.vertices)
    
    print(f"Loaded mesh: {len(imp.mesh.vertices)} vertices, {len(imp.mesh.faces)} faces")
    
    # STEP 1: Intelligent mesh decimation to target triangle count
    # Account for symmetry doubling - aim for ~half the target since we'll mirror
    target_faces_pre_symmetry = max(10, args.target_parts // 2)
    print(f"Target parts: {args.target_parts} -> decimating to ~{target_faces_pre_symmetry} faces (accounting for symmetry doubling)")
    
    if len(imp.mesh.faces) > target_faces_pre_symmetry:
        # Try to get close to target, but decimation isn't exact
        decimated = imp.mesh.simplify_quadric_decimation(face_count=target_faces_pre_symmetry)
        actual_faces = len(decimated.faces)
        print(f"Decimated to {actual_faces} faces (target was {target_faces_pre_symmetry})")
        
        # If we got way more faces than expected, try a more aggressive reduction
        if actual_faces > target_faces_pre_symmetry * 1.5:
            print(f"First decimation too conservative, trying more aggressive reduction...")
            more_aggressive_target = max(10, target_faces_pre_symmetry // 2)
            decimated = imp.mesh.simplify_quadric_decimation(face_count=more_aggressive_target)
            print(f"Second decimation: {len(decimated.faces)} faces")
    else:
        decimated = imp.mesh
        print(f"Mesh already has {len(decimated.faces)} faces, no decimation needed")
    
    # STEP 2: Feature detection before further processing
    print(f"Ship axes - Length: {axes.length_axis}, Beam: {axes.beam_axis}, Height: {axes.height_axis}")
    
    features = detect_ship_features(decimated, axes)
    print(f"Detected features - Keel edges: {len(features.keel_edges)}, Sheer edges: {len(features.sheer_edges)}, Chine edges: {len(features.chine_edges)}")
    
    # STEP 3: Symmetry plane detection and face splitting  
    # For ships, we want bilateral symmetry across the beam axis (Y=0 typically)
    # Split faces by which side of the symmetry plane they're on
    centerline_faces = []
    port_faces = []
    starboard_faces = []
    
    symmetry_normal = axes.beam_axis  # beam axis is our symmetry normal
    symmetry_point = axes.centroid
    
    for i, face in enumerate(decimated.faces):
        verts = decimated.vertices[face]
        face_center = verts.mean(axis=0)
        
        # Distance from symmetry plane (negative = port, positive = starboard)
        distance_to_plane = np.dot(face_center - symmetry_point, symmetry_normal)
        
        if abs(distance_to_plane) < 0.1:  # Near centerline
            centerline_faces.append((i, face))
        elif distance_to_plane < 0:  # Port side
            port_faces.append((i, face))
        else:  # Starboard side  
            starboard_faces.append((i, face))
    
    print(f"Faces: {len(centerline_faces)} centerline, {len(port_faces)} port, {len(starboard_faces)} starboard")
    
    # STEP 4: Convert faces to panels (process port side + centerline)
    panels = []
    for side_name, face_list in [("centerline", centerline_faces), ("port", port_faces)]:
        for i, face in face_list:
            # Get triangle vertices
            verts = decimated.vertices[face]
            center = verts.mean(axis=0)
            
            # Calculate face normal and create basis (FIXED: ensure outward-pointing normals)
            v1, v2, v3 = verts
            edge1 = v2 - v1
            edge2 = v3 - v1
            normal = np.cross(edge1, edge2)
            normal = normal / np.linalg.norm(normal)
            
            # Ensure normal points outward from mesh center
            face_center = center
            mesh_center = decimated.centroid
            outward_direction = face_center - mesh_center
            if len(outward_direction) > 0 and np.linalg.norm(outward_direction) > 1e-6:
                outward_direction = outward_direction / np.linalg.norm(outward_direction)
                if np.dot(normal, outward_direction) < 0:
                    normal = -normal  # Flip normal to point outward
            
            # Create local coordinate system
            local_x = edge1 / np.linalg.norm(edge1)
            local_y = np.cross(normal, local_x)
            local_y = local_y / np.linalg.norm(local_y)
            basis = np.column_stack([local_x, local_y, normal])
            
            # Calculate triangle edge lengths for panel sizing
            edges = [
                np.linalg.norm(v2 - v1),
                np.linalg.norm(v3 - v2), 
                np.linalg.norm(v1 - v3)
            ]
            
            # Simple triangle classification
            edges_sorted = sorted(edges)
            max_edge = max(edges)
            min_edge = min(edges)
            
            # Smart panel classification:
            # - Square: for axis-aligned rectangular regions  
            # - Triangular: for everything else (using scalene triangles)
            
            # Check if face is axis-aligned for potential square panel
            abs_normal = np.abs(normal)
            max_normal_component = np.max(abs_normal)
            is_axis_aligned = max_normal_component > 0.95
            
            # Check if triangle is nearly equilateral (could be part of rectangular region)
            is_near_equilateral = (abs(edges_sorted[0] - edges_sorted[1]) < 0.05 * max_edge and 
                                 abs(edges_sorted[1] - edges_sorted[2]) < 0.05 * max_edge)
            
            if is_axis_aligned and is_near_equilateral:
                # Use square panel for axis-aligned rectangular regions
                kind = 'square'
                length = width = np.mean(edges)
                scalene_width = 0.0  # Not used for squares
            elif abs(edges_sorted[0] - edges_sorted[1]) < 0.1 * max_edge or abs(edges_sorted[1] - edges_sorted[2]) < 0.1 * max_edge:
                # Two similar edges -> "isosceles" triangle (but use scalene with equal widths)
                kind = 'isosceles'
                length = max_edge
                width = min_edge
                scalene_width = min_edge  # Same as width for isosceles triangles
            else:
                # All different -> full scalene triangle
                kind = 'scalene'
                length = edges_sorted[2]  # longest
                width = edges_sorted[1]   # middle
                scalene_width = edges_sorted[0]  # shortest
            
            panels.append(Panel(
                kind=kind,
                center=center,
                basis=basis,
                dims=(length, width, scalene_width)
            ))
    
    # STEP 5: Symmetry-aware quad merging BEFORE mirroring
    print(f"Before quad merging: {len(panels)} base panels")
    merged_panels = merge_adjacent_panels(panels)
    print(f"After quad merging: {len(merged_panels)} base panels ({len(panels) - len(merged_panels)} panels merged)")
    
    # STEP 6: Mirror port panels to create starboard side (maintaining symmetry)
    mirrored_panels = []
    centerline_panels = []
    port_panels = []
    
    for panel in merged_panels:
        distance_to_symmetry = np.dot(panel.center - symmetry_point, symmetry_normal)
        if abs(distance_to_symmetry) < 0.1:  # centerline panel
            centerline_panels.append(panel)
        else:  # port panel (since we only processed port + centerline)
            port_panels.append(panel)
            
            # Mirror this port panel to create starboard
            mirrored_center = panel.center - 2 * distance_to_symmetry * symmetry_normal
            
            # Mirror the basis (flip the symmetry axis component)
            mirrored_basis = panel.basis.copy()
            # Find which basis vector is most aligned with symmetry normal and flip it
            for j in range(3):
                if abs(np.dot(mirrored_basis[:, j], symmetry_normal)) > 0.5:
                    mirrored_basis[:, j] *= -1
                    break
            
            mirrored_panels.append(Panel(
                kind=panel.kind,
                center=mirrored_center,
                basis=mirrored_basis,
                dims=panel.dims
            ))
    
    # Combine: centerline + port + mirrored starboard
    all_panels = centerline_panels + port_panels + mirrored_panels
    
    print(f"Final symmetry: {len(centerline_panels)} centerline + {len(port_panels)} port + {len(mirrored_panels)} starboard = {len(all_panels)} total")
    
    print(f"Generated {len(panels)} base panels -> {len(all_panels)} total panels (with symmetry)")
    square_count = sum(1 for p in all_panels if p.kind == 'square')
    isosceles_count = sum(1 for p in all_panels if p.kind == 'isosceles')
    scalene_count = sum(1 for p in all_panels if p.kind == 'scalene')
    print(f"Panel types: {square_count} square, {isosceles_count} isosceles, {scalene_count} scalene")

    write_craft(all_panels, args.output, armor_thickness_mm=args.armor_thickness, armor_type=args.armor_type)
    print(f"Wrote craft: {args.output}")


if __name__ == "__main__":
    main()

