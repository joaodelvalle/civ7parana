# Notes for Claude Code

Start with docs/CONTEXT.md (what, decisions, data, status) and docs/CIV7-NOTES.md (engine gotchas learned in game).

Python CLI (`civmap.py`) that turns `maps/<key>/` (terrain.txt + region.txt + map.json) into a Civ VII mod. Read README.md for the format.

- Map script template: `civmap/templates/map-script.js`. `civmap/build.py` fills its `{{...}}` placeholders. Never edit files under `build/` by hand.
- Coordinates: terrain.txt row 0 is **north**. Civ VII y=0 is **south**, so `y = height - 1 - row`. Odd game rows are shifted half a hex east.
- After changing the template, run `python civmap.py build <key>` and then `python civmap.py test` (and `python -m pytest`). Both must pass.
- Civ VII API gotchas, from YnAMP's MODDING NOTES:
  - Use TerrainBuilder for setters and GameplayMap for getters. Calling a non-existent getter silently crashes the async generateMap.
  - Resources depend on `setLandmassRegionId` (homeland = LANDMASS_REGION_WEST, distant = LANDMASS_REGION_EAST).
- In-game debugging: `python civmap.py logs` greps `[civmap]` from Scripting.log.
- Useful references: Gedemon/Civ7-YnAMP (modules/maps, docs/CIV7_API_MATRIX.md) and vimontgames/civ7tools (Civ7Map exporter).
- NEVER paint elevation or cliffs without re-reading docs/CIV7-NOTES.md: both broke navigable rivers in game.
- After `deploy`, the user must restart Civ and start a NEW game; check the build stamp in `civmap logs`.
