# SlopForge Usage

```bash
python slopforge.py -i <input_file> -o <output_file> [--scale <factor>] [--armor-thickness <mm>]
```

## Parameters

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

## Examples

```bash
python slopforge.py -i ship.obj -o my_ship.craft
python slopforge.py -i tank.obj --scale 2.0 -o big_tank.craft
python slopforge.py -i fighter.obj --scale 0.5 --armor-thickness 10 -o fighter.craft
```

## In KSP

1. Install BD Armory.
2. Install BDArmoryProcPanels, with `maxVerts = 1024` in `Parts/MeshArmor.cfg`. A lower value still loads the craft, but stops you adding vertices in the editor.
3. Copy the craft from `output/` to your save's `Ships/SPH/` folder and load it in the SPH.
