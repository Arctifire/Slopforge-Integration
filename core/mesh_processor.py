"""Turn each mesh in the input file into one BD Mesh Armor part, or several if it's too big."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple

import numpy as np

from .importer import SourceMesh, load_meshes

# Keep in step with maxVerts in GameData/BDArmoryProcPanels/Parts/MeshArmor.cfg.
MAX_VERTS_PER_PART = 1024
# The part's editor holds vertices within this distance of its origin (maxSize in MeshArmor.cfg).
MAX_PART_EXTENT = 32.0
# The part saves coordinates to 5 decimals; vertices closer than that are the same vertex.
DECIMALS = 5

Faces = List[List[int]]


@dataclass
class MeshPanel:
    """One BD Mesh Armor part."""

    name: str
    center: np.ndarray  # part origin, metres, relative to the whole model's centre
    vertices: np.ndarray  # (n, 3), metres, relative to center
    faces: Faces


@dataclass
class ProcessingOptions:
    scale_factor: float = 1.0
    area_threshold: float = 0.0  # faces this small or smaller are dropped (leaves holes)
    max_verts: int = MAX_VERTS_PER_PART
    verbose: bool = True


@dataclass
class ProcessingResult:
    panels: List[MeshPanel]
    warnings: List[str] = field(default_factory=list)


def process_mesh_to_panels(
    input_path: str | Path, options: ProcessingOptions | None = None
) -> ProcessingResult:
    options = options or ProcessingOptions()
    if options.scale_factor <= 0:
        raise ValueError("Scale must be greater than 0")

    def log(msg: str) -> None:
        if options.verbose:
            print(msg)

    warnings: List[str] = []

    def warn(msg: str) -> None:
        warnings.append(msg)
        log(f"Warning: {msg}")

    panels: List[MeshPanel] = []
    for source in load_meshes(input_path):
        panels.extend(_build_panels(source, options, log, warn))
    if not panels:
        raise ValueError("No usable faces left in any mesh")

    # Put the model's centre at the origin; panels keep their positions relative to each other.
    low = np.min([p.center + p.vertices.min(axis=0) for p in panels], axis=0)
    high = np.max([p.center + p.vertices.max(axis=0) for p in panels], axis=0)
    middle = (low + high) / 2.0
    for p in panels:
        p.center = p.center - middle
    return ProcessingResult(panels, warnings)


def _build_panels(
    source: SourceMesh, options: ProcessingOptions, log, warn
) -> List[MeshPanel]:
    vertices = source.vertices * options.scale_factor
    center = (vertices.min(axis=0) + vertices.max(axis=0)) / 2.0
    vertices, faces = weld(vertices - center, source.faces)

    if options.area_threshold > 0:
        kept = [f for f in faces if face_area(vertices[f]) > options.area_threshold]
        if len(kept) < len(faces):
            log(f"'{source.name}': dropped {len(faces) - len(kept)} small faces")
        vertices, faces = weld(vertices, kept)

    if not faces:
        warn(f"'{source.name}' has no usable faces and was skipped")
        return []

    pieces = split_to(vertices, faces, options.max_verts)
    if len(pieces) > 1:
        log(
            f"'{source.name}' has {len(vertices)} vertices, over the limit of "
            f"{options.max_verts}; split into {len(pieces)} parts"
        )
    panels = []
    for n, (piece, piece_faces) in enumerate(pieces, 1):
        name = source.name if len(pieces) == 1 else f"{source.name} {n}/{len(pieces)}"
        # each part's origin sits in its own middle, on the grid the part saves to
        offset = np.round((piece.min(axis=0) + piece.max(axis=0)) / 2.0, DECIMALS)
        piece = piece - offset
        if np.abs(piece).max() > MAX_PART_EXTENT:
            warn(
                f"'{name}' reaches past {MAX_PART_EXTENT:g} m from its centre; "
                "moving those vertices in the KSP editor will pull them back in"
            )
        log(f"'{name}': {len(piece)} vertices, {len(piece_faces)} faces")
        panels.append(MeshPanel(name, center + offset, piece, piece_faces))
    return panels


def weld(vertices: np.ndarray, faces: Faces) -> Tuple[np.ndarray, Faces]:
    """Merge vertices that save to the same coordinates; drop collapsed, duplicate and
    zero-area faces, then unused vertices."""
    rounded = np.round(vertices, DECIMALS) + 0.0  # + 0.0 turns -0.0 into 0.0
    unique, inverse = np.unique(rounded, axis=0, return_inverse=True)
    inverse = inverse.reshape(-1).tolist()

    kept: Faces = []
    seen = set()
    for face in faces:
        f: List[int] = []
        for i in face:
            if inverse[i] not in f:
                f.append(inverse[i])
        key = frozenset(f)
        if len(f) < 3 or key in seen or face_area(unique[f]) < 1e-9:
            continue
        seen.add(key)
        kept.append(f)

    used = sorted({i for f in kept for i in f})
    remap = {old: new for new, old in enumerate(used)}
    return unique[used], [[remap[i] for i in f] for f in kept]


def polygon_normal(points: np.ndarray) -> np.ndarray:
    """Newell normal; its length is twice the polygon's area."""
    p = points - points[0]
    return np.cross(p, np.roll(p, -1, axis=0)).sum(axis=0)


def face_area(points: np.ndarray) -> float:
    return float(np.linalg.norm(polygon_normal(points))) / 2.0


def split_to(
    vertices: np.ndarray, faces: Faces, limit: int
) -> List[Tuple[np.ndarray, Faces]]:
    """Cut a mesh into compact pieces of at most `limit` vertices.

    Every face is kept as it is; vertices along a cut are repeated on both sides.
    """
    if len(vertices) <= limit:
        return [(vertices, faces)]
    centres = np.array([vertices[f].mean(axis=0) for f in faces])
    pieces: List[Tuple[np.ndarray, Faces]] = []

    def split(ids: np.ndarray) -> None:
        used = sorted({i for k in ids for i in faces[k]})
        if len(used) <= limit:
            remap = {old: new for new, old in enumerate(used)}
            pieces.append((vertices[used], [[remap[i] for i in faces[k]] for k in ids]))
            return
        if len(ids) == 1:
            raise ValueError(f"A single face has more than {limit} corners")
        # cut across the longest side, so each side makes its share of the pieces
        axis = int(np.argmax(np.ptp(centres[ids], axis=0)))
        ids = ids[np.argsort(centres[ids, axis], kind="stable")]
        want = max(2, int(np.ceil(len(used) * 1.06 / limit)))  # 6% spare for repeats
        left = want // 2
        # a last piece is filled right up
        target = limit if left == 1 else len(used) * left // want
        taken: set = set()
        cut = 0
        while cut < len(ids) - 1:
            taken.update(faces[ids[cut]])
            if len(taken) > target:
                break
            cut += 1
        cut = max(cut, 1)
        split(ids[:cut])
        split(ids[cut:])

    split(np.arange(len(faces)))
    return pieces
