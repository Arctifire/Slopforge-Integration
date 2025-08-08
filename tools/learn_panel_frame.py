from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import List, Tuple

import numpy as np


def parse_vec3(s: str) -> np.ndarray:
    x, y, z = [float(p) for p in s.split(',')]
    return np.array([x, y, z], dtype=float)


def parse_quat_xyzw(s: str) -> np.ndarray:
    x, y, z, w = [float(p) for p in s.split(',')]
    q = np.array([w, x, y, z], dtype=float)
    return q / np.linalg.norm(q)


def quat_to_matrix_wxyz(q: np.ndarray) -> np.ndarray:
    w, x, y, z = q
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return np.array(
        [
            [1 - 2 * (yy + zz), 2 * (xy - wz), 2 * (xz + wy)],
            [2 * (xy + wz), 1 - 2 * (xx + zz), 2 * (yz - wx)],
            [2 * (xz - wy), 2 * (yz + wx), 1 - 2 * (xx + yy)],
        ],
        dtype=float,
    )


def rotation_from_bases_to_refs(bases: List[np.ndarray], refs: List[np.ndarray]) -> np.ndarray:
    """Find constant rotation M minimizing sum ||Bi @ M - Ri||_F^2.

    Solve in least squares then project to SO(3) via SVD.
    """
    # Stack equations: for each i, (I kron Bi) vec(M) ~= vec(Ri)
    # For small K (K=4 here) a direct stacking works fine.
    A_rows: List[np.ndarray] = []
    b_rows: List[np.ndarray] = []
    for Bi, Ri in zip(bases, refs):
        # (I kron Bi) shape (9, 9); vec(Ri) shape (9,)
        I = np.eye(3)
        kron = np.kron(I, Bi)  # 9x9
        A_rows.append(kron)
        b_rows.append(Ri.reshape(9))
    A = np.vstack(A_rows)
    b = np.concatenate(b_rows)

    m_vec, *_ = np.linalg.lstsq(A, b, rcond=None)
    M = m_vec.reshape(3, 3)
    # Project to nearest rotation matrix via SVD
    U, _, Vt = np.linalg.svd(M)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    return R


def main() -> None:
    ap = argparse.ArgumentParser(description="Learn constant panel frame mapping from reference tetrahedron")
    ap.add_argument("--reference", required=True, help="Reference craft with BD.PanelArmorIsoTri parts (e.g. TetrahedronPERFECT.craft)")
    ap.add_argument("--output", required=True, help="Path to write JSON config with learned rotation M (and optional notes)")
    args = ap.parse_args()

    text = Path(args.reference).read_text()
    tri_blocks = re.findall(r"PART\s*\{[^}]*?part\s*=\s*BD\.PanelArmorIsoTri_[^\n]*[\s\S]*?\n\}", text)
    if len(tri_blocks) < 3:
        raise SystemExit("Need at least 3 triangle parts in reference file")

    # Parse reference rotations as matrices
    ref_Rs: List[np.ndarray] = []
    for blk in tri_blocks[:4]:
        m = re.search(r"\n\s*rot\s*=\s*([^\n]+)", blk)
        if not m:
            raise SystemExit("Missing rot in a PART block")
        q = parse_quat_xyzw(m.group(1))  # wxyz
        ref_Rs.append(quat_to_matrix_wxyz(q))

    # Build our geometric tetrahedron to get bases
    h = math.sqrt(2 / 3)
    V = np.array([[-0.5, -0.289, 0], [0.5, -0.289, 0], [0, 0.577, 0], [0, 0, h]])
    F = np.array([[0, 1, 2], [0, 3, 1], [1, 3, 2], [2, 3, 0]])
    centroid = np.array([0, 0, 0.204])
    bases: List[np.ndarray] = []
    for f in F:
        a, b, c = V[f]
        # Identify base as longest edge; apex is remaining vertex
        edges = [(a, b), (b, c), (c, a)]
        lengths = [np.linalg.norm(p2 - p1) for p1, p2 in edges]
        base_idx = int(np.argmax(lengths))
        p1, p2 = edges[base_idx]
        apex = [a, b, c][(base_idx + 2) % 3] if base_idx != 2 else [a, b, c][1]
        # Compute outward normal (using right-hand rule on base->apex)
        base_dir = (p2 - p1)
        height_vec = apex - p1
        n = np.cross(base_dir, height_vec)
        n = n / np.linalg.norm(n)
        face_center = (a + b + c) / 3
        if np.dot(n, face_center - centroid) < 0:
            n = -n
        # Base direction (left->right). Choose so that v points from base to apex
        u = base_dir / np.linalg.norm(base_dir)
        v = np.cross(n, u)
        v = v / np.linalg.norm(v)
        mid_base = (p1 + p2) / 2
        if np.dot(v, apex - mid_base) < 0:
            v = -v
        # Final basis: columns are [u (base L->R), v (base->apex), n (outward)]
        B = np.column_stack([u, v, n])
        bases.append(B)

    # Solve for constant mapping
    M = rotation_from_bases_to_refs(bases, ref_Rs)

    # Summary metrics
    def quat_from_mat(m: np.ndarray) -> np.ndarray:
        # Returns wxyz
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
        q = np.array([w, x, y, z])
        return q / np.linalg.norm(q)

    # Angular errors after mapping
    def quat_angle_deg(a: np.ndarray, b: np.ndarray) -> float:
        dot = abs(float(np.dot(a, b)))
        dot = max(-1.0, min(1.0, dot))
        return math.degrees(2 * math.acos(dot))

    errs: List[float] = []
    for B, R in zip(bases, ref_Rs):
        q_map = quat_from_mat(B @ M)
        q_ref = quat_from_mat(R)
        errs.append(quat_angle_deg(q_map, q_ref))

    cfg = {
        "note": "Constant rotation mapping from geometric face basis to BD.PanelArmorIsoTri local frame",
        "M": M.tolist(),
        "mean_rot_error_deg": float(np.mean(errs)),
        "max_rot_error_deg": float(np.max(errs)),
        "per_face_error_deg": [float(e) for e in errs],
    }
    Path(args.output).write_text(json.dumps(cfg, indent=2))
    print(json.dumps(cfg, indent=2))


if __name__ == "__main__":
    main()

