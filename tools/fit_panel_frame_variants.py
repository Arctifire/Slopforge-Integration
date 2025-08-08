from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import List, Tuple

import numpy as np

from tools.verify_craft import parse_craft, _parse_vector as parse_vec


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


def compute_basis_from_edge(v1: np.ndarray, v2: np.ndarray, v3: np.ndarray, base_edge_index: int, flip_y: bool) -> np.ndarray:
    edges = [(v1, v2), (v2, v3), (v3, v1)]
    base_left, base_right = edges[base_edge_index]
    base_vec = base_right - base_left
    x_axis = base_vec / max(np.linalg.norm(base_vec), 1e-12)
    apex = [v1, v2, v3][(base_edge_index + 2) % 3]
    apex_vec = apex - base_left
    y_raw = apex_vec - np.dot(apex_vec, x_axis) * x_axis
    y_axis = y_raw / max(np.linalg.norm(y_raw), 1e-12)
    if flip_y:
        y_axis = -y_axis
    z_axis = np.cross(x_axis, y_axis)
    z_axis = z_axis / max(np.linalg.norm(z_axis), 1e-12)
    # re-orthogonalize y to ensure right-handed
    y_axis = np.cross(z_axis, x_axis)
    y_axis = y_axis / max(np.linalg.norm(y_axis), 1e-12)
    return np.column_stack([x_axis, y_axis, z_axis])


def signed_permutation_matrices() -> List[np.ndarray]:
    mats: List[np.ndarray] = []
    for perm in itertools.permutations(range(3)):
        P = np.zeros((3, 3))
        for i, j in enumerate(perm):
            P[i, j] = 1.0
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    S = np.diag([sx, sy, sz]) @ P
                    if round(np.linalg.det(S)) == 1:
                        mats.append(S)
    uniq = []
    seen = set()
    for M in mats:
        key = tuple(np.round(M.flatten(), 0).astype(int).tolist())
        if key not in seen:
            seen.add(key)
            uniq.append(M)
    return uniq


def quaternion_from_basis_xyzw(basis: np.ndarray) -> Tuple[float, float, float, float]:
    # basis columns are local axes in world frame
    m = basis
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        w = 0.25 * s
        x = (m[2, 1] - m[1, 2]) / s
        y = (m[0, 2] - m[2, 0]) / s
        z = (m[1, 0] - m[0, 1]) / s
    else:
        if (m[0, 0] > m[1, 1]) and (m[0, 0] > m[2, 2]):
            s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
            w = (m[2, 1] - m[1, 2]) / s
            x = 0.25 * s
            y = (m[0, 1] + m[1, 0]) / s
            z = (m[0, 2] + m[2, 0]) / s
        elif m[1, 1] > m[2, 2]:
            s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
            w = (m[0, 2] - m[2, 0]) / s
            x = (m[0, 1] + m[1, 0]) / s
            y = 0.25 * s
            z = (m[1, 2] + m[2, 1]) / s
        else:
            s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
            w = (m[1, 0] - m[0, 1]) / s
            x = (m[0, 2] + m[2, 0]) / s
            y = (m[1, 2] + m[2, 1]) / s
            z = 0.25 * s
    q = np.array([x, y, z, w], dtype=float)
    q = q / np.linalg.norm(q)
    return (float(q[0]), float(q[1]), float(q[2]), float(q[3]))


def quat_mul(q1, q2):
    x1,y1,z1,w1 = q1; x2,y2,z2,w2 = q2
    x = w1*x2 + x1*w2 + y1*z2 - z1*y2
    y = w1*y2 - x1*z2 + y1*w2 + z1*x2
    z = w1*z2 + x1*y2 - y1*x2 + z1*w2
    w = w1*w2 - x1*x2 - y1*y2 - z1*z2
    m = math.sqrt(x*x+y*y+z*z+w*w)
    return (x/m,y/m,z/m,w/m)


def quat_inv(q):
    x,y,z,w = q
    return (-x,-y,-z,w)


def quat_angle_deg(q1, q2):
    def norm(q):
        x,y,z,w = q
        m = math.sqrt(x*x+y*y+z*z+w*w)
        return (x/m,y/m,z/m,w/m)
    a = norm(q1); b = norm(q2)
    dot = abs(a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3])
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0*math.acos(dot))


def quat_avg_markley(quats: List[Tuple[float, float, float, float]]):
    q0 = quats[0]
    Qm = np.zeros((4,4))
    for q in quats:
        if q0[0]*q[0] + q0[1]*q[1] + q0[2]*q[2] + q0[3]*q[3] < 0:
            q = (-q[0], -q[1], -q[2], -q[3])
        v = np.array(q, dtype=float).reshape(4,1)
        Qm += v @ v.T
    vals, vecs = np.linalg.eigh(Qm)
    q = vecs[:, np.argmax(vals)]
    q = q / np.linalg.norm(q)
    return (float(q[0]), float(q[1]), float(q[2]), float(q[3]))


def main():
    ref_path = Path('TetrahedronPERFECT.craft')
    ref = parse_craft(ref_path)
    parts = [n for n in ref.root.children if n.name == 'PART']
    ref_quats = []
    ref_pos = []
    ref_attRot = []
    ref_attRot0 = []
    for p in parts:
        pv = p.kv.get('part', [None])[0]
        if pv and pv.startswith('BD.PanelArmorIsoTri_'):
            q = parse_vec(p.kv.get('rot', [None])[0])
            pos = parse_vec(p.kv.get('pos', [None])[0])
            if q and pos:
                ref_quats.append(tuple(q))
                ref_pos.append(tuple(pos))
                ar = parse_vec(p.kv.get('attRot', [None])[0])
                ar0 = parse_vec(p.kv.get('attRot0', [None])[0])
                if ar and len(ar) == 4:
                    ref_attRot.append(tuple(ar))
                if ar0 and len(ar0) == 4:
                    ref_attRot0.append(tuple(ar0))
    faces = regular_tetrahedron(1.0)
    root_offset = np.array([0.0, 10.0, 0.0])
    centers = [((tri[0] + tri[1] + tri[2]) / 3.0) + root_offset for tri in faces]
    # match by nearest
    used = set(); mapping = []
    for i, c in enumerate(centers):
        best_j = None; best_d = 1e9
        for j, rp in enumerate(ref_pos):
            if j in used: continue
            d = np.linalg.norm(c - np.array(rp))
            if d < best_d:
                best_d = d; best_j = j
        used.add(best_j); mapping.append((i, best_j))

    # variants
    face_variants = []
    for (v1, v2, v3) in faces:
        variants = []
        for base_idx in (0,1,2):
            for flip_y in (False, True):
                variants.append(compute_basis_from_edge(v1, v2, v3, base_idx, flip_y))
        face_variants.append(variants)

    best_mean = 1e9
    best_S = None
    best_Q = (0.0,0.0,0.0,1.0)
    for S in signed_permutation_matrices():
        picks = [0,0,0,0]
        Q_post = (0.0,0.0,0.0,1.0)
        for _ in range(3):
            deltas = []
            for (i,j) in mapping:
                B = face_variants[i][picks[i]]
                q_base = quaternion_from_basis_xyzw(B @ S)
                deltas.append(quat_mul(ref_quats[j], quat_inv(q_base)))
            Q_post = quat_avg_markley(deltas)
            changed = False
            for (i,j) in mapping:
                best_k = picks[i]; best_ang = 1e9
                for k, Bk in enumerate(face_variants[i]):
                    qk = quaternion_from_basis_xyzw(Bk @ S)
                    q_pred = quat_mul(qk, Q_post)
                    ang = quat_angle_deg(q_pred, ref_quats[j])
                    if ang < best_ang:
                        best_ang = ang; best_k = k
                if best_k != picks[i]:
                    picks[i] = best_k; changed = True
            if not changed: break
        errs = []
        for (i,j) in mapping:
            B = face_variants[i][picks[i]]
            q_base = quaternion_from_basis_xyzw(B @ S)
            q_pred = quat_mul(q_base, Q_post)
            errs.append(quat_angle_deg(q_pred, ref_quats[j]))
        mean_err = float(np.mean(errs)) if errs else 1e9
        if mean_err < best_mean:
            best_mean = mean_err; best_S = S.copy(); best_Q = Q_post

    cfg_path = Path('tools/panel_frame.json')
    try:
        cfg = json.loads(cfg_path.read_text())
    except Exception:
        cfg = {}
    cfg['S'] = best_S.tolist() if best_S is not None else [[1,0,0],[0,1,0],[0,0,1]]
    cfg['Q_post'] = [float(best_Q[0]), float(best_Q[1]), float(best_Q[2]), float(best_Q[3])]
    # Set attRot/attRot0 defaults to most frequent values in reference if available
    if ref_attRot:
        # simple pick: first
        ar = ref_attRot[0]
        cfg['attRot'] = [float(ar[0]), float(ar[1]), float(ar[2]), float(ar[3])]
    if ref_attRot0:
        ar0 = ref_attRot0[0]
        cfg['attRot0'] = [float(ar0[0]), float(ar0[1]), float(ar0[2]), float(ar0[3])]
    cfg.pop('M', None); cfg.pop('origin_local', None)
    cfg_path.write_text(json.dumps(cfg, indent=2))
    print('fit_panel_frame_variants: mean rot err =', best_mean)


if __name__ == '__main__':
    main()

