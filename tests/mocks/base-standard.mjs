// Minimal stand-ins for the base game's map modules (only what our script imports).
// Terrain ids: 0 ocean, 1 coast, 2 mountain, 3 hill, 4 flat, 5 navigable river.
export const g_OceanTerrain = 0, g_CoastTerrain = 1, g_MountainTerrain = 2, g_HillTerrain = 3, g_FlatTerrain = 4, g_NavigableRiverTerrain = 5;
export const g_MarineBiome = 0, g_GrasslandBiome = 1, g_PlainsBiome = 2, g_DesertBiome = 3, g_TropicalBiome = 4, g_TundraBiome = 5;
export const g_PolarWaterRows = 2;

let starts = null;
export function setStartHook(s) { starts = s; }

export class PlayerRegion { constructor() { this.regionId = -1; this.landmassId = -1; this.tiles = []; } }

// Pick the middle tile of each region, like a (very) simplified base game.
export function assignStartPositionsFromTiles(regions) {
  const W = GameplayMap.getGridWidth();
  const out = [];
  regions.forEach((r, i) => {
    if (!r.tiles.length) return;
    const t = r.tiles[Math.floor(r.tiles.length / 2)];
    const p = t.y * W + t.x;
    StartPositioner.setStartPosition(p, i);
    out[i] = p;
  });
  return out;
}

const noop = () => {};
export const assignAdvancedStartRegions = noop, generateDiscoveries = noop, generateLakes = noop,
  addHills = noop, buildRainfallMap = noop, addFeatures = noop, addNaturalWonders = noop,
  generateResources = noop, generateSnow = noop;
