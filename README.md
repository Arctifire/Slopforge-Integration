# SlopForge

Converts 3D mesh files (.obj/.stl) into KSP craft files made of BD Mesh Armor. Each mesh in the file becomes one armor part. Meshes over 1024 vertices are split into several.

To import models inside the KSP editor instead, with a preview, use the mod in [`ksp-mod/`](ksp-mod/README.md).

## Quick Start

```bash
pip install -r requirements.txt
python slopforge.py -i your_model.obj -o output.craft
```

## Usage

| Flag | Description |
|------|-------------|
| `-i, --input` | OBJ or STL file |
| `-o, --output` | Output craft filename (saved to `output/`) |
| `--scale` | Overall size multiplier (default: 1.0) |
| `--armor-thickness` | Armor thickness in mm (default: 25) |
| `-s, --size` | Drop faces of this area (m²) or smaller. Leaves holes, so it's off by default |

## How meshes become parts

- **OBJ:** every object (`o` line, which is what Blender writes for each object) becomes one BD Mesh Armor part. If the file has no objects, it's split by group (`g`) instead. If it has neither, the whole file is one part.
- **STL:** each solid is one part. Most STL files hold one.
- Pieces that aren't connected but belong to the same object stay in the same part.
- Each part holds up to **1024 vertices**. A mesh with more is split into as many parts as it needs. Nothing is simplified.
- The mesh with the largest surface is the craft's root part. The others attach to it, in the positions they have in the file.

## Configuration

Settings can be set in `slopforge_config.json`. CLI arguments win over the file.

```json
{
  "min_triangle_area": 0.0,
  "scale_factor": 1.0,
  "armor_thickness_mm": 25.0,
  "root_offset": [0.0, 15.0, 0.0]
}
```

## Setting up in KSP

1. Install BD Armory.
2. Install BDArmoryProcPanels, with `maxVerts = 1024` in `Parts/MeshArmor.cfg`. A lower value still loads the craft, but stops you adding vertices in the editor.
3. Copy the generated `.craft` file to your KSP save's SPH folder:
   - **Windows**: `C:\...\KSP\saves\<SaveName>\Ships\SPH\`
   - **Mac/Linux**: `~/Library/Application Support/Steam/steamapps/common/Kerbal Space Program/saves/<SaveName>/Ships/SPH/`
4. Open KSP → SPH → load the craft

## Preparing your mesh (Blender)

See [docs/BLENDER_WORKFLOW.md](docs/BLENDER_WORKFLOW.md) for a full guide. The short version:

- Apply all transforms before exporting
- Recalculate normals (outside)
- Export as OBJ with normals enabled
- Avoid voxel remesh — it destroys surface flow

## Project structure

```
slopforge.py          # CLI entry point
core/                 # Conversion pipeline
  importer.py         # Loads each mesh from an OBJ/STL
  mesh_processor.py   # Welds meshes and splits big ones
  craft_writer.py     # Writes the .craft file
ui/app.py             # Streamlit web UI
tests/                # pytest tests
archive/              # The old one-panel-per-triangle version
```

## Troubleshooting

**Slow to launch or edit:** every curved triangle needs its own collider. Use fewer vertices or flatter faces.

**Part is a blank square or missing in KSP:** check that BDArmoryProcPanels is installed.

## Building from source / packaging

```bash
# Dev setup
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Build standalone executable
pip install pyinstaller
python build_package.py
```

See [PACKAGING.md](PACKAGING.md) for cross-platform build details.

## Contributing

Fork, make your changes, test against a few different OBJ files, and open a PR. The regression tests in `tests/` are a good sanity check:

```bash
pytest tests/
```

## License

MIT — see [LICENSE](LICENSE).

## Thanks

- BD Armory team for the armor system that makes this possible
- trimesh for STL loading
- The KSP modding community
