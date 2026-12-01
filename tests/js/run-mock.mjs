// Runs a generated map script against a fake Civ VII engine, to catch
// JavaScript errors and check the painted grid before testing in game.
//   node tests/run-mock.mjs build/<mod-id>/maps/<key>-map.js [players]
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve, dirname } from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const scriptPath = resolve(process.argv[2]);
const nPlayers = Number(process.argv[3] || 4);
const src = readFileSync(scriptPath, "utf8");
const MAP = JSON.parse(src.match(/const MAP = (\{.*\});/)[1]);
const W = MAP.width, H = MAP.height;

// ---- fake engine state ----
const terrain = new Array(W * H).fill(0), biome = new Array(W * H).fill(-1), region = new Array(W * H).fill(0);
const starts = {};
const calls = [];
const idx = (x, y) => y * W + x;
const g = globalThis;
g.PlotTags = { PLOT_TAG_NONE: 0, PLOT_TAG_WATER: 1, PLOT_TAG_WEST_LANDMASS: 2, PLOT_TAG_EAST_LANDMASS: 3, PLOT_TAG_WEST_WATER: 4, PLOT_TAG_EAST_WATER: 5 };
g.LandmassRegion = { LANDMASS_REGION_DEFAULT: 0, LANDMASS_REGION_WEST: 1, LANDMASS_REGION_EAST: 2 };
const rec = (name) => (...a) => { calls.push(name); };
g.TerrainBuilder = {
  setTerrainType: (x, y, t) => { terrain[idx(x, y)] = t; },
  setBiomeType: (x, y, b) => { biome[idx(x, y)] = b; },
  setLandmassRegionId: (x, y, r) => { region[idx(x, y)] = r; },
  setPlotTag: () => {}, addPlotTag: () => {},
  validateAndFixTerrain: rec("validateAndFixTerrain"), stampContinents: rec("stampContinents"),
  buildElevation: rec("buildElevation"), modelRivers: rec("modelRivers"), defineNamedRivers: rec("defineNamedRivers"),
  addFloodplains: rec("addFloodplains"), storeWaterData: rec("storeWaterData"),
};
g.AreaBuilder = { recalculateAreas: rec("recalculateAreas") };
g.FertilityBuilder = { recalculate: rec("FertilityBuilder.recalculate") };
g.GameplayMap = {
  getGridWidth: () => W, getGridHeight: () => H, getMapSize: () => 99,
  isWater: (x, y) => terrain[idx(x, y)] <= 1,
  isImpassable: (x, y) => terrain[idx(x, y)] === 2,
  getTerrainType: (x, y) => terrain[idx(x, y)],
  getLandmassRegionId: (x, y) => region[idx(x, y)] ?? 0,
  getResourceType: (x, y) => (idx(x, y) in resources ? resources[idx(x, y)] : -1),
  isCliffCrossing: () => false,
  getElevation: () => 300,
  getBiomeType: (x, y) => biome[idx(x, y)],
  getFeatureType: (x, y) => (idx(x, y) in features ? features[idx(x, y)] : -1),
  getPlotDistance: (x1, y1, x2, y2) => { // hex distance, odd rows shifted east
    const toCube = (x, y) => { const q = x - (y - (y & 1)) / 2; return [q, y, -q - y]; };
    const a = toCube(x1, y1), b = toCube(x2, y2);
    return Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), Math.abs(a[2] - b[2]));
  },
};
g.GameInfo = { Maps: { lookup: () => ({ PlayersLandmass1: 3, PlayersLandmass2: 1, NumNaturalWonders: 8, LakeGenerationFrequency: 25 }) } };
g.Players = { getAliveMajorIds: () => Array.from({ length: nPlayers }, (_, i) => i) };
g.StartPositioner = { setStartPosition: (p, id) => { starts[id] = p; }, getStartPosition: (id) => (id in starts ? starts[id] : -1) };
const features = {}, resources = {}, riverInfo = {};
let elevationSet = 0;
Object.assign(g.TerrainBuilder, {
  // MOCK_STRICT=1: wonders only fit on hills (exercises the "prepare" fallback)
  canHaveFeatureParam: (x, y, p) => !(process.env.MOCK_STRICT && p.Feature >= 7 && terrain[idx(x, y)] !== 3),
  setFeatureType: (x, y, p) => { features[idx(x, y)] = p.Feature; },
  setRiverInfo: (x, y, dir, type) => { if (dir === undefined || type === undefined) throw new Error("bad river args"); riverInfo[idx(x, y)] = [dir, type]; },
  setCustomRiverName: () => {},
  setElevation: (a) => { if (a.length !== W * H) throw new Error("elevation size " + a.length); elevationSet = a.length; },
  generateCliffsFromElevation: rec("generateCliffsFromElevation"),
  getRandomNumber: (n) => Math.floor(Math.random() * n),
});
const lookupTable = (prefix) => ({ lookup: (t) => (typeof t === "string" && t.startsWith(prefix) ? { $index: t.length } : null) });
g.GameInfo.Features = Object.assign(["FOREST","RAINFOREST","MANGROVE","MARSH","SAVANNA_WOODLAND","TAIGA","REEF","IGUAZU_FALLS","ZHANGJIAJIE","GRAND_CANYON","TORRES_DEL_PAINE","REDWOOD_FOREST"].map((n, i) => ({ FeatureType: "FEATURE_" + n, $index: i })),
  { lookup(t) { return this.find((r) => r.FeatureType === t) || null; } });
g.GameInfo.Resources = lookupTable("RESOURCE_");
g.GameInfo.Feature_NaturalWonders = ["THERA", "MOUNT_FUJI", "NACHI_FALLS", "MOUNT_EVEREST"]
  .map((n, i) => ({ FeatureType: "FEATURE_" + n, $hash: 100 + i, Direction: -1, PlacementPercentage: 100 }));
g.ResourceTypes = { NO_RESOURCE: -1 };
g.ResourceBuilder = { canHaveResource: () => true, setResourceType: (x, y, r) => { resources[idx(x, y)] = r; } };
g.DirectionTypes = { DIRECTION_NORTHEAST: 0, DIRECTION_EAST: 1, DIRECTION_SOUTHEAST: 2, DIRECTION_SOUTHWEST: 3, DIRECTION_WEST: 4, DIRECTION_NORTHWEST: 5 };
g.RiverTypes = { RIVER_MINOR: 1, RIVER_NAVIGABLE: 2 };
const handlers = {};
g.engine = { on: (ev, fn) => { handlers[ev] = fn; }, call: (name, p) => { calls.push(name); } };

// ---- rewrite base-standard imports to the mocks ----
const mockUrl = pathToFileURL(join(here, "mocks", "base-standard.mjs")).href;
const patched = src.replace(/from '\/base-standard\/[^']+'/g, `from '${mockUrl}'`);
const tmp = join(mkdtempSync(join(tmpdir(), "civmap-")), "script.mjs");
writeFileSync(tmp, patched);
const mocks = await import(mockUrl);
mocks.setStartHook(starts);
await import(pathToFileURL(tmp).href);

handlers.RequestMapInitData({ width: 0, height: 0, mapSize: 99 });
await handlers.GenerateMap();

// ---- checks ----
const errors = [];
let land = 0, home = 0, dist = 0, badBiome = 0;
for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
  const i = idx(x, y);
  const ch = MAP && src; // keep linter quiet
  if (terrain[i] > 1) { land++; if (region[i] === 1) home++; if (region[i] === 2) dist++; if (biome[i] < 0) badBiome++; }
}
if (badBiome) errors.push(`${badBiome} land tiles without biome`);
// river directions must point to the next tile of the same river
for (const r of MAP.rivers || []) {
  for (let i = 0; i + 1 < r.path.length; i++) {
    const [x, y] = r.path[i], [nx, ny] = r.path[i + 1];
    if (g.GameplayMap.getPlotDistance(x, y, nx, ny) !== 1) { errors.push(`river ${r.name} gap at ${x},${y}`); break; }
  }
}
console.log(`features=${Object.keys(features).length} resources(hints)=${Object.keys(resources).length} riverTiles=${Object.keys(riverInfo).length} elevation=${elevationSet}`);
const startIds = Object.keys(starts);
if (startIds.length !== nPlayers) errors.push(`starts for ${startIds.length}/${nPlayers} players`);
for (const id of startIds) {
  const p = starts[id], x = p % W, y = Math.floor(p / W);
  if (terrain[p] <= 1) errors.push(`player ${id} starts in water at ${x},${y}`);
}
const failed = calls.filter((c) => c.startsWith("FAILED"));
console.log(`grid ${W}x${H}  land=${land} homeland=${home} distant=${dist}`);
console.log(`starts: ${startIds.map((id) => { const p = starts[id]; return `${id}@(${p % W},${H - 1 - Math.floor(p / W)})`; }).join(" ")}  [col,row as in terrain.txt]`);
console.log(`engine calls: ${[...new Set(calls)].join(", ")}`);
if (errors.length) { console.log("ERRORS:\n  " + errors.join("\n  ")); process.exit(1); }
console.log("MOCK RUN OK");
