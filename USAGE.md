# SlopForge - Simple Usage Guide

## Quick Start

Convert any OBJ file to a KSP craft using BD Armory panels:

```bash
python slopforge.py -i your_mesh.obj -s 0.1 -o your_craft.craft
```

## Command Format

```bash
python slopforge.py -i <input_file> -s <min_area> -o <output_file> [--scale <factor>]
```

### Parameters

- **`-i, --input`** - Path to your OBJ file
- **`-s, --size`** - Minimum triangle area (smaller triangles get removed)
- **`-o, --output`** - Name of the output craft file (saved to `output/` folder)
- **`--scale`** - Scale factor for the entire model (default: 1.0, optional)

### Area Threshold Guide

The `-s` parameter controls detail level:

| Value | Result | Use Case |
|-------|--------|----------|
| `0.01` | Very detailed | Small, intricate models |
| `0.05` | Detailed | Standard models |
| `0.1` | Balanced | Most models (default) |
| `0.2` | Simplified | Large models, fewer parts |
| `0.5` | Very simplified | Huge models, performance |

### Scale Factor Guide

The `--scale` parameter controls overall size:

| Value | Result | Use Case |
|-------|--------|----------|
| `0.5` | Half size | Small fighters, drones |
| `1.0` | Original size | Standard models (default) |
| `2.0` | Double size | Capital ships, stations |
| `5.0` | 5x larger | Massive structures |

## Examples

### Simple Ship
```bash
python slopforge.py -i ship.obj -s 0.1 -o my_ship.craft
```

### Large Detailed Tank
```bash
python slopforge.py -i tank.obj -s 0.05 --scale 2.0 -o big_tank.craft
```

### Small Simplified Fighter
```bash
python slopforge.py -i fighter.obj -s 0.2 --scale 0.5 -o small_fighter.craft
```

### Massive Carrier (fewer parts, huge size)
```bash
python slopforge.py -i carrier.obj -s 0.3 --scale 5.0 -o mega_carrier.craft
```

## Getting Help

```bash
python slopforge.py --help
```

## Output

- Craft files are saved to the `output/` directory
- Load the `.craft` file in KSP's Vehicle Assembly Building
- Panels use BD Armory parts, so make sure you have BD Armory installed

## Tips

- Start with the default `-s 0.1` and adjust up/down based on performance
- Higher values = fewer parts but less detail
- Lower values = more detail but more parts (can cause lag)
- The tool automatically filters out tiny triangles that would cause issues