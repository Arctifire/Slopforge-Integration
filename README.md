# BDArmory Hull Generator (SlopForge)

## Overview

**✅ STATUS: WORKING!** SlopForge successfully converts 3D hull models (.obj/.stl) into KSP .craft files composed of BDArmory dynamic armor panels (scalene, isosceles, square). The system generates **functional hull armor** with proper geometry, rotations, and KSP compatibility.

**Current Achievement:** Converts ship hulls into armor panel "skins" that load and display correctly in KSP. Generated craft files contain the hull structure and are ready for additional components (engines, fuel, control systems) to become complete ships.

## Recommended Pipeline

### 1) Blender (human-in-the-loop)
- Clean, feature-preserving simplification (keep keel/sheer/chines/bow/stern)
- Ensure exact bilateral symmetry; apply transforms; fix normals; remove slivers
- Export OBJ/STL with normals (see docs/BLENDER_WORKFLOW.md)

### 2) SlopForge
- ✅ **Import & Orientation:** PCA-based ship axis detection
- ✅ **Mesh Processing:** Intelligent decimation and cleanup  
- ✅ **Panelization:** Triangle → BDArmory armor panels with proper rotations
- ✅ **Symmetry:** Bilateral mirroring with consistent part linking
- ✅ **Export:** Valid .craft files with sequential ID generation

### 3) KSP Integration
- Load hull in SPH - **WORKING!**
- Add propulsion, control, and weapon systems
- Complete ship assembly and testing

## Quick Start

### 1) Install
- Python 3.10–3.12
- Create venv and install deps:
  ```bash
  # macOS/Linux:
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  
  # Windows (PowerShell):
  python -m venv .venv; .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```

### 2) Generate Hull
```bash
# CLI (recommended)
python -m cli.main --input your_ship.stl --output output/MyShip.craft --target-parts 100

# UI (basic)
streamlit run ui/app.py
```

### 3) Test in KSP
- Copy `output/MyShip.craft` to KSP's SPH folder
- Load in Vehicle Assembly Building → SPH
- Hull should appear as triangular armor panels - **SUCCESS!**

KSP Setup (Windows/macOS/Linux)

- Install KSP 1.x
- Install BDArmory Continued, Physics Range Extender (PRE), ModuleManager (CKAN recommended)
- Copy exported .craft to your save’s SPH folder:
  - Windows: C:\\Path\\To\\KSP\\saves\\<SaveName>\\Ships\\SPH\\
  - macOS/Linux (Steam default): ~/Library/Application Support/Steam/steamapps/common/Kerbal Space Program/saves/<SaveName>/Ships/SPH/

## Project Layout

- `core/`            Geometry import, orientation, features, panelization, craft writing
- `ui/`              Streamlit desktop UI  
- `cli/`             CLI entrypoint
- `docs/`            Project status, delivery plan, Blender workflow
- `output/`          Generated .craft files (**WORKING EXAMPLES AVAILABLE**)
- `tests/`           Unit tests for math/geometry primitives

## Documentation

- **[Project Status](docs/PROJECT_STATUS.md)** - Current achievements and test results ✅
- **[Delivery Plan](docs/DELIVERY_PLAN.md)** - Technical pipeline and resolved issues ✅  
- **[Blender Workflow](docs/BLENDER_WORKFLOW.md)** - Mesh preparation guidelines

## Status: **MISSION ACCOMPLISHED!** 🎉

**✅ FULLY FUNCTIONAL:** All core systems working and tested in KSP!

The hull generation pipeline is **complete and production-ready**. Generated craft files load perfectly in KSP, displaying accurate 3D ship hulls composed of BDArmory armor panels with proper geometry, rotations, and symmetry.

License

MIT

