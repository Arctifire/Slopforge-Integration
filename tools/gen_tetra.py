from __future__ import annotations

import numpy as np
from pathlib import Path
from core.panels import Panel
from core.craft_writer import write_craft


def regular_tetrahedron(side: float = 1.0):
    # A simple regular tetra at convenient coordinates (one face roughly "up")
    # Vertices
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([side, 0.0, 0.0])
    c = np.array([side/2.0, (np.sqrt(3)/2.0)*side, 0.0])
    # Apex above centroid of base
    base_centroid = (a + b + c) / 3.0
    height = np.sqrt(2.0/3.0) * side
    d = base_centroid + np.array([0.0, 0.0, height])

    # Faces as triples of vertices
    faces = [
        (a, b, c),  # base
        (a, c, d),
        (c, b, d),
        (b, a, d),
    ]
    return faces


def make_panel_from_triangle(v1: np.ndarray, v2: np.ndarray, v3: np.ndarray) -> Panel:
    # Build consistent local frame
    center = (v1 + v2 + v3) / 3.0

    # Choose longest edge as base (left->right)
    edges = [(v1, v2), (v2, v3), (v3, v1)]
    lengths = [np.linalg.norm(p[1]-p[0]) for p in edges]
    base_idx = int(np.argmax(lengths))
    base_left, base_right = edges[base_idx]
    base_vec = base_right - base_left
    x_axis = base_vec / np.linalg.norm(base_vec)

    # Height direction: from base to apex projected perpendicularly
    apex = [v1, v2, v3][(base_idx + 2) % 3]
    apex_vec = apex - base_left
    y_raw = apex_vec - np.dot(apex_vec, x_axis) * x_axis
    y_axis = y_raw / np.linalg.norm(y_raw)

    # Normal
    z_axis = np.cross(x_axis, y_axis)
    z_axis = z_axis / np.linalg.norm(z_axis)

    basis = np.column_stack([x_axis, y_axis, z_axis])

    # Dimensions: Length=height, Width=left part of base, scaleneWidth=right part of base
    t = np.dot(apex - base_left, x_axis)
    total_base = np.linalg.norm(base_vec)
    left_len = t
    right_len = total_base - t
    height = np.linalg.norm(y_raw)

    verts = np.vstack([v1, v2, v3])
    return Panel(kind='scalene', center=center, basis=basis, dims=(height, left_len, right_len), vertices=verts)


def main():
    faces = regular_tetrahedron(side=1.0)
    panels = [make_panel_from_triangle(*tri) for tri in faces]
    out = Path('output/TETRA_AUTO.craft')
    write_craft(panels, out, apply_centering=False, apply_mapping=True, mapping_config_path='tools/panel_frame.json')
    print(f'Wrote {out}')


if __name__ == '__main__':
    main()

