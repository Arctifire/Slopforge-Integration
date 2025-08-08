from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import List, Tuple

import numpy as np

from tools.verify_craft import parse_craft, _parse_vector as parse_vec
from core.panels import Panel, quaternion_from_basis


def quat_xyzw_from_basis(basis: np.ndarray) -> Tuple[float, float, float, float]:
    w, x, y, z = quaternion_from_basis(basis)
    return (x, y, z, w)


def quat_angle_deg(q1: Tuple[float, float, float, float], q2: Tuple[float, float, float, float]) -> float:
    # normalized absolute dot product
    def norm(q):
        x, y, z, w = q
        m = math.sqrt(x*x + y*y + z*z + w*w)
        if m == 0:
            return (0.0, 0.0, 0.0, 1.0)
        return (x/m, y/m, z/m, w/m)

    a = norm(q1)
    b = norm(q2)
    dot = abs(a[0]*b[0] + a[1]*b[1] + a[2]*b[2] + a[3]*b[3])
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def regular_tetrahedron(side: float = 1.0):
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([side, 0.0, 0.0])
    c = np.array([side/2.0, (np.sqrt(3)/2.0)*side, 0.0])
    base_centroid = (a + b + c) / 3.0
    height = np.sqrt(2.0/3.0) * side
    d = base_centroid + np.array([0.0, 0.0, height])
    faces = [
        (a, b, c),
        (a, c, d),
        (c, b, d),
        (b, a, d),
    ]
    return faces


def make_panel_basis(v1: np.ndarray, v2: np.ndarray, v3: np.ndarray) -> np.ndarray:
    edges = [(v1, v2), (v2, v3), (v3, v1)]
    lengths = [np.linalg.norm(p[1]-p[0]) for p in edges]
    base_idx = int(np.argmax(lengths))
    base_left, base_right = edges[base_idx]
    base_vec = base_right - base_left
    x_axis = base_vec / np.linalg.norm(base_vec)
    apex = [v1, v2, v3][(base_idx + 2) % 3]
    apex_vec = apex - base_left
    y_raw = apex_vec - np.dot(apex_vec, x_axis) * x_axis
    y_axis = y_raw / np.linalg.norm(y_raw)
    z_axis = np.cross(x_axis, y_axis)
    z_axis = z_axis / np.linalg.norm(z_axis)
    return np.column_stack([x_axis, y_axis, z_axis])


def signed_permutation_matrices() -> List[np.ndarray]:
    mats: List[np.ndarray] = []
    for perm in itertools.permutations(range(3)):
        P = np.zeros((3, 3))
        for i, j in enumerate(perm):
            P[i, j] = 1.0
        parity = (0 if (perm in [(0, 1, 2), (1, 2, 0), (2, 0, 1)]) else 1)
        # all sign combos with determinant +1: sign_product == (-1)^parity
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    S = np.diag([sx, sy, sz]) @ P
                    if round(np.linalg.det(S)) == 1:
                        mats.append(S)
    # remove duplicates
    uniq = []
    seen = set()
    for M in mats:
        key = tuple(np.round(M.flatten(), 0).astype(int).tolist())
        if key not in seen:
            seen.add(key)
            uniq.append(M)
    return uniq


def main() -> None:
    ref_path = Path('TetrahedronPERFECT.craft')
    if not ref_path.exists():
        print('Missing TetrahedronPERFECT.craft; cannot fit S')
        return

    ref = parse_craft(ref_path)
    parts = [n for n in ref.root.children if n.name == 'PART']
    # Pull expected quats for BD panels only
    ref_quats: List[Tuple[float, float, float, float]] = []
    ref_pos: List[Tuple[float, float, float]] = []
    for p in parts:
        pv = p.kv.get('part', [None])[0]
        if pv and pv.startswith('BD.PanelArmorIsoTri_'):
            q = parse_vec(p.kv.get('rot', [None])[0])
            pos = parse_vec(p.kv.get('pos', [None])[0])
            if q and len(q) == 4 and pos and len(pos) == 3:
                ref_quats.append(tuple(q))
                ref_pos.append(tuple(pos))

    # Build our local bases for the same tetra geometry
    faces = regular_tetrahedron(1.0)
    bases = [make_panel_basis(*tri) for tri in faces]

    # Evaluate all S
    best_err = 1e9
    best_S = None
    candidates = signed_permutation_matrices()
    for S in candidates:
        # Compute our 4 quats
        q_mapped = [quat_xyzw_from_basis(B @ S) for B in bases]
        # Greedy match to reference by smallest angle
        used = set()
        errs = []
        for rq in ref_quats:
            best_j = None
            best_a = 1e9
            for j, q in enumerate(q_mapped):
                if j in used:
                    continue
                a = quat_angle_deg(q, rq)
                if a < best_a:
                    best_a = a
                    best_j = j
            if best_j is not None:
                used.add(best_j)
                errs.append(best_a)
        if errs:
            mean_err = float(np.mean(errs))
            if mean_err < best_err:
                best_err = mean_err
                best_S = S.copy()

    if best_S is None:
        print('Failed to fit S')
        return

    cfg_path = Path('tools/panel_frame.json')
    try:
        cfg = json.loads(cfg_path.read_text())
    except Exception:
        cfg = {}
    cfg['S'] = best_S.tolist()
    # keep other fields as-is
    cfg_path.write_text(json.dumps(cfg, indent=2))
    print('Wrote best S with mean error deg =', best_err)


if __name__ == '__main__':
    main()

