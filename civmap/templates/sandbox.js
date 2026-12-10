// Sandbox fix for games started before the rule changes (map.json "rules"):
// each turn, give back the Influence the empire loses outside its cities
// ("Other" in the yields report: penalties for conquered and razed settlements,
// which a saved game keeps). In games without those penalties "Other" is ~0
// and this does nothing. Look for "[civmap-sandbox]" in UI.log.

function S(m) { console.warn("[civmap-sandbox] " + m); }

let lastTurn = -1;
function refund() {
    try {
        if (Game.turn === lastTurn) return;
        const me = GameContext.localPlayerID;
        const player = Players.get(me);
        if (!player || !player.DiplomacyTreasury || !player.Stats) return;
        const Y = YieldTypes.YIELD_DIPLOMACY;
        let cities = 0;
        for (const c of player.Cities.getCities()) {
            try { cities += c.Yields.getNetYield(Y); } catch (e) { /* ignore */ }
        }
        const other = player.Stats.getNetYield(Y) - cities;
        if (!(other < -0.5)) return;
        lastTurn = Game.turn;
        const before = player.DiplomacyTreasury.diplomacyBalance;
        player.DiplomacyTreasury.changeDiplomacyBalance(Math.round(-other));
        const after = player.DiplomacyTreasury.diplomacyBalance;
        S(`turn ${Game.turn}: other ${other.toFixed(1)} -> refunded ${Math.round(-other)} (balance ${before} -> ${after})`);
    } catch (e) { S("refund failed: " + e); }
}

engine.whenReady.then(() => {
    engine.on("LocalPlayerTurnBegin", refund);
    setTimeout(refund, 3000);
    S("loaded");
});
