# Parametric fabrication

Prefer the project's own CAD skill, design spec, interpreter and validator. Establish the last approved revision and units before editing. Separate the master model from meshes and slicer projects. Track the requested delta as a measurement at a named cross-section. Distinguish diameter from radius and diametral from radial clearance.

## Fit loop

- Trace dependencies of the parameter. Check mating parts, minimum wall, floor thickness, shoulders, threads, bridge span, drainage and insertion direction. Keep independent features unchanged. If the request is relative, compare with the latest measured export.
- Regenerate in a fresh output location when practical. Reopen the solid, check body count and validity, and measure the critical feature on the exported geometry. For a hole or slot inspect interior sections away from chamfers. A smaller opening can leave the outer box unchanged.
- For a quick envelope check, an example in millimetres is `python3 "$WB/scripts/check.py" stl part.stl --limit 256 256 256 --expect 80 80 92 --tol 0.1`. Substitute actual machine and design values. This reads binary or ASCII triangle vertices and checks axis-aligned extents in the exported pose. STL has no intrinsic units. It cannot check fit, watertightness or slicer margins.
- Run the actual solid/mesh validator. Check manifoldness, normals, scale and slicer preview. For 3MF inspect units, transforms, object count and plate arrangement. Compare the STEP, STL and 3MF revisions. Preserve the original when exporting a variant. Separate calculated volume, slicer estimates and tested physical fit.
