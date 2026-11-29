// Reveals the whole map for human players once the game UI is up.
// Uses the same calls Firaxis' own tuner panel uses (WorldBuilder.MapPlots / Visibility).
console.warn("[revelar-mapa] loaded");
let done = false;
function revealAll() {
    if (done) return;
    let n = 0;
    try {
        for (const id of Players.getAliveMajorIds()) {
            const p = Players.get(id);
            if (!p || !p.isHuman) continue;
            if (typeof WorldBuilder !== "undefined" && WorldBuilder.MapPlots) {
                WorldBuilder.MapPlots.setAllRevealed(id, true);
            } else if (typeof Visibility !== "undefined" && Visibility.revealAllPlots) {
                Visibility.revealAllPlots(id);
            } else {
                console.warn("[revelar-mapa] no reveal API in this context");
                return;
            }
            n++;
        }
        done = n > 0;
        console.warn("[revelar-mapa] revealed for " + n + " human player(s)");
    } catch (e) {
        console.error("[revelar-mapa] failed: " + e);
    }
}
engine.whenReady.then(() => {
    setTimeout(revealAll, 3000);
    engine.on("PlayerTurnActivated", () => setTimeout(revealAll, 500));
});
