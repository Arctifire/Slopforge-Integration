"""End-to-end tests: OBJ/STL in, .craft with BD Mesh Armor parts out."""

import re
from pathlib import Path

import numpy as np
import pytest
import trimesh

from core import MAX_VERTS_PER_PART, convert_mesh_to_craft
from core.mesh_processor import face_area

CUBE_FACES = ["1 2 3 4", "8 7 6 5", "1 5 6 2", "2 6 7 3", "3 7 8 4", "4 8 5 1"]


def cube(x=0.0, size=1.0, first=0) -> str:
    corners = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    corners += [(a, b, 1) for a, b, _ in corners]
    lines = [f"v {x + a * size} {b * size} {c * size}" for a, b, c in corners]
    for f in CUBE_FACES:
        lines.append("f " + " ".join(f"{int(i) + first}//1" for i in f.split()))
    return "\n".join(lines) + "\n"


def convert(tmp_path: Path, text: str, **kwargs):
    src, out = tmp_path / "model.obj", tmp_path / "model.craft"
    src.write_text(text)
    result = convert_mesh_to_craft(str(src), str(out), verbose=False, **kwargs)
    return result, out.read_bytes().decode()


def write_mesh(path: Path, mesh: trimesh.Trimesh) -> str:
    path.write_text(
        "".join("v %r %r %r\n" % tuple(map(float, v)) for v in mesh.vertices)
        + "".join("f %d %d %d\n" % tuple(f + 1) for f in mesh.faces)
    )
    return str(path)


def parts(craft: str):
    return re.findall(r"^\tpart = (\S+)", craft, re.M)


def test_single_mesh_is_one_part_with_welded_quads(tmp_path):
    result, craft = convert(tmp_path, cube())
    assert len(parts(craft)) == 1
    assert parts(craft)[0].startswith("BDPP.MeshArmor_")
    assert len(result.panels[0].vertices) == 8
    assert [len(f) for f in result.panels[0].faces] == [4] * 6
    assert "srfN" not in craft and "BD.PanelArmor" not in craft
    assert craft.count("{") == craft.count("}")
    assert "\n" not in craft.replace("\r\n", "")


def test_each_object_is_its_own_part_in_place(tmp_path):
    text = "o Hull\n" + cube(size=2) + "o Turret top\n" + cube(x=5, first=8)
    result, craft = convert(tmp_path, text)
    assert [p.name for p in result.panels] == ["Hull", "Turret top"]
    root, child = parts(craft)
    assert re.findall(r"^\tlink = (\S+)", craft, re.M) == [child]
    assert re.findall(r"^\tsrfN = srfAttach,([^,]+),", craft, re.M) == [root]
    hull, turret = (p.center for p in result.panels)  # box centres 1,1,1 and 5.5,.5,.5
    assert np.allclose(turret - hull, [4.5, -0.5, -0.5])


def test_groups_split_only_when_there_are_no_objects(tmp_path):
    groups = "g a\n" + cube() + "g b\n" + cube(x=3, first=8)
    assert len(convert(tmp_path, groups)[0].panels) == 2
    assert len(convert(tmp_path, "o one\n" + groups)[0].panels) == 1


def test_scale_and_thickness(tmp_path):
    result, craft = convert(
        tmp_path, cube(), scale_factor=2.5, armor_thickness_mm=60.0
    )
    assert np.allclose(np.ptp(result.panels[0].vertices, axis=0), 2.5)
    assert "\t\tArmor = 60\r\n" in craft and "\t\tArmorThickness = 60\r\n" in craft


def test_limit_is_1024_and_mesh_at_the_limit_is_untouched(tmp_path):
    assert MAX_VERTS_PER_PART == 1024
    grid = [f"v {x} 0 {z}" for x in range(32) for z in range(32)]
    quads = [
        f"f {a} {a + 1} {a + 33} {a + 32}"
        for a in range(1, 32 * 31 + 1)
        if a % 32
    ]
    result, _ = convert(tmp_path, "\n".join(grid + quads))
    assert len(result.panels[0].vertices) == 1024
    assert len(result.panels[0].faces) == 31 * 31
    assert len(result.panels) == 1


def test_big_mesh_is_split_with_every_face_kept(tmp_path):
    ball = trimesh.creation.icosphere(subdivisions=5, radius=3)  # 10242 vertices
    src = write_mesh(tmp_path / "ball.obj", ball)
    out = tmp_path / "ball.craft"
    result = convert_mesh_to_craft(src, str(out), verbose=False)
    assert 11 <= len(result.panels) <= 14
    assert len(parts(out.read_text())) == len(result.panels)
    assert all(len(p.vertices) <= 1024 for p in result.panels)

    placed = [p.center + p.vertices[f] for p in result.panels for f in p.faces]
    assert len(placed) == len(ball.faces)
    ours = np.array(sorted(t.mean(axis=0).tolist() for t in placed))
    theirs = np.array(sorted(ball.triangles_center.tolist()))
    assert sum(face_area(t) for t in placed) == pytest.approx(ball.area, rel=1e-4)
    assert np.allclose(ours.sum(axis=0), theirs.sum(axis=0), atol=0.05)
    assert np.abs(np.linalg.norm(np.concatenate(placed), axis=1) - 3).max() < 1e-4


def test_stl(tmp_path):
    src = tmp_path / "box.stl"
    trimesh.creation.box().export(src)
    out = tmp_path / "box.craft"
    result = convert_mesh_to_craft(str(src), str(out), verbose=False)
    assert len(result.panels) == 1 and len(result.panels[0].vertices) == 8


def test_no_faces_is_an_error(tmp_path):
    with pytest.raises(ValueError):
        convert(tmp_path, "v 0 0 0\n")
