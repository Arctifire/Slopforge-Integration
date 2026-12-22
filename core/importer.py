"""Load OBJ/STL files as a list of separate meshes.

Each mesh in the file becomes one armour part in the craft:
  * OBJ: every object ("o" line). Files without "o" lines are split by group ("g") instead.
  * STL: every solid.
A file that names no meshes is one mesh.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import numpy as np


@dataclass
class SourceMesh:
    name: str
    vertices: np.ndarray  # (n, 3)
    faces: List[List[int]]  # polygons, indices into vertices


def load_meshes(path: str | Path) -> List[SourceMesh]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Mesh not found: {p}")
    meshes = _load_obj(p) if p.suffix.lower() == ".obj" else _load_other(p)
    if not meshes:
        raise ValueError(f"No faces found in {p.name}")
    return meshes


def _load_obj(path: Path) -> List[SourceMesh]:
    vertices: List[List[float]] = []
    by_object: Dict[str, List[List[int]]] = {}
    by_group: Dict[str, List[List[int]]] = {}
    has_objects = False
    obj = group = path.stem

    text = path.read_text(encoding="utf-8", errors="replace").replace("\\\n", " ")
    for line in text.splitlines():
        tok = line.split()
        if not tok:
            continue
        key = tok[0]
        if key == "v":
            vertices.append([float(c) for c in tok[1:4]])
        elif key == "f":
            face = []
            for corner in tok[1:]:
                if corner.startswith("#"):
                    break
                i = int(corner.split("/")[0])
                i = i - 1 if i > 0 else len(vertices) + i  # negative = relative
                if not 0 <= i < len(vertices):
                    raise ValueError(f"Face uses vertex {corner}, which doesn't exist")
                face.append(i)
            by_object.setdefault(obj, []).append(face)
            by_group.setdefault(group, []).append(face)
        elif key == "o":
            has_objects = True
            obj = " ".join(tok[1:]) or path.stem
        elif key == "g":
            group = " ".join(tok[1:]) or path.stem

    all_vertices = np.array(vertices, dtype=float).reshape(-1, 3)
    meshes = []
    for name, faces in (by_object if has_objects else by_group).items():
        # keep only the vertices this mesh uses
        used = sorted({i for f in faces for i in f})
        remap = {old: new for new, old in enumerate(used)}
        meshes.append(
            SourceMesh(name, all_vertices[used], [[remap[i] for i in f] for f in faces])
        )
    return meshes


def _load_other(path: Path) -> List[SourceMesh]:
    import trimesh

    loaded = trimesh.load(path)
    if isinstance(loaded, trimesh.Scene):
        parts = [(g.metadata.get("name") or path.stem, g) for g in loaded.dump()]
    else:
        parts = [(path.stem, loaded)]
    return [
        SourceMesh(str(name), np.asarray(m.vertices, dtype=float), m.faces.tolist())
        for name, m in parts
        if len(getattr(m, "faces", ()))
    ]
