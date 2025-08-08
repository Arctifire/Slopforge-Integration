from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class ShipAxes:
    length_axis: np.ndarray
    beam_axis: np.ndarray
    height_axis: np.ndarray
    centroid: np.ndarray


def pca_axes(vertices: np.ndarray) -> ShipAxes:
    """Compute principal axes (length, beam, height) via PCA.

    Returns right-handed, orthonormal axes with centroid.
    """
    centroid = vertices.mean(axis=0)
    centered = vertices - centroid
    cov = np.cov(centered.T)
    vals, vecs = np.linalg.eigh(cov)
    order = np.argsort(vals)[::-1]
    vecs = vecs[:, order]

    # Ensure right-handed basis
    l, b = vecs[:, 0], vecs[:, 1]
    h = np.cross(l, b)
    # Re-orthonormalize
    l = l / np.linalg.norm(l)
    b = b / np.linalg.norm(b)
    h = h / np.linalg.norm(h)

    return ShipAxes(length_axis=l, beam_axis=b, height_axis=h, centroid=centroid)

