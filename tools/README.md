# SlopForge Tools Directory

This directory contains essential runtime tools and configuration for SlopForge.

## 📁 Current Contents

### Runtime Configuration
- **`panel_frame.json`** - Coordinate system mappings and panel frame configuration (required for craft generation)

### Validation Tools
- **`verify_craft.py`** - Compare and validate KSP craft files

## 🗂️ Archived Tools

All development and debugging tools have been moved to `archive/tools/` for preservation:
- Debug scripts (`debug_*.py`)
- Test utilities (`test_*.py`) 
- Analysis tools (`final_*.py`)
- Refactoring documentation (`refactoring_*.py`)

## 🎯 Usage

**For runtime**, the `panel_frame.json` is automatically loaded by the craft writer.

**For validation**, run:
```bash
python tools/verify_craft.py craft_file.craft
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