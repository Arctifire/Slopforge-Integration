"""
Core mesh processing functionality for SlopForge.
This module contains the main pipeline logic that was previously in CLI.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple, Optional
import numpy as np
import trimesh

from .importer import load_mesh
from .orientation import pca_axes
from .features import detect_ship_features
from .panels import Panel
from .tri_to_panel import panel_from_triangle


@dataclass
class ProcessingOptions:
    """Options for mesh processing pipeline."""
    target_parts: int = 100
    symmetry_tolerance: float = 0.1
    merge_adjacent: bool = True
    apply_symmetry: bool = False  # ⚠️ LOCKED: DO NOT ENABLE - BREAKS ORIENTATIONS!
    verbose: bool = True


@dataclass
class ProcessingResult:
    """Result of mesh processing pipeline."""
    panels: List[Panel]
    stats: dict
    original_faces: int
    final_panels: int


def merge_adjacent_panels(panels: List[Panel]) -> List[Panel]:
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
            normal1 = panel1.basis[:, 1]  # Y-axis is normal for BD Armory
            normal2 = panel2.basis[:, 1]
            normal_similarity = np.dot(normal1, normal2)
            
            if normal_similarity < 0.8:  # Not coplanar enough
                continue
                
            # Check if they're similar types and sizes
            if (panel1.kind == panel2.kind and 
                abs(panel1.dims[0] - panel2.dims[0]) < 0.5 and  # Similar length
                abs(panel1.dims[1] - panel2.dims[1]) < 0.5):    # Similar width
                
                if distance < best_distance:
                    best_distance = distance
                    best_match = j
        
        if best_match is not None:
            # Merge these two panels into a larger one
            panel2 = panels[best_match]
            
            # Create merged panel centered between the two
            merged_center = (panel1.center + panel2.center) / 2
            merged_basis = panel1.basis  # Use first panel's orientation
            
            # Increase dimensions to encompass both panels
            merged_length = max(panel1.dims[0], panel2.dims[0]) * 1.2
            merged_width = max(panel1.dims[1], panel2.dims[1]) * 1.2
            merged_scalene_width = max(panel1.dims[2], panel2.dims[2]) * 1.2
            
            merged_panel = Panel(
                kind='square',  # Merged panels become squares
                center=merged_center,
                basis=merged_basis,
                dims=(merged_length, merged_width, merged_scalene_width)
            )
            
            merged.append(merged_panel)
            used.add(i)
            used.add(best_match)
        else:
            # No merge candidate, keep original panel
            merged.append(panel1)
            used.add(i)
    
    return merged


def process_mesh_to_panels(input_path: str, options: ProcessingOptions = None) -> ProcessingResult:
    """
    Main mesh processing pipeline - converts OBJ/STL to optimized BD panels.
    
    This is the core functionality that was previously in CLI main().
    """
    if options is None:
        options = ProcessingOptions()
    
    def log(msg: str):
        if options.verbose:
            print(msg)
    
    # STEP 1: Load mesh
    log(f"Loading mesh from: {input_path}")
    imp = load_mesh(input_path)
    axes = pca_axes(imp.mesh.vertices)
    
    log(f"Loaded mesh: {len(imp.mesh.vertices)} vertices, {len(imp.mesh.faces)} faces")
    original_faces = len(imp.mesh.faces)
    
    # STEP 2: Intelligent mesh decimation to target triangle count
    # Account for symmetry doubling - aim for ~half the target since we'll mirror
    target_faces_pre_symmetry = max(10, options.target_parts // 2)
    log(f"Target parts: {options.target_parts} -> decimating to ~{target_faces_pre_symmetry} faces (accounting for symmetry doubling)")
    
    if len(imp.mesh.faces) > target_faces_pre_symmetry:
        # Try to get close to target, but decimation isn't exact
        decimated = imp.mesh.simplify_quadric_decimation(face_count=target_faces_pre_symmetry)
        actual_faces = len(decimated.faces)
        log(f"Decimated to {actual_faces} faces (target was {target_faces_pre_symmetry})")
        
        # If we got way more faces than expected, try a more aggressive reduction
        if actual_faces > target_faces_pre_symmetry * 1.5:
            log(f"First decimation too conservative, trying more aggressive reduction...")
            more_aggressive_target = max(10, target_faces_pre_symmetry // 2)
            decimated = imp.mesh.simplify_quadric_decimation(face_count=more_aggressive_target)
            log(f"Second decimation: {len(decimated.faces)} faces")
    else:
        decimated = imp.mesh
        log(f"Mesh already has {len(decimated.faces)} faces, no decimation needed")
    
    # STEP 3: Feature detection
    log(f"Ship axes - Length: {axes.length_axis}, Beam: {axes.beam_axis}, Height: {axes.height_axis}")
    
    features = detect_ship_features(decimated, axes)
    log(f"Detected features - Keel edges: {len(features.keel_edges)}, Sheer edges: {len(features.sheer_edges)}, Chine edges: {len(features.chine_edges)}")
    
    # STEP 4: Symmetry plane detection and face splitting  
    # For ships, we want bilateral symmetry across the beam axis (Y=0 typically)
    # Split faces by which side of the symmetry plane they're on
    centerline_faces = []
    port_faces = []
    starboard_faces = []
    
    if options.apply_symmetry:
        symmetry_normal = axes.beam_axis  # beam axis is our symmetry normal
        symmetry_point = axes.centroid
        
        for i, face in enumerate(decimated.faces):
            verts = decimated.vertices[face]
            face_center = verts.mean(axis=0)
            
            # Distance from symmetry plane (negative = port, positive = starboard)
            distance_to_plane = np.dot(face_center - symmetry_point, symmetry_normal)
            
            if abs(distance_to_plane) < options.symmetry_tolerance:  # Near centerline
                centerline_faces.append((i, face))
            elif distance_to_plane < 0:  # Port side
                port_faces.append((i, face))
            else:  # Starboard side  
                starboard_faces.append((i, face))
        
        log(f"Faces: {len(centerline_faces)} centerline, {len(port_faces)} port, {len(starboard_faces)} starboard")
        face_lists = [("centerline", centerline_faces), ("port", port_faces)]
    else:
        # Process all faces without symmetry
        all_faces = [(i, face) for i, face in enumerate(decimated.faces)]
        face_lists = [("all", all_faces)]
        log(f"Processing {len(all_faces)} faces without symmetry")
    
    # STEP 5: Convert faces to panels using our improved tri_to_panel logic
    panels = []
    for side_name, face_list in face_lists:
        for i, face in face_list:
            # Get triangle vertices
            verts = decimated.vertices[face]
            v1, v2, v3 = verts
            
            try:
                # Use improved panel_from_triangle with proper outward hint
                triangle_center = (v1 + v2 + v3) / 3.0
                # Use original mesh centroid for consistent outward direction calculation
                mesh_center = imp.mesh.centroid  # Use original, not decimated centroid
                outward_hint = triangle_center + 0.1 * (triangle_center - mesh_center)
                
                panel = panel_from_triangle(v1, v2, v3, outward_hint, mesh_axes=axes)
                
                # Override the kind based on CLI's smart classification
                edges = [
                    np.linalg.norm(v2 - v1),
                    np.linalg.norm(v3 - v2), 
                    np.linalg.norm(v1 - v3)
                ]
                
                # Calculate face normal for axis alignment check
                edge1 = v2 - v1
                edge2 = v3 - v1
                normal = np.cross(edge1, edge2)
                normal = normal / np.linalg.norm(normal)
                
                # Smart panel classification from CLI
                edges_sorted = sorted(edges)
                max_edge = max(edges)
                min_edge = min(edges)
                
                # Check if face is axis-aligned for potential square panel
                abs_normal = np.abs(normal)
                max_normal_component = np.max(abs_normal)
                is_axis_aligned = max_normal_component > 0.95
                
                # Check if triangle is nearly equilateral
                is_near_equilateral = (abs(edges_sorted[0] - edges_sorted[1]) < 0.05 * max_edge and 
                                     abs(edges_sorted[1] - edges_sorted[2]) < 0.05 * max_edge)
                
                if is_axis_aligned and is_near_equilateral:
                    # Override to square panel
                    kind = 'square'
                elif abs(edges_sorted[0] - edges_sorted[1]) < 0.1 * max_edge or abs(edges_sorted[1] - edges_sorted[2]) < 0.1 * max_edge:
                    # Two similar edges -> "isosceles"
                    kind = 'isosceles'
                else:
                    # All different -> full scalene triangle
                    kind = 'scalene'
                
                # Update panel kind (keep the superior tri_to_panel dimensions)
                panel.kind = kind
                panels.append(panel)
                
            except Exception as e:
                log(f"Warning: Failed to convert face {i}: {e}")
                continue
    
    log(f"Converted {len(panels)} faces to panels")
    
    # STEP 6: Quad merging disabled per request — emit raw triangles only
    # if options.merge_adjacent:
    #     log(f"Before quad merging: {len(panels)} base panels")
    #     merged_panels = merge_adjacent_panels(panels)
    #     log(f"After quad merging: {len(merged_panels)} base panels ({len(panels) - len(merged_panels)} panels merged)")
    #     panels = merged_panels
    
    # STEP 7: Mirror port panels to create starboard side (maintaining symmetry)
    if options.apply_symmetry:
        mirrored_panels = []
        centerline_panels = []
        port_panels = []
        
        symmetry_normal = axes.beam_axis
        symmetry_point = axes.centroid
        
        for panel in panels:
            distance_to_symmetry = np.dot(panel.center - symmetry_point, symmetry_normal)
            if abs(distance_to_symmetry) < options.symmetry_tolerance:  # centerline panel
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
                
                mirrored_panel = Panel(
                    kind=panel.kind,
                    center=mirrored_center,
                    basis=mirrored_basis,
                    dims=panel.dims
                )
                mirrored_panels.append(mirrored_panel)
        
        # Combine: centerline + port + mirrored starboard
        all_panels = centerline_panels + port_panels + mirrored_panels
        
        log(f"Final symmetry: {len(centerline_panels)} centerline + {len(port_panels)} port + {len(mirrored_panels)} starboard = {len(all_panels)} total")
        panels = all_panels
    
    # Generate statistics
    square_count = sum(1 for p in panels if p.kind == 'square')
    isosceles_count = sum(1 for p in panels if p.kind == 'isosceles') 
    scalene_count = sum(1 for p in panels if p.kind == 'scalene')
    
    log(f"Panel types: {square_count} square, {isosceles_count} isosceles, {scalene_count} scalene")
    
    stats = {
        "square_count": square_count,
        "isosceles_count": isosceles_count,
        "scalene_count": scalene_count,
        "total_panels": len(panels),
        "decimation_ratio": len(decimated.faces) / original_faces if original_faces > 0 else 1.0,
        "feature_edges": {
            "keel": len(features.keel_edges),
            "sheer": len(features.sheer_edges), 
            "chines": len(features.chine_edges)
        }
    }
    
    return ProcessingResult(
        panels=panels,
        stats=stats,
        original_faces=original_faces,
        final_panels=len(panels)
    )