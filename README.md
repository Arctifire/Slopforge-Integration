# SlopForge

Converts 3D mesh files (.obj/.stl) into KSP craft files using BD Armory armor panels. Point it at a mesh, pick a detail level, get a `.craft` file you can drop straight into KSP.

Tested on destroyer hulls, tanks, APCs, and simple test geometry. Panels load with correct positions, orientations, and dimensions.

## Quick Start

### Option 1: Standalone executable

Download the latest release for your platform from the [Releases page](../../releases), unzip, and run:

```bash
./slopforge -i your_model.obj -s 0.1 -o output.craft
```

### Option 2: From source

```bash
pip install -r requirements.txt
python slopforge.py -i your_model.obj -s 0.1 -o output.craft
```

## Usage

```bash
python slopforge.py -i <input> -s <min_area> -o <output> [--scale <factor>]
```

| Parameter | Description |
|-----------|-------------|
| `-i` | Input OBJ or STL file |
| `-s` | Minimum triangle area — smaller = more detail, more parts |
| `-o` | Output craft filename |
| `--scale` | Scale multiplier (default: 1.0) |

### Detail level reference

| `-s` value | Parts | Good for |
|------------|-------|----------|
| `0.01` | Very many | Small, intricate models |
| `0.05` | Many | Standard detailed models |
| `0.1` | Moderate | Most models, start here |
| `0.2` | Few | Large models where part count matters |

### Scale reference

| `--scale` | Result |
|-----------|--------|
| `0.5` | Half size |
| `1.0` | Original (default) |
| `2.0` | Double |
| `5.0` | 5x — capital ships, big structures |

### Examples

```bash
# Basic conversion
python slopforge.py -i ship.obj -s 0.1 -o ship.craft

# High detail tank
python slopforge.py -i tank.obj -s 0.05 --scale 2.0 -o tank.craft

# Large carrier, fewer parts
python slopforge.py -i carrier.obj -s 0.3 --scale 5.0 -o carrier.craft
```

## Configuration

Settings can be set in `slopforge_config.json`. CLI arguments take precedence over the config file.

```json
{
  "min_triangle_area": 0.1,
  "scale_factor": 1.0,
  "armor_type": "Hull Steel",
  "armor_thickness_mm": 25.0,
  "root_offset": [0.0, 15.0, 0.0],
  "apply_centering": true,
  "apply_mapping": true,
  "apply_ksp_fix": false
}
```

`tools/panel_frame.json` controls coordinate system mappings — leave this alone unless you know what you're doing.

## Setting up in KSP

1. Install BD Armory (required for the armor panels)
2. Copy the generated `.craft` file to your KSP save's SPH folder:
   - **Windows**: `C:\...\KSP\saves\<SaveName>\Ships\SPH\`
   - **Mac/Linux**: `~/Library/Application Support/Steam/steamapps/common/Kerbal Space Program/saves/<SaveName>/Ships/SPH/`
3. Open KSP → SPH → load the craft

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
  importer.py         # OBJ/STL loading
  mesh_processor.py   # Main processing
  tri_to_panel.py     # Triangle → BD panel conversion
  craft_writer.py     # Writes the .craft file
tools/                # Runtime config and validation
  panel_frame.json    # Coordinate system config (don't touch)
  verify_craft.py     # Craft file validation
examples/             # Sample OBJ files
docs/                 # Technical documentation
```

## Troubleshooting

**"No module named 'PIL'" warning** — harmless, scipy falls back gracefully

**Panels facing the wrong way** — make sure your OBJ was exported with normals from Blender. See the Blender workflow doc.

**Too many parts / game lag** — increase `-s` (e.g. `0.2` instead of `0.1`)

**Too few parts / low detail** — decrease `-s`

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

- BD Armory team for the armor panels that make this possible
- trimesh for solid 3D mesh handling
- The KSP modding community
