"""Write BD Mesh Armor parts to a KSP .craft file."""

from __future__ import annotations

from pathlib import Path
from typing import List, Sequence, Tuple

import numpy as np

from .mesh_processor import DECIMALS, MeshPanel, face_area

# KSP writes the underscore in the config name BDPP_MeshArmor as a dot in craft files.
PART_NAME = "BDPP.MeshArmor"


class IDGenerator:
    """Sequential ID generator for KSP craft parts.

    This replaces any legacy random ID generation to ensure consistent,
    reproducible IDs across a craft file. IDs are incremented from a known
    good seed observed in a working reference craft.
    """

    def __init__(
        self, base_part_id: int = 4293024570, base_persistent_id: int = 661707564
    ):
        self.current_part_id = base_part_id
        self.current_persistent_id = base_persistent_id

    def next_part_id(self) -> int:
        self.current_part_id += 1
        return self.current_part_id

    def next_persistent_id(self) -> int:
        self.current_persistent_id += 1
        return self.current_persistent_id


def _module_hitpoints(thickness_mm: float, area: float) -> str:
    """BDArmory armour settings. BDArmory and the part recalculate the rest on load."""
    return f"""	MODULE
	{{
		name = HitpointTracker
		isEnabled = True
		Hitpoints = 100
		Armor = {thickness_mm:g}
		ArmorRemaining = 100
		ArmorTypeNum = 1
		HullTypeNum = 2
		hullType = Aluminium
		SelectedArmorType = None
		maxHitPoints = -1
		ArmorThickness = {thickness_mm:g}
		ExplodeMode = Never
		FireFX = True
		FireFXLifeTimeInSeconds = 5
		Density = 2700
		Diffusivity = 237
		Ductility = 0.600000024
		Hardness = 300
		Strength = 200
		SafeUseTemp = 993
		radarReflectivity = 1
		Cost = 0
		vFactor = 1.82712211E-06
		muParam1 = 1.37732458
		muParam2 = 2.04939008
		muParam3 = 4.5333333
		muParam1S = 1.92650819
		muParam2S = 2.65274119
		muParam3S = 7.37037039
		HEEquiv = 0.210114747
		HEATEquiv = 0.55794096
		maxForce = 0
		maxTorque = 0
		maxG = 0
		armorVolume = {area:.6g}
		ignitionTemp = -1
		stagingEnabled = True
		EVENTS
		{{
		}}
		ACTIONS
		{{
		}}
		UPGRADESAPPLIED
		{{
		}}
	}}""".strip("\n")


def _module_mesh_armor(panel: MeshPanel) -> str:
    """The mesh itself, in the format ModuleBDMeshArmor saves: x,y,z;... and i j k ...;..."""
    verts = ";".join(",".join(_number(c) for c in v) for v in panel.vertices)
    faces = ";".join(" ".join(str(i) for i in f) for f in panel.faces)
    return f"""	MODULE
	{{
		name = ModuleBDMeshArmor
		isEnabled = True
		meshVerts = {verts}
		meshFaces = {faces}
		stagingEnabled = True
		EVENTS
		{{
		}}
		ACTIONS
		{{
		}}
		UPGRADESAPPLIED
		{{
		}}
	}}""".strip("\n")


def _number(value: float) -> str:
    """Up to DECIMALS places, never an exponent or -0."""
    text = f"{value:.{DECIMALS}f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def _vector(values: Sequence[float]) -> str:
    return ",".join(_number(v) for v in values)


def _module_variants() -> str:
    return """	MODULE
	{
		name = ModulePartVariants
		isEnabled = True
		useVariantMass = True
		stagingEnabled = True
		EVENTS
		{
		}
		ACTIONS
		{
		}
		UPGRADESAPPLIED
		{
		}
	}""".strip("\n")


def _module_tu_variant() -> str:
    return """	MODULE
	{
		name = TUPartVariant
		isEnabled = True
		textureSet = BDArmory_ProcPanels_Default
		modelShaderSet = 
		variantName = Gray
		persistentData = 0.9254902,0.9254902,0.9254902,0,0,1;0.9254902,0.9254902,0.9254902,0,0,1;0.9254902,0.9254902,0.9254902,0,0,1
		stagingEnabled = True
		EVENTS
		{
		}
		ACTIONS
		{
		}
		UPGRADESAPPLIED
		{
		}
	}""".strip("\n")


def _module_recolor() -> str:
    return """	MODULE
	{
		name = SSTURecolorGUI
		isEnabled = True
		stagingEnabled = True
		EVENTS
		{
		}
		ACTIONS
		{
		}
		UPGRADESAPPLIED
		{
		}
	}""".strip("\n")


def _actions_block() -> list[str]:
    """Stock part actions, all unassigned."""
    return [
        "\tACTIONS",
        "\t{",
        "\t\tToggleSameVesselInteraction",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tSetSameVesselInteraction",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tRemoveSameVesselInteraction",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tAutostrutOff",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tAutostrutRoot",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tAutostrutHeaviest",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tAutostrutGrandparent",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tResourcesEnableFlow",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\tactive = False",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tResourcesDisableFlow",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\tactive = False",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t}",
    ]


def _craft_header(
    ship_name: str, panels: List[MeshPanel], persistent_id: int
) -> list[str]:
    low = np.min([p.center + p.vertices.min(axis=0) for p in panels], axis=0)
    high = np.max([p.center + p.vertices.max(axis=0) for p in panels], axis=0)
    return [
        f"ship = {ship_name}",
        "version = 1.12.5",
        "description =",
        "type = SPH",
        f"size = {_vector(high - low)}",
        "steamPublishedFileId = 0",
        f"persistentId = {persistent_id}",
        "rot = 0,0,0,0",
        "missionFlag = Squad/Flags/default",
        "vesselType = Debris",
        "OverrideDefault = False,False,False,False",
        "OverrideActionControl = 0,0,0,0",
        "OverrideAxisControl = 0,0,0,0",
        "OverrideGroupNames = ,,,",
    ]


def _part_lines(
    panel: MeshPanel,
    part_id: int,
    persistent_id: int,
    position: np.ndarray,
    root_id: int,
    root_position: np.ndarray,
    child_ids: Sequence[int],
    armor_thickness_mm: float,
) -> list[str]:
    is_root = part_id == root_id
    # Every part is unrotated, so the offset from the root is the same in local and world space.
    offset = position if is_root else position - root_position
    lines = [
        "PART",
        "{",
        f"\tpart = {PART_NAME}_{part_id}",
        "\tpartName = Part",
        f"\tpersistentId = {persistent_id}",
        f"\tpos = {_vector(position)}",
        "\tattPos = 0,0,0",
        f"\tattPos0 = {_vector(offset)}",
        "\trot = 0,0,0,1",
        "\tattRot = 0,0,0,1",
        "\tattRot0 = 0,0,0,1",
        "\tmir = 1,1,1",
        "\tsymMethod = Radial",
        "\tautostrutMode = Off",
        "\trigidAttachment = False",
        "\tistg = -1",
        "\tresPri = 0",
        "\tdstg = 0",
        "\tsidx = -1",
        "\tsqor = -1",
        "\tsepI = -1",
        f"\tattm = {0 if is_root else 1}",
        "\tsameVesselCollision = False",
        "\tmodCost = 0",
        "\tmodMass = 0",
        "\tmodSize = 0,0,0",
    ]
    lines.extend(f"\tlink = {PART_NAME}_{child}" for child in child_ids)
    if not is_root:
        lines.append(
            f"\tsrfN = srfAttach,{PART_NAME}_{root_id},BDPP_MeshArmorMesh_col0,"
            "0|0|0,0|1|0,0|0|0"
        )
    lines.extend(["\tEVENTS", "\t{", "\t}"])
    lines.extend(_actions_block())
    area = sum(face_area(panel.vertices[f]) for f in panel.faces)
    lines.extend(
        [
            "\tPARTDATA",
            "\t{",
            "\t}",
            _module_hitpoints(armor_thickness_mm, area),
            _module_mesh_armor(panel),
            _module_variants(),
            _module_tu_variant(),
            _module_recolor(),
            "}",
        ]
    )
    return lines


def write_craft(
    panels: Sequence[MeshPanel],
    output_path: str | Path,
    armor_thickness_mm: float = 25.0,
    root_offset: Tuple[float, float, float] = (0.0, 15.0, 0.0),
) -> None:
    """Write one BD Mesh Armor part per panel.

    The panel with the largest surface is the craft's root part; the others attach to it.
    """
    if not panels:
        raise ValueError("No panels to write")
    if armor_thickness_mm <= 0:
        raise ValueError("Armor thickness must be greater than 0")

    panels = sorted(
        panels,
        key=lambda p: sum(face_area(p.vertices[f]) for f in p.faces),
        reverse=True,
    )
    ids = IDGenerator()
    part_ids = [ids.next_part_id() for _ in panels]
    positions = [np.asarray(root_offset, dtype=float) + p.center for p in panels]

    output_path = Path(output_path)
    lines = _craft_header(output_path.stem, panels, ids.next_persistent_id())
    for i, panel in enumerate(panels):
        lines.extend(
            _part_lines(
                panel,
                part_ids[i],
                ids.next_persistent_id(),
                positions[i],
                part_ids[0],
                positions[0],
                part_ids[1:] if i == 0 else (),
                armor_thickness_mm,
            )
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Blocks contain their own newlines; KSP writes CRLF throughout.
    content = "\n".join(lines).replace("\n", "\r\n") + "\r\n"
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        f.write(content)
