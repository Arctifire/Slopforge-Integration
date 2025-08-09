# SlopForge Tools Directory

This directory contains testing, debugging, and analysis tools for SlopForge.

## 🧪 Active Test Files

### Core API Testing
- **`test_core_api.py`** - Tests the new high-level core API (`convert_mesh_to_craft()`)
- **`final_verification_system.py`** - Comprehensive verification with 100% accuracy testing

### Debugging & Analysis  
- **`debug_triangle_orientations.py`** - Debug triangle orientation issues
- **`verify_craft.py`** - Compare and validate KSP craft files
- **`compare_pipeline_approaches.py`** - Compare different pipeline approaches

### Documentation
- **`refactoring_summary.py`** - Summary of core functionality refactoring
- **`summarize_fixes.py`** - Summary of critical orientation and syntax fixes
- **`final_system_test_summary.py`** - Final system validation results

### Legacy Configuration
- **`panel_frame.json`** - Legacy configuration file (kept for reference)

## 🗑️ Cleaned Up (35 files removed)

All obsolete test files have been removed, including:
- Legacy calibration scripts (`fit_panel_frame_*.py`)
- Superseded verification tools (`verify_icosahedron_*.py`) 
- Old pipeline tests (`test_*_pipeline.py`)
- Deprecated analysis tools (`analyze_*.py`)
- Obsolete generation scripts (`generate_*.py`)

## 🎯 Usage

**For new development**, use the core API:
```python
from core import convert_mesh_to_craft

result = convert_mesh_to_craft(
    input_path="model.obj",
    output_path="ship.craft", 
    target_parts=100
)
```

**For testing**, run:
```bash
python tools/test_core_api.py
python tools/final_verification_system.py
```

**For debugging**, use:
```bash
python tools/debug_triangle_orientations.py
python tools/verify_craft.py reference.craft generated.craft
```

## ✅ Architecture

Tools are now focused on the core-based architecture:
- **Core modules** (`core/`) - Production functionality
- **Tools** (`tools/`) - Testing and debugging only
- **CLI** (`cli/`) - Simple wrapper around core

All major pipeline logic has been moved to `core/mesh_processor.py`.