# Game changes from rule to rendered frame

## Choose the seam

Locate the actual engine root, source project, generated pack and launch target. Inspect the test section and scripts for the checked-out revision. Prefer existing deterministic demos. Examples such as `godot --headless --path . -s tests/run_tests.gd` apply only if the runner exists and its side effects are understood. If `godot` or `blender` is not on PATH on macOS, use `/Applications/Godot.app/Contents/MacOS/Godot` or `/Applications/Blender.app/Contents/MacOS/Blender`. Prefer a project wrapper script when there is one. Use a temporary save profile for playthroughs.

| Change | Focused evidence | Boundary |
| --- | --- | --- |
| Combat, board or AI | Fixed seed and one legal and illegal action | Preview on a copy, compare actual result, confirm no state or history leaked |
| Item, chest or puzzle | Cancel, retry, collect once | Leave the room, reload and try again, check stale inputs |
| Milestone or ending | Enter from prior checkpoint and a fresh start | Old save defaults, route flags and return path |
| Clock or dialogue | Pause, keyboard focus, skip and rapid input | Verify input cannot pass through an overlay |
| Performance | Same route, camera, scene and warmup | Compare frame-time percentiles, draw calls and live nodes after repeated transitions |

Capture exit status **and** suite completion. If the suite prints a unique success line, run `python3 "$WB/scripts/check.py" godot run.log --marker 'exact success text'` on a fresh log. This scans for common errors even when the engine exits zero. Read flagged lines for expected negative tests. A clean log cannot prove visual quality.

## Art and asset iteration

Before editing, distinguish the generator, editable source, exported model, import settings and scene instance. Track which node paths, animation names, attachment anchors, bounding dimensions and collision shapes must survive. Prefer the project's Blender workflow for modeled changes. Never silently overwrite hand-edited assets with a stale generator.

For a character pass, choose one visual hypothesis such as silhouette, eye visibility or posture. Compare a close shot and the normal player view at the same exposure. Check shadow readability, material response and silhouette in motion. For a tactile dark scene, preserve readable interactions without brightening the whole world. Keep explicit narrative explanation out of a requested environmental clue.

Regenerate only affected assets where possible. Check scale and axis, skin weights, normals, texture paths, resource IDs, animation clips, import errors and packed-scene behavior. Check the exported build separately when shipping. At a requested playtest gate report how to reach the changed moment and stop there.
