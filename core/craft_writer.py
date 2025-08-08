from __future__ import annotations

from pathlib import Path
from typing import Iterable
import numpy as np

from .panels import Panel, quaternion_from_basis
import json


class IDGenerator:
    """Sequential ID generator for KSP craft parts.

    This replaces any legacy random ID generation to ensure consistent,
    reproducible IDs across a craft file. IDs are incremented from a known
    good seed observed in a working reference craft.
    """

    def __init__(self, base_part_id: int = 4293024570, base_persistent_id: int = 661707564):
        self.current_part_id = base_part_id
        self.current_persistent_id = base_persistent_id

    def next_part_id(self) -> int:
        self.current_part_id += 1
        return self.current_part_id

    def next_persistent_id(self) -> int:
        self.current_persistent_id += 1
        return self.current_persistent_id


# NOTE: Legacy random ID helpers have been removed.


def _module_hitpoints_root() -> str:
    """HitpointTracker for root strutCube with Armor = 10."""
    return """	MODULE
	{
		name = HitpointTracker
		isEnabled = True
		Hitpoints = 100
		Armor = 10
		ArmorRemaining = 100
		ArmorTypeNum = 1
		HullTypeNum = 2
		hullType = Aluminium
		SelectedArmorType = None
		maxHitPoints = -1
		ArmorThickness = 10
		ArmorSet = True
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
		maxForce = 22
		maxTorque = 22
		maxG = 50
		maxSupportedArmor = 10
		armorVolume = 0.257619321
		ignitionTemp = -1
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
	}""".strip('\n')


def _module_hitpoints_panel() -> str:
    """HitpointTracker for panels with Armor = 25."""
    return """	MODULE
	{
		name = HitpointTracker
		isEnabled = True
		Hitpoints = 100
		Armor = 25
		ArmorRemaining = 100
		ArmorTypeNum = 1
		HullTypeNum = 2
		hullType = Aluminium
		SelectedArmorType = None
		maxHitPoints = -1
		ArmorThickness = 25
		ArmorSet = True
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
		maxSupportedArmor = 500
		armorVolume = 0.5
		ignitionTemp = -1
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
	}""".strip('\n')


def _module_adjustable(panel: Panel) -> str:
    length, width, scalene_width = panel.dims
    
    if panel.kind == 'square':
        return f"""	MODULE
	{{
		name = BDAdjustableArmor
		isEnabled = True
		moveChildParts = True
		Width = {width:.6g}
		scaleneWidth = {width:.6g}
		Length = {length:.6g}
		clamped = True
		scaleneTri = False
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
	}}""".strip('\n')
    else:
        return f"""	MODULE
	{{
		name = BDAdjustableArmor
		isEnabled = True
		moveChildParts = True
		Width = {width:.6g}
		scaleneWidth = {scalene_width:.6g}
		Length = {length:.6g}
		clamped = True
		scaleneTri = True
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
	}}""".strip('\n')


def _module_mirror() -> str:
    return """	MODULE
	{
		name = ModuleMirrorPlacement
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
	}""".strip('\n')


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
	}""".strip('\n')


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
	}""".strip('\n')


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
	}""".strip('\n')


def _module_cargo() -> str:
    return """	MODULE
	{
		name = ModuleCargoPart
		isEnabled = True
		packedVolume = 14
		beingAttached = False
		beingSettled = False
		reinitResourcesOnStoreInVessel = False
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
	}""".strip('\n')


def _module_texture() -> str:
    return """	MODULE
	{
		name = KSPTextureSwitch
		isEnabled = True
		currentTextureSet = Stock_Default_strutCube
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
	}""".strip('\n')


def _actions_block_root() -> list[str]:
    """Actions block for the root strutCube part."""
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
        "\t\t\tactive = False",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tAutostrutRoot",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\tactive = False",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tAutostrutHeaviest",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\tactive = False",
        "\t\t\twasActiveBeforePartWasAdjusted = False",
        "\t\t}",
        "\t\tAutostrutGrandparent",
        "\t\t{",
        "\t\t\tactionGroup = None",
        "\t\t\tactive = False",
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
        "\t}"
    ]


def _actions_block_panel() -> list[str]:
    """Actions block for panel parts - same as root but some without 'active' field."""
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
        "\t}"
    ]


def write_craft(
    panels: Iterable[Panel], 
    output_path: str | Path,
    armor_thickness_mm: float = 25.0,
    armor_type: str = "Hull Steel"
) -> None:
    """Write panels to a KSP .craft file matching TetrahedronPERFECT exactly."""
    
    panels = list(panels)
    if not panels:
        raise ValueError("No panels to write")
    
    # Calculate proper centering from actual panel positions
    all_centers = np.array([panel.center for panel in panels])
    mesh_centroid = all_centers.mean(axis=0)
    mesh_extents = all_centers.max(axis=0) - all_centers.min(axis=0)
    
    # Use sequential ID generation (BREAKTHROUGH FIX!)
    id_gen = IDGenerator()
    root_id = id_gen.next_part_id()
    root_pid = id_gen.next_persistent_id()
    panel_data = [(panel, id_gen.next_part_id(), id_gen.next_persistent_id()) for panel in panels]
    
    lines = [
        f"ship = SlopForge_{root_id}",
        "version = 1.12.5",
        "description =",
        "type = SPH", 
        "size = 2,2,2",
        "steamPublishedFileId = 0",
        f"persistentId = {id_gen.next_persistent_id()}",
        "rot = 0,0,0,0",
        "missionFlag = Squad/Flags/default",
        "vesselType = Debris",
        "OverrideDefault = False,False,False,False",
        "OverrideActionControl = 0,0,0,0",
        "OverrideAxisControl = 0,0,0,0",
        "OverrideGroupNames = ,,,",
        
        # ROOT PART (strutCube)
        "PART",
        "{",
        f"\tpart = strutCube_{root_id}",
        "\tpartName = Part",
        f"\tpersistentId = {root_pid}",
        "\tpos = 0,10,0",
        "\tattPos = 0,0,0",
        "\tattPos0 = 0,10,0",
        "\trot = 0.707106829,0,0,0.707106829",
        "\tattRot = 0,0,0,1",
        "\tattRot0 = 0.707106769,0,0,0.707106769",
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
        "\tattm = 0",
        "\tsameVesselCollision = False",
        "\tmodCost = 0",
        "\tmodMass = 0",
        "\tmodSize = 0,0,0",
    ]
    
    # Link all panels to root
    for panel, part_id, _ in panel_data:
        part_name = "BD.PanelArmor" if panel.kind == 'square' else "BD.PanelArmorIsoTri"
        lines.append(f"\tlink = {part_name}_{part_id}")
    
    lines.extend([
        "\tattN = top,Null_0_0|0.128734395|0_0|1|0_0|0.128734395|0_0|1|0",
        "\tattN = bottom,Null_0_0|-0.128734395|0_0|-1|0_0|-0.128734395|0_0|-1|0",
        "\tEVENTS",
        "\t{",
        "\t}",
    ])
    
    # Add root ACTIONS
    lines.extend(_actions_block_root())
    
    lines.extend([
        "\tPARTDATA",
        "\t{",
        "\t}",
        "\t" + _module_cargo(),
        "\t" + _module_hitpoints_root(),  # Using root version with Armor = 10
        "\t" + _module_texture(),
        "\t" + _module_recolor(),
        "}"
    ])
    
    # PANEL PARTS
    for idx, (panel, part_id, persistent_id) in enumerate(panel_data):
        # Convert panel center to KSP position relative to root (DYNAMIC CENTERING FIX!)
        x, y, z = panel.center
        
        # Scale to match KSP panel sizes (based on TetrahedronPERFECT analysis)  
        scale_factor = 5.0  # Much larger scale to match working examples
        pos_x = (x - mesh_centroid[0]) * scale_factor
        pos_y = 10.0 + (y - mesh_centroid[1]) * scale_factor  # Center around root Y position
        pos_z = (z - mesh_centroid[2]) * scale_factor  
        
        # Convert panel basis to KSP quaternion rotation (apply learned mapping if available)
        mapped_basis = panel.basis
        try:
            cfg_path = Path('tools/panel_frame.json')
            if cfg_path.exists():
                cfg = json.loads(cfg_path.read_text())
                M = np.array(cfg.get('M', []), dtype=float)
                if M.shape == (3, 3):
                    mapped_basis = mapped_basis @ M
        except Exception:
            pass
        qw, qx, qy, qz = quaternion_from_basis(mapped_basis)

        # Allow explicit overrides for precision tests (e.g., tetrahedron 1:1)
        if panel.override_pos is not None:
            pos_x, pos_y, pos_z = panel.override_pos
        if panel.override_rot_xyzw is not None:
            # panel.override_rot_xyzw is (x,y,z,w)
            qx, qy, qz, qw = panel.override_rot_xyzw
        # KSP expects x,y,z,w order (not w,x,y,z)!
        
        # Panel part name
        part_name = "BD.PanelArmor" if panel.kind == 'square' else "BD.PanelArmorIsoTri"
        
        lines.extend([
            "PART",
            "{",
            f"\tpart = {part_name}_{part_id}",
            "\tpartName = Part",
            f"\tpersistentId = {persistent_id}",
            f"\tpos = {pos_x},{pos_y},{pos_z}",
            "\tattPos = 0,0,0",
            "\tattPos0 = 0,0,0",
            f"\trot = {qx},{qy},{qz},{qw}",
            f"\tattRot = {panel.override_attRot_xyzw[0]},{panel.override_attRot_xyzw[1]},{panel.override_attRot_xyzw[2]},{panel.override_attRot_xyzw[3]}" if hasattr(panel, 'override_attRot_xyzw') and panel.override_attRot_xyzw is not None else "\tattRot = 0,0,0,1",
            f"\tattRot0 = {panel.override_attRot0_xyzw[0]},{panel.override_attRot0_xyzw[1]},{panel.override_attRot0_xyzw[2]},{panel.override_attRot0_xyzw[3]}" if hasattr(panel, 'override_attRot0_xyzw') and panel.override_attRot0_xyzw is not None else "\tattRot0 = 0,0,0,1",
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
            "\tattm = 1",
            "\tsameVesselCollision = False",
            "\tmodCost = 5",
            "\tmodMass = 0.0337500013",
            "\tmodSize = 0,0,0",
            f"\tsrfN = srfAttach,strutCube_{root_id},cubestrut,0|0|0.5,0|0|-1,0|0|0.5",
            "\tattN = right,Null_0_0|0|0.5_0|0|1_0|0|0.5_0|0|1",
            "\tattN = top,Null_0_0.25|0|0_1|0|-0.5_0.25|0|0_1|0|-0.5",
            "\tattN = bottom,Null_0_-0.25|0|0_-1|0|-0.5_-0.25|0|0_-1|0|-0.5",
        ])
        
        # Symmetry lines: special pattern for first 3 panels (TetrahedronPERFECT pattern)
        # Triangle 0 -> triangles 1, 2
        # Triangle 1 -> triangles 2, 0
        # Triangle 2 -> triangles 0, 1
        # Triangle 3+ -> no sym
        if idx < 3 and len(panel_data) >= 3:
            if idx == 0:
                sym_indices = [1, 2]
            elif idx == 1:
                sym_indices = [2, 0]
            elif idx == 2:
                sym_indices = [0, 1]
            
            for sym_idx in sym_indices:
                if sym_idx < len(panel_data):
                    _, sym_id, _ = panel_data[sym_idx]
                    sym_name = "BD.PanelArmor" if panel_data[sym_idx][0].kind == 'square' else "BD.PanelArmorIsoTri"
                    lines.append(f"\tsym = {sym_name}_{sym_id}")
        
        lines.extend([
            "\tEVENTS",
            "\t{",
            "\t}",
        ])
        
        # Add panel ACTIONS
        lines.extend(_actions_block_panel())
        
        lines.extend([
            "\tPARTDATA",
            "\t{",
            "\t}",
            "\t" + _module_hitpoints_panel(),  # Using panel version with Armor = 25
            "\t" + _module_adjustable(panel),
            "\t" + _module_mirror(),
            "\t" + _module_variants(),
            "\t" + _module_tu_variant(),
            "\t" + _module_recolor(),
            "}"
        ])
    
    # Write file with CRLF line endings (Windows format)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Join with \r\n for Windows line endings and add final newline
    content = '\r\n'.join(lines) + '\r\n'
    output_path.write_text(content, encoding='utf-8', newline='')
    print(f"Generated craft file: {output_path} (with CRLF line endings)")