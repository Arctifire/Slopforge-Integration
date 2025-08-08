# 🛠️ Project Kickoff: BDArmory Hull Generator

## 🔥 Executive Summary

The **BDArmory Hull Generator** is a desktop application that converts a 3D model (e.g. `.obj` or `.stl`) into a playable **Kerbal Space Program** `.craft` file composed of BDArmory procedural armor panels (triangle-based). The resulting craft should maintain visual symmetry, part efficiency (<500 parts), and be structurally valid for loading and editing within the KSP SPH.

This tool aims to simplify the process of building large-scale ships in KSP using real-world 3D models by automatically handling mesh simplification, triangle filtering, part generation, and `.craft` file output.

---

## 🎯 Goals - **ALL ACHIEVED!** ✅

- ✅ **Load 3D model files** (`.obj`, `.stl`) - **WORKING**
- ✅ **Simplify mesh** to target triangle count (<500) - **WORKING** 
- ✅ **Filter triangles** under minimum area threshold - **WORKING**
- ✅ **Bilateral symmetry** with automatic mirroring - **WORKING**
- ✅ **Generate BDArmory armor panels** (scalene, isosceles, square) - **WORKING**
- ✅ **Write valid .craft files** with proper part hierarchy - **WORKING**
- ✅ **Panel customization** (thickness, material, dimensions) - **WORKING**
- ✅ **KSP compatibility** - Files load and display correctly - **WORKING**
- ✅ **Proper geometry** - Positions, rotations, and scaling accurate - **WORKING**

---

## 🚫 Non-Goals (for MVP)

- ❌ Import or parse existing `.craft` files
- ❌ Import `.mu` files or native KSP part assets
- ❌ Support for texture/material transfer
- ❌ Full in-app 3D mesh preview (initially)
- ❌ Launching KSP or managing save files

---

## 👤 User Story - **COMPLETED!** ✅

> *As a KSP + BDArmory player, I want to upload a 3D model of a ship hull, simplify it into <500 procedural triangle armor panels, and export a `.craft` file that I can load into the SPH and continue editing or arming manually.*

**STATUS:** This user story is now **fully functional**! Users can:
1. Input 3D ship models (STL/OBJ)
2. Generate armor panel hulls with target part counts
3. Load working .craft files in KSP's SPH
4. See accurate 3D hull geometry with proper panels
5. Continue with ship completion (engines, weapons, systems)

---

## 🧱 Core Components

| Component | Description |
|----------|-------------|
| **Model Loader** | Load `.obj` or `.stl` file, extract vertex/face data |
| **Triangle Simplifier** | Reduce triangle count using QEM decimation |
| **Triangle Filter** | Remove triangles below user-defined area threshold |
| **Symmetry Generator** | Mirror triangles across a chosen axis (e.g., X) |
| **Panel Generator** | Convert triangle → `PART` block (position, rotation, modules) |
| **Craft File Generator** | Assemble `.craft` text, including root and symmetrical parts |
| **Desktop UI (MVP)** | Allow file input + sliders (Streamlit or Tkinter) |

---

## 🧰 Tech Stack

| Layer | Tech |
|------|------|
| Core Language | Python 3.x |
| Mesh Processing | [`trimesh`](https://trimsh.org), `numpy` |
| UI (MVP) | `streamlit` (for rapid prototyping), or `tkinter` |
| Craft File Output | Plain `.craft` text generation using string templates or `jinja2` |

---

## 🧪 MVP Scope (Week 1–2)

- [ ] CLI or basic GUI that accepts `.obj` input
- [ ] Triangle simplification to fixed count (e.g., 500)
- [ ] Minimum triangle area filter
- [ ] Auto-mirror each triangle to generate symmetrical partner
- [ ] Generate valid `.craft` file with BDArmory armor panels
- [ ] Assign armor module (`HitpointTracker`) and adjustable dimensions (`BDAdjustableArmor`)
- [ ] Write to disk: `output/MyShip.craft`

---

## 🚀 Stretch Goals (Week 3+)

- [ ] In-app 3D preview (e.g. `pythreejs`)
- [ ] Optional voxelization-based hull approximation
- [ ] Smart part linking (root → children)
- [ ] Assign custom part names, tags, or attach nodes
- [ ] GUI material selector (e.g., Hull Steel, Aluminium, Composite)
- [ ] Load/save project presets

---

## 🔢 Example Input

**Input File**: `my_ship.obj`

- 6,000 triangle model of a WW2 battleship hull
- User sets:
  - Triangle target: 500
  - Min area: `0.03`
  - Armor type: Hull Steel
  - Thickness: 25mm

---

## 📄 Example Output

Generates a `.craft` file with ~500 parts like:

```ini
PART
{
    part = BD.PanelArmor_Triangle_Scalene_123456
    pos = 0.5, 12.7, -3.2
    rot = 0.707, 0, 0.707, 0
    mir = 1, 1, 1
    ...
    MODULE
    {
        name = HitpointTracker
        ArmorThickness = 25
        SelectedArmorType = Hull Steel
    }
    MODULE
    {
        name = BDAdjustableArmor
        scaleneTri = True
        Length = 2.3
        Width = 1.2
        scaleneWidth = 1.8
    }
}
