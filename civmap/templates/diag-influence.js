// Diagnostic only, changes nothing in the game: every turn, write to UI.log
// where the local player's Influence goes. Look for "[civmap-influence]".
// The yields report only shows "Other" = empire total minus the cities, so
// this lists everything at empire level the UI scripts can see.

function L(m) { console.warn("[civmap-influence] " + m); }

function methods(obj) {
    const out = new Set();
    try {
        let p = obj;
        for (let i = 0; i < 3 && p; i++) {
            for (const k of Object.getOwnPropertyNames(p)) if (k !== "constructor") out.add(k);
            p = Object.getPrototypeOf(p);
        }
    } catch (e) { /* ignore */ }
    return [...out].sort().join(",");
}

function pname(id) {
    try {
        const p = Players.get(id);
        if (!p) return String(id);
        return id + ":" + Locale.compose(p.civilizationName || p.name || "") ;
    } catch (e) { return String(id); }
}

let describedApis = false;

function report(tag) {
    try {
        const me = GameContext.localPlayerID;
        const player = Players.get(me);
        if (!player) return;
        const Y = YieldTypes.YIELD_DIPLOMACY;
        const total = player.Stats ? player.Stats.getNetYield(Y) : NaN;
        let cities = 0, n = 0;
        for (const c of (player.Cities ? player.Cities.getCities() : [])) {
            try { cities += c.Yields.getNetYield(Y); n++; } catch (e) { /* ignore */ }
        }
        const bal = player.DiplomacyTreasury ? player.DiplomacyTreasury.diplomacyBalance : NaN;
        L(`${tag} turn ${Game.turn}: balance ${bal}, net ${total?.toFixed?.(1)}, from ${n} cities ${cities.toFixed(1)}, other ${(total - cities).toFixed(1)}`);

        // every diplomatic event that involves us, from any player's list
        const seen = new Set();
        const lines = [];
        for (const pid of Players.getAliveIds()) {
            let evs = [];
            try { evs = Game.Diplomacy.getPlayerEvents(pid) || []; } catch (e) { continue; }
            for (const ev of evs) {
                if (seen.has(ev.uniqueID)) continue;
                seen.add(ev.uniqueID);
                if (ev.initialPlayer !== me && ev.targetPlayer !== me) continue;
                let comp = "";
                try {
                    const cd = Game.Diplomacy.getCompletionData(ev.uniqueID);
                    if (cd) comp = ` progress/turn ${cd.progressPerTurn} turnsLeft ${cd.turnsToCompletion}`;
                } catch (e) { /* ignore */ }
                lines.push(`${ev.actionTypeName || ev.actionType} "${Locale.compose(ev.name || "")}" ${pname(ev.initialPlayer)} -> ${pname(ev.targetPlayer)}` +
                    ` since turn ${ev.gameTurnStart} revealed=${ev.revealed}${comp}`);
            }
        }
        L(`${lines.length} diplomatic actions involving us`);
        for (const l of lines) L("  " + l);

        // wars
        const wars = [];
        for (const pid of Players.getAliveIds()) {
            try { if (pid !== me && player.Diplomacy && player.Diplomacy.isAtWarWith(pid)) wars.push(pname(pid)); } catch (e) { /* ignore */ }
        }
        L("at war with: " + (wars.join(", ") || "nobody"));

        if (!describedApis) {
            describedApis = true;
            L("api Stats: " + methods(player.Stats));
            L("api DiplomacyTreasury: " + methods(player.DiplomacyTreasury));
            L("api player.Diplomacy: " + methods(player.Diplomacy));
            L("api Game.Diplomacy: " + methods(Game.Diplomacy));
        }
    } catch (e) { L("report failed: " + e); }
}

engine.whenReady.then(() => {
    setTimeout(() => report("load"), 4000);
    engine.on("LocalPlayerTurnBegin", () => report("turn-begin"));
    L("loaded");
});
