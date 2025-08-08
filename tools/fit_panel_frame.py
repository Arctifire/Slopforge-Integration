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

    # Load existing config (if any)
    cfg_path = Path('tools/panel_frame.json')
    try:
        cfg = json.loads(cfg_path.read_text())
    except Exception:
        cfg = {}

    # Build mapping between our generated centers and reference positions (nearest)
    root_offset = np.array([0.0, 10.0, 0.0])
    centers = [((tri[0] + tri[1] + tri[2]) / 3.0) + root_offset for tri in faces]
    used = set()
    mapping: List[Tuple[int, int]] = []
    for i, c in enumerate(centers):
        best_j = None
        best_d = 1e9
        for j, rp in enumerate(ref_pos):
            if j in used:
                continue
            d = np.linalg.norm(c - np.array(rp))
            if d < best_d:
                best_d = d
                best_j = j
        if best_j is not None:
            used.add(best_j)
            mapping.append((i, best_j))

    # Helper: quaternion (xyzw) to rotation matrix
    def quat_to_R(q: Tuple[float, float, float, float]) -> np.ndarray:
        x, y, z, w = q
        return np.array([
            [1 - 2*(y*y + z*z), 2*(x*y - z*w),       2*(x*z + y*w)],
            [2*(x*y + z*w),       1 - 2*(x*x + z*z), 2*(y*z - x*w)],
            [2*(x*z - y*w),       2*(y*z + x*w),     1 - 2*(x*x + y*y)]
        ], dtype=float)

    # Quaternion helpers (xyzw)
    def quat_inv(q: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        x,y,z,w = q
        return (-x, -y, -z, w)

    def quat_mul(q1: Tuple[float, float, float, float], q2: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        x1,y1,z1,w1 = q1; x2,y2,z2,w2 = q2
        x = w1*x2 + x1*w2 + y1*z2 - z1*y2
        y = w1*y2 - x1*z2 + y1*w2 + z1*x2
        z = w1*z2 + x1*y2 - y1*x2 + z1*w2
        w = w1*w2 - x1*x2 - y1*y2 - z1*z2
        m = math.sqrt(x*x+y*y+z*z+w*w)
        return (x/m,y/m,z/m,w/m)

    def quat_avg_markley(quats: List[Tuple[float, float, float, float]]) -> Tuple[float, float, float, float]:
        # Align signs to first quaternion
        q0 = quats[0]
        Q = np.zeros((4,4))
        for q in quats:
            if q0[0]*q[0] + q0[1]*q[1] + q0[2]*q[2] + q0[3]*q[3] < 0:
                q = (-q[0], -q[1], -q[2], -q[3])
            v = np.array(q, dtype=float).reshape(4,1)
            Q += v @ v.T
        vals, vecs = np.linalg.eigh(Q)
        q = vecs[:, np.argmax(vals)]
        q = q / np.linalg.norm(q)
        return (float(q[0]), float(q[1]), float(q[2]), float(q[3]))

    # Search over S; for each, compute per-face delta quats and average to Q_post
    best_S = None
    best_Q = (0.0,0.0,0.0,1.0)
    best_mean = 1e9
    for S in signed_permutation_matrices():
        q_base = [quat_xyzw_from_basis(B @ S) for B in bases]
        deltas = [quat_mul(ref_quats[j], quat_inv(q_base[i])) for (i,j) in mapping]
        Qpost = quat_avg_markley(deltas)
        errs = []
        for (i,j) in mapping:
            q_pred = quat_mul(q_base[i], Qpost)
            errs.append(quat_angle_deg(q_pred, ref_quats[j]))
        mean_err = float(np.mean(errs)) if errs else 1e9
        if mean_err < best_mean:
            best_mean = mean_err
            best_S = S
            best_Q = Qpost

    # Derive simple dim scales by comparing our raw dims to reference BDAdjustableArmor
    # Parse reference dims
    ref_dims: List[Tuple[float, float, float]] = []
    for p in parts:
        pv = p.kv.get('part', [None])[0]
        if pv and pv.startswith('BD.PanelArmorIsoTri_'):
            mod = None
            for m in p.children:
                if m.name == 'MODULE' and m.kv.get('name', [None])[0] == 'BDAdjustableArmor':
                    mod = m
                    break
            if mod:
                def g(key, default=0.0):
                    v = mod.kv.get(key, [None])[0]
                    try:
                        return float(v) if v is not None else default
                    except Exception:
                        return default
                ref_dims.append((g('Length', 0.0), g('Width', 0.0), g('scaleneWidth', 0.0)))

    length_scales = []
    width_scales = []
    scalene_scales = []
    for (i, j) in mapping:
        v1, v2, v3 = faces[i]
        edges = [(v1, v2), (v2, v3), (v3, v1)]
        lens = [np.linalg.norm(p[1]-p[0]) for p in edges]
        base_idx = int(np.argmax(lens))
        base_left, base_right = edges[base_idx]
        base_vec = base_right - base_left
        x_axis = base_vec / np.linalg.norm(base_vec)
        apex = [v1, v2, v3][(base_idx + 2) % 3]
        apex_vec = apex - base_left
        y_raw = apex_vec - np.dot(apex_vec, x_axis) * x_axis
        height = np.linalg.norm(y_raw)
        t = np.dot(apex - base_left, x_axis)
        left_len = t
        right_len = np.linalg.norm(base_vec) - t
        if j < len(ref_dims):
            Lr, Wr, Sr = ref_dims[j]
            if height > 1e-8 and Lr > 0:
                length_scales.append(Lr / height)
            if left_len > 1e-8 and Wr > 0:
                width_scales.append(Wr / left_len)
            if right_len > 1e-8 and Sr > 0:
                scalene_scales.append(Sr / right_len)

    # Update config: best S and analytic Q_post; clear M/origin_local
    cfg['S'] = best_S.tolist() if best_S is not None else [[1,0,0],[0,1,0],[0,0,1]]
    cfg['Q_post'] = [float(best_Q[0]), float(best_Q[1]), float(best_Q[2]), float(best_Q[3])]
    cfg.pop('M', None)
    cfg.pop('origin_local', None)
    if length_scales:
        cfg.setdefault('dim_scale', {})['length'] = float(np.mean(length_scales))
    if width_scales:
        cfg.setdefault('dim_scale', {})['width'] = float(np.mean(width_scales))
    if scalene_scales:
        cfg.setdefault('dim_scale', {})['scaleneWidth'] = float(np.mean(scalene_scales))

    cfg_path.write_text(json.dumps(cfg, indent=2))
    print('Fitted S and Q_post via quaternion averaging; mean rot err =', best_mean)


if __name__ == '__main__':
    main()

