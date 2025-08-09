# ORIENTATION LOCK CONFIGURATION

## ⚠️ CRITICAL: DO NOT MODIFY THESE SETTINGS ⚠️

This document locks down the exact configuration that produces PERFECT orientations.
Any changes to these settings will break the orientation system.

## Working Configuration (ICOSAHEDRON_RAW_UNITY.craft / ICOSAHEDRON_MANUAL_SCALED.craft)

### Core Settings That MUST NOT Change:

1. **Triangle Normal Calculation** (`core/tri_to_panel.py`):
   ```python
   # PERFECT ORIENTATION FORMULA - DO NOT TOUCH!
   edge1 = v2 - v1  # First edge
   edge2 = v3 - v1  # Second edge
   triangle_normal = np.cross(edge1, edge2)  # RIGHT-HAND RULE
   
   # Outward direction check
   if np.dot(triangle_normal, to_outward) < 0:
       triangle_normal = -triangle_normal
   
   # Unity coordinate system
   x_axis = longest_edge_direction (projected perpendicular to normal)
   y_axis = np.cross(triangle_normal, x_axis)  # Z × X = Y
   z_axis = triangle_normal  # OUTWARD NORMAL
   ```

2. **Coordinate Transforms** (`core/coordinate_fix.py`):
   ```python
   def should_apply_ksp_fix() -> bool:
       return False  # MUST BE FALSE - DO NOT CHANGE!
   ```

3. **Craft Writer Settings** (`core/craft_writer.py`):
   ```python
   apply_mapping: bool = False,  # MUST BE FALSE - DO NOT CHANGE!
   apply_ksp_fix: bool = False,  # MUST BE FALSE - DO NOT CHANGE!
   ```

4. **Panel Frame Config** (`tools/panel_frame.json`):
   ```json
   {
     "S": [[1,0,0], [0,1,0], [0,0,1]],  // IDENTITY MATRIX ONLY!
     "Q_post": [0,0,0,1],               // NO POST-ROTATION!
   }
   ```

5. **Mesh Processing** (`core/mesh_processor.py`):
   ```python
   apply_symmetry: bool = False  # DISABLED - causes orientation corruption
   ```

## What These Settings Do:

- **Raw Unity Coordinate System**: Z-axis = outward normal, surfaces in XY plane
- **No Coordinate Transforms**: Preserves pure geometric relationships
- **Standard Cross Product**: Consistent right-hand rule for all triangles
- **No Matrix Mappings**: Prevents rotation/flipping of coordinate axes
- **No Symmetry Mirroring**: Avoids basis flipping issues

## Scaling (Safe to Modify):

Panel dimensions can be scaled WITHOUT affecting orientations:
```python
# In craft_writer.py - dimension scaling only
out_length = float(in_length) * 3.8
out_width = float(in_width) * 4.4  
out_scalene_width = float(in_scalene_width) * 4.4
```

## DANGER ZONES - Never Touch:

1. **Triangle normal calculation** (tri_to_panel.py lines 37-56)
2. **Basis construction** (tri_to_panel.py lines 85-90)  
3. **Coordinate fix functions** (coordinate_fix.py)
4. **S matrix in panel_frame.json**
5. **apply_mapping or apply_ksp_fix flags**

## Verification Test:

To verify orientations are preserved:
1. Generate icosahedron.obj with current settings
2. Check that ALL panels face OUTWARD from center
3. Compare quaternion values to ICOSAHEDRON_RAW_UNITY.craft
4. Surfaces should be perpendicular to normals (not parallel)

## Emergency Restore:

If orientations break, revert to these exact files:
- `output/ICOSAHEDRON_RAW_UNITY.craft` (working orientations)
- `output/ICOSAHEDRON_MANUAL_SCALED.craft` (working + scaling)