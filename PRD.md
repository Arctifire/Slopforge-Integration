# Design Notes

SlopForge started as a tool to convert real-world 3D models into playable KSP ships. The core idea: take an `.obj` or `.stl`, turn each mesh in it into one BD Mesh Armor part, and write a valid `.craft` file.

## Goals

- Load `.obj` / `.stl` files
- Write each mesh in the file as one BD Mesh Armor part
- Split any mesh over the part's 1024-vertex limit into several parts, without simplifying
- Generate valid `.craft` files with proper part hierarchy
- Set the armor thickness and overall scale
- Cross-platform CLI + standalone executables

## Non-goals

- Importing or modifying existing `.craft` files
- Importing `.mu` files or KSP part assets
- Texture/material transfer
- Launching KSP or managing save files

## Tech stack

| Layer | Library |
|-------|---------|
| Mesh processing | `numpy`, `trimesh` (STL) |
| Web UI | `streamlit` |
| Packaging | `pyinstaller` |

## Architecture

The pipeline is: load the file's meshes → weld each one and split it if it's over the limit → write the parts.

Vertices are stored in the part's own space, relative to the mesh's centre, and every part is unrotated. There are no per-panel rotations any more. The old one-panel-per-triangle pipeline is kept in `archive/panel_pipeline/`.

## Stretch goals (not yet implemented)

- In-app 3D preview
- Smart part linking (root → children hierarchy)
- GUI material selector
- Project presets / save-load
