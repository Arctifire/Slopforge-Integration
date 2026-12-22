# Blender Workflow (Recommended Pre-Simplification)

Goal: deliver a clean, feature-preserving hull "skin" with at most 1024 vertices per object. Each object becomes one BD Mesh Armor part. SlopForge splits anything bigger into several parts and never simplifies, so reduce heavy models yourself.

## Scene Setup
- Units: Metric, Unit Scale 1.0
- Apply All Transforms (Ctrl+A): Location/Rotation/Scale
- Ensure the model is centered and properly oriented (export with Y up; SlopForge doesn't rotate the model)

## Symmetry
- Enforce exact bilateral symmetry (Mirror modifier on X, then Apply)
- Weld the centerline; remove double vertices along the seam

## Feature Preservation
- Identify and protect:
  - Keel
  - Sheer / Deck edge
  - Chine / Knuckle lines
  - Bow and stern curvature transitions
- Mark Sharp on these edges or use vertex groups if decimating

## Simplification (Preferred)
- Limited Dissolve (by angle): remove coplanar edge loops without affecting curvature
- Decimate (Planar or Un-Subdivide):
  - Avoid aggressive Collapse; it destroys features and symmetry
  - Use vertex groups to protect feature regions
- Optional: Light smoothing (Laplacian) in non-feature areas

## Cleanup
- Merge by Distance (Remove Doubles)
- Delete loose/isolated elements
- Recalculate Normals (Outside)
- Eliminate tiny sliver faces and non-manifold geometry

## Topology Tips
- Favor quads and large planar strips where possible (fewer vertices, and flat areas share colliders)
- Keep triangles reasonable in size; avoid micro-polys

## Export (OBJ recommended)
- Apply Modifiers: On
- Normals: On
- Triangulate: Optional (SlopForge can handle quads or triangles)
- Axis: use Blender defaults (Y up)
- Objects: separate ones stay separate parts; join them (Ctrl+J) first if you want one part
- Scale: 1.0 (consistent meters)

## What to Avoid
- Voxel Remesh (destroys surface flow; not a “skin”)
- Heavy Collapse decimation that removes feature edges and symmetry
- Split normals and custom data layers that create discontinuities

## Validation Checklist
- Mesh is manifold or near-manifold; no holes that cause slivers
- Perfect symmetry about centerline
- Feature lines intact and sharp
- Reasonable face sizes (no tiny, needle-like triangles)
- Normals outward; no shading artifacts

## Hand-off to SlopForge
- Provide `.obj` (or `.stl`) as exported above
- Run SlopForge to write the `.craft`