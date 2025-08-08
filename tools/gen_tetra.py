from __future__ import annotations

import numpy as np
from pathlib import Path
from core.panels import Panel
from core.craft_writer import write_craft
from core.tri_to_panel import panel_from_triangle
from tools.verify_craft import parse_craft, _parse_vector as parse_vec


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
    tetra_centroid = (a + b + c + d) / 4.0
    return faces, tetra_centroid


# Removed: make_panel_from_triangle (now using unified core.tri_to_panel.panel_from_triangle)


def main():
    faces, centroid = regular_tetrahedron(side=1.0)
    panels = [panel_from_triangle(tri[0], tri[1], tri[2], centroid) for tri in faces]

    # Align our synthetic tetra centers/bases to the reference craft via similarity transform
    ref = parse_craft(Path('TetrahedronPERFECT.craft'))
    ref_parts = [n for n in ref.root.children if n.name == 'PART' and n.kv.get('part', [''])[0].startswith('BD.PanelArmorIsoTri_')]
    ref_centers = []
    for p in ref_parts:
        pos = parse_vec(p.kv.get('pos', [None])[0])
        if pos and len(pos) == 3:
            ref_centers.append(np.array(pos, dtype=float))
    if len(ref_centers) == 4:
        our_centers = [np.array(panel.center, dtype=float) + np.array([0.0, 10.0, 0.0]) for panel in panels]
        ref_centers_arr = np.stack(ref_centers, axis=0)
        our_centers_arr = np.stack(our_centers, axis=0)
        # map indices by nearest
        used = set()
        mapping = []
        for i in range(4):
            pi = our_centers_arr[i]
            best_j = None
            best_d = 1e9
            for j in range(4):
                if j in used:
                    continue
                d = np.linalg.norm(pi - ref_centers_arr[j])
                if d < best_d:
                    best_d = d
                    best_j = j
            used.add(best_j)
            mapping.append((i, best_j))
        P = np.stack([our_centers_arr[i] for (i, _) in mapping], axis=0)
        Q = np.stack([ref_centers_arr[j] for (_, j) in mapping], axis=0)
        Pc = P.mean(axis=0)
        Qc = Q.mean(axis=0)
        P0 = P - Pc
        Q0 = Q - Qc
        s = np.sqrt((Q0**2).sum() / max((P0**2).sum(), 1e-12))
        H = P0.T @ Q0
        U, _, Vt = np.linalg.svd(H)
        R = U @ Vt
        if np.linalg.det(R) < 0:
            U[:, -1] *= -1
            R = U @ Vt
        t = Qc - s * (R @ Pc)
        # apply to panels
        for panel in panels:
            c_world = np.array(panel.center, dtype=float) + np.array([0.0, 10.0, 0.0])
            c_aligned = s * (R @ c_world) + t
            panel.center = c_aligned - np.array([0.0, 10.0, 0.0])
            panel.basis = (R @ panel.basis)
    out = Path('output/TETRA_AUTO.craft')
    write_craft(panels, out, apply_centering=False, apply_mapping=True, mapping_config_path='tools/panel_frame.json')
    print(f'Wrote {out}')


if __name__ == '__main__':
    main()

