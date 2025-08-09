"""Triangle-to-panel conversion with consistent, deterministic basis construction.

This module provides the canonical triangle-to-panel conversion function that
ensures consistent geometry between generation and calibration.
"""
from __future__ import annotations

import numpy as np
from typing import Tuple
from .panels import Panel


def panel_from_triangle(v1: np.ndarray, v2: np.ndarray, v3: np.ndarray, 
                       outward_hint: np.ndarray) -> Panel:
    """Convert a triangle to a Panel with deterministic basis construction.
    
    Rules:
    1. Choose longest edge as base (deterministic tie-breaking)
    2. X-axis: base direction (left → right)  
    3. Y-axis: perpendicular height to apex (base → apex)
    4. Z-axis: outward normal (using outward_hint for direction)
    5. Right-handed coordinate system: Z = X × Y
    6. Dimensions: Length=height, Width=left_segment, scaleneWidth=right_segment
    
    Args:
        v1, v2, v3: Triangle vertices in world coordinates
        outward_hint: Point inside the mesh (e.g., centroid) for normal direction
        
    Returns:
        Panel with consistent basis and BD-compatible dimensions
    """
    # Validate inputs
    eps = 1e-12
    center = (v1 + v2 + v3) / 3.0
    
    # Choose longest edge as base (deterministic tie-breaking)
    edges = [(v1, v2, 0), (v2, v3, 1), (v3, v1, 2)]
    lengths = [np.linalg.norm(edge[1] - edge[0]) for edge in edges]
    
    # Find longest edge with deterministic tie-breaking
    max_length = max(lengths)
    longest_indices = [i for i, length in enumerate(lengths) if abs(length - max_length) < eps]
    
    # Additional tie-breaking: prefer edge with smallest vertex indices sum
    if len(longest_indices) > 1:
        def edge_priority(idx):
            edge_vertices = edges[idx][2]  # This is the edge index
            vertex_indices = [(0, 1), (1, 2), (2, 0)][edge_vertices]  # v1v2, v2v3, v3v1
            return sum(vertex_indices)
        
        base_idx = min(longest_indices, key=edge_priority)
    else:
        base_idx = longest_indices[0]
    
    base_left, base_right, _ = edges[base_idx]
    base_vec = base_right - base_left
    base_length = np.linalg.norm(base_vec)
    
    # Guard against degenerate triangles
    if base_length < eps:
        raise ValueError(f"Degenerate triangle: base length {base_length} < {eps}")
    
    # First calculate the triangle normal (this will be our Y-axis for BD Armory)
    edge1 = v2 - v1
    edge2 = v3 - v1
    normal = np.cross(edge1, edge2)
    normal = normal / np.linalg.norm(normal)
    
    # Ensure normal points outward (away from mesh interior)
    # outward_hint is a point OUTSIDE the mesh (extended from centroid through triangle)
    to_outward = outward_hint - center  # Vector FROM triangle TO hint (outward)
    if np.dot(normal, to_outward) < 0:
        normal = -normal
    
    # For BD Armory panels:
    # Y-axis: Normal to the panel (thickness direction)
    y_axis = normal
    
    # Z-axis: From apex toward base (along height of triangle)
    # Apex: the vertex not on the base edge
    apex = [v1, v2, v3][(base_idx + 2) % 3]
    base_center = (base_left + base_right) / 2.0
    z_axis = base_center - apex  # From apex to base
    z_axis = z_axis / np.linalg.norm(z_axis)
    
    # X-axis: Perpendicular to both Y and Z (along base width)
    x_axis = np.cross(y_axis, z_axis)
    x_axis = x_axis / np.linalg.norm(x_axis)
    
    # Calculate height for dimension purposes
    # Project apex onto base line to find the perpendicular height
    apex_to_base = apex - base_left
    projection_on_base = np.dot(apex_to_base, base_vec/base_length) * (base_vec/base_length)
    height_vector = apex_to_base - projection_on_base
    height = np.linalg.norm(height_vector)
    
    if height < eps:
        raise ValueError(f"Degenerate triangle: height {height} < {eps}")
    
    # Construct orthonormal basis matrix
    basis = np.column_stack([x_axis, y_axis, z_axis])
    
    # Verify orthonormality (debugging aid)
    if abs(np.linalg.det(basis) - 1.0) > eps:
        raise ValueError(f"Non-orthonormal basis: det={np.linalg.det(basis)}")
    
    # Calculate BD dimensions using "two right triangles" concept
    # Project apex onto base to find foot position
    base_dir = base_vec / base_length
    t = np.dot(apex - base_left, base_dir)  # foot parameter along base
    
    # Clamp t to ensure foot stays within base segment
    t = max(0.0, min(base_length, t))
    
    # Split base into left and right segments
    left_segment = t
    right_segment = base_length - t
    
    # Validate final results
    assert abs(left_segment + right_segment - base_length) < eps, f"Segment sum {left_segment + right_segment} != base length {base_length}"
    assert left_segment >= -eps, f"Negative left segment: {left_segment}"
    assert right_segment >= -eps, f"Negative right segment: {right_segment}"
    assert height > eps, f"Zero height: {height}"
    
    # Clamp segments to [0, base_length] if needed due to numerical precision
    if left_segment < 0:
        right_segment += left_segment  # compensate
        left_segment = 0
    if right_segment < 0:
        left_segment += right_segment  # compensate
        right_segment = 0
    
    # Renormalize to ensure exact sum
    total_seg = left_segment + right_segment
    if total_seg > eps:
        scale = base_length / total_seg
        left_segment *= scale
        right_segment *= scale
    
    # Final validation
    assert abs(left_segment + right_segment - base_length) < eps
    
    # Store original vertices for reference
    vertices = np.vstack([v1, v2, v3])
    
    # Always use scalene mode since it can represent both isosceles and scalene
    # For isosceles: left_segment ≈ right_segment  
    # For scalene: left_segment ≠ right_segment
    # BD Armory panel center: halfway between base center and apex
    # This is where the left/right widths meet and middle of height
    bd_center = (base_center + apex) / 2.0
    
    panel = Panel(
        kind='scalene',  # Always scalene - the most flexible mode
        center=bd_center,  # BD Armory pivot: middle of height, where widths meet
        basis=basis,
        dims=(height, left_segment, right_segment),  # Length, Width, scaleneWidth
        vertices=vertices
    )
    
    # Validate panel is reasonable
    if not validate_panel_dimensions(panel, eps):
        raise ValueError(f"Invalid panel dimensions: {panel.dims}")
    
    return panel


def validate_panel_dimensions(panel: Panel, eps: float = 1e-6) -> bool:
    """Validate that panel dimensions are physically reasonable."""
    length, width, scalene_width = panel.dims
    
    # All dimensions must be positive
    if length <= eps or width <= eps or scalene_width <= eps:
        return False
    
    # For scalene triangles, ensure segments make sense
    if panel.kind == 'scalene':
        # Base length should equal sum of segments
        base_length = width + scalene_width
        if base_length <= eps:
            return False
    
    return True


def compute_triangle_area(v1: np.ndarray, v2: np.ndarray, v3: np.ndarray) -> float:
    """Compute triangle area using cross product."""
    return 0.5 * np.linalg.norm(np.cross(v2 - v1, v3 - v1))


def triangle_aspect_ratio(v1: np.ndarray, v2: np.ndarray, v3: np.ndarray) -> float:
    """Compute triangle aspect ratio (longest_edge / shortest_edge)."""
    edges = [np.linalg.norm(v2 - v1), np.linalg.norm(v3 - v2), np.linalg.norm(v1 - v3)]
    return max(edges) / max(min(edges), 1e-12)