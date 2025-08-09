# SlopForge Packaging Guide

This guide explains how to create cross-platform distribution packages for SlopForge.

## Quick Start (Any Platform)

```bash
# 1. Install dependencies
pip install -r requirements.txt
pip install pyinstaller

# 2. Build and package
python build_package.py
```

The script will create a platform-specific package in the `packages/` directory.

## Platform-Specific Instructions

### Mac (M1/M2/Intel)
```bash
# Same as quick start - automatic detection
python build_package.py
# Creates: slopforge-v1.0-mac-arm64.zip or slopforge-v1.0-mac-intel.zip
```

### Windows
```bash
# Install dependencies
pip install -r requirements.txt
pip install pyinstaller

# Build package
python build_package.py
# Creates: slopforge-v1.0-windows.zip
```

### Linux
```bash
# Install dependencies
pip install -r requirements.txt
pip install pyinstaller

# Build package
python build_package.py
# Creates: slopforge-v1.0-linux.zip
```

## What Gets Packaged

Each package contains:
- `slopforge` or `slopforge.exe` - Standalone executable
- `examples/icosahedron.obj` - Test file
- `output/` - Directory for generated craft files  
- `USAGE.md` - User documentation
- `README.txt` - Quick start guide

## Package Size

- **Mac**: ~30MB (includes all dependencies)
- **Windows**: ~25-35MB (estimated)
- **Linux**: ~25-35MB (estimated)

## User Workflow

1. Download platform-specific ZIP file
2. Unzip anywhere
3. Open terminal, navigate to folder
4. Run: `./slopforge -i examples/icosahedron.obj -s 0.1 -o test.craft`
5. Check `output/` folder for the KSP craft file

## Distribution

Upload the ZIP files to:
- GitHub Releases
- KSP Forums
- SpaceDock
- Your preferred hosting

## Notes

- The executable is fully self-contained (no Python required)
- Some warnings about missing scipy.sparse are normal (graceful fallback)
- Each platform needs to be built on that platform
- The executable is about 30MB due to bundled Python + dependencies

## Troubleshooting

**Build fails on import errors:**
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Activate virtual environment if using one

**Large package size:**
- This is normal - includes Python runtime + NumPy + trimesh
- Could be reduced by excluding more scipy modules if needed

**Permission errors on Mac/Linux:**
- The executable should be automatically marked as executable
- If not: `chmod +x slopforge`