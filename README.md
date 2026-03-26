# SlopForge - OBJ to KSP Craft Converter

Convert 3D mesh files (.obj/.stl) into KSP craft files using BD Armory panels with perfect geometry and orientations.

## ✅ STATUS: PRODUCTION READY

SlopForge successfully converts ship hulls and vehicle models into functional KSP craft files. Generated craft load perfectly in KSP with accurate geometry, proper panel orientations, and configurable detail levels.

## 🚀 Quick Start

### Option 1: Standalone Executable (Recommended)
Download the latest release for your platform:
- **Mac**: `slopforge-v1.0-mac-arm64.zip`
- **Windows**: `slopforge-v1.0-windows.zip` 
- **Linux**: `slopforge-v1.0-linux.zip`

```bash
# Extract and run
unzip slopforge-v1.0-your-platform.zip
cd slopforge-v1.0-your-platform
./slopforge -i examples/cube.obj -s 0.1 -o test.craft
```

### Option 2: From Source
```bash
# Install dependencies
pip install -r requirements.txt

# Convert any OBJ to KSP craft
python slopforge.py -i your_mesh.obj -s 0.1 -o your_craft.craft
```

## 🎮 Usage

### Basic Conversion
```bash
# Standard conversion
./slopforge -i ship.obj -s 0.1 -o ship.craft

# High detail (more panels)
./slopforge -i tank.obj -s 0.05 -o detailed_tank.craft

# Large scale with fewer parts
./slopforge -i carrier.obj -s 0.3 --scale 5.0 -o mega_carrier.craft
```

### Parameters
- **`-i, --input`** - Input OBJ file path
- **`-s, --size`** - Minimum triangle area (smaller = more detail)
- **`-o, --output`** - Output craft file name
- **`--scale`** - Scale factor for entire model (default: 1.0)

## ⚙️ Configuration

SlopForge uses a unified configuration system. Settings can be customized via `slopforge_config.json`:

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

CLI arguments override config file settings. The `tools/panel_frame.json` contains coordinate system mappings (advanced users only).

## 📁 Project Structure

- **`examples/`** - Sample OBJ files for testing
- **`tools/`** - Runtime configuration and validation tools
- **`core/`** - Core conversion logic
- **`tests/`** - Regression tests
- **`ui/`** - Streamlit web interface
- **`docs/`** - Detailed documentation
- **`--scale`** - Scale factor (default: 1.0)

### Scale & Detail Guide
| `-s` Value | Detail Level | Use Case |
|------------|--------------|----------|
| `0.01` | Very High | Small, intricate models |
| `0.05` | High | Standard detailed models |
| `0.1` | Balanced | Most models (recommended) |
| `0.2` | Simplified | Large models, fewer parts |

| `--scale` | Result | Use Case |
|-----------|--------|----------|
| `0.5` | Half size | Fighters, drones |
| `1.0` | Original | Standard (default) |
| `2.0` | Double | Capital ships |
| `5.0` | 5x larger | Massive structures |

## 🏗️ For Developers

### Building from Source
```bash
# Setup development environment
python -m venv .venv
source .venv/bin/activate  # or `.venv\Scripts\activate` on Windows
pip install -r requirements.txt

# Run development version
python slopforge.py -i test.obj -s 0.1 -o test.craft
```

### Creating Distribution Packages
```bash
# Install packaging dependencies
pip install pyinstaller

# Build platform-specific package
python build_package.py
# Creates: packages/slopforge-v1.0-{platform}.zip
```

See `PACKAGING.md` for cross-platform build instructions.

## 🎯 Features

### ✅ Robust Mesh Processing
- **Smart Normal Calculation**: Uses trimesh topology analysis (like Blender)
- **Area-based Filtering**: Configurable triangle culling for performance
- **Automatic Scaling**: Built-in scaling system for any model size
- **Error Recovery**: Graceful handling of complex geometry

### ✅ Perfect KSP Integration  
- **BD Armory Panels**: Converts triangles to scalene/isosceles/square panels
- **Correct Orientations**: Panels face outward with proper rotations
- **Proper Dimensions**: Accurate length/width calculations for BD Armory
- **Sequential IDs**: Clean craft files that load reliably

### ✅ Production Ready
- **Cross-platform**: Works on Windows, Mac, and Linux
- **Standalone Executables**: No Python installation required for end users
- **Simple CLI**: Intuitive command-line interface
- **Comprehensive Documentation**: Usage guides and examples included

## 📁 Project Structure

```
SlopForge/
├── slopforge.py          # Main CLI interface
├── core/                 # Core conversion engine
│   ├── importer.py       # OBJ/STL loading with trimesh
│   ├── mesh_processor.py # Mesh processing pipeline
│   ├── tri_to_panel.py   # Triangle to BD panel conversion
│   └── craft_writer.py   # KSP craft file generation
├── tools/                # Configuration and utilities
├── packages/             # Built distribution packages
├── output/               # Generated craft files
├── build_package.py      # Packaging script
├── USAGE.md             # Detailed usage guide
└── PACKAGING.md         # Build instructions
```

## 🔧 Technical Details

### Algorithm Overview
1. **Mesh Import**: Load OBJ/STL with trimesh, fix normals using topology analysis
2. **Triangle Processing**: Filter by area, determine outward-facing orientations
3. **Panel Conversion**: Convert each triangle to BD Armory panel with correct dimensions
4. **Craft Generation**: Write KSP-compatible craft file with sequential part IDs

### Supported Formats
- **Input**: OBJ, STL (any format supported by trimesh)
- **Output**: KSP craft files (.craft)
- **Requirements**: BD Armory mod for KSP

## 🎮 KSP Setup

1. **Install BD Armory**: Required for the armor panels
2. **Copy Craft File**: Place generated `.craft` in your KSP save's SPH folder
3. **Load in VAB/SPH**: Open KSP Vehicle Assembly Building → SPH
4. **Success!**: Your model appears as triangular armor panels

### KSP Folders
- **Windows**: `C:\Path\To\KSP\saves\<SaveName>\Ships\SPH\`
- **Mac/Linux**: `~/Library/Application Support/Steam/steamapps/common/Kerbal Space Program/saves/<SaveName>/Ships/SPH/`

## 🐛 Troubleshooting

**"No module named 'PIL'" error**: Normal warning, conversion still works (scipy.sparse fallback)

**Large file sizes**: Use higher `-s` values to reduce triangle count

**Panel orientations wrong**: Ensure your OBJ has consistent face winding (export from Blender with normals)

**Too many/few parts**: Adjust `-s` parameter (higher = fewer parts, lower = more parts)

## 📊 Examples & Test Results

Successfully tested with:
- ✅ Icosahedron (geometric test)
- ✅ Gorshkov destroyer (complex ship hull)
- ✅ T-72 tank (detailed vehicle)
- ✅ BTR-70 APC (military vehicle)
- ✅ Custom test geometries

All generated craft files load correctly in KSP with proper orientations and scaling.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Test with various OBJ files
4. Submit pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🎉 Acknowledgments

- **KSP Community** - For the amazing modding ecosystem
- **BD Armory** - For the dynamic armor panels
- **trimesh** - For robust 3D mesh processing
- **Blender** - For inspiration on normal calculation algorithms

---

**Ready to convert your 3D models to KSP craft files? Download the latest release and get started! 🚀**