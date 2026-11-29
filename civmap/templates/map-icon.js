// {{MOD_ID}}: icon for the map card on the map-select screen.
// The game picks map icons from a fixed list of its own maps (by name), so a
// modded map gets an empty icon ("blp:.png"). This shell script finds that
// empty icon on our card and points it at the mod's own picture.
const MAP_NAME = {{MAP_NAME}};
const ICON_URL = "url('fs://game/{{MOD_ID}}/icons/{{ICON_FILE}}')";

function patchMapIcon() {
    try {
        const els = document.querySelectorAll("[style*='blp:.png']");
        for (const el of els) {
            let card = el, hit = false;
            for (let i = 0; i < 4 && card && !hit; i++) {
                card = card.parentElement;
                hit = !!card && (card.textContent || "").toLowerCase().indexOf(MAP_NAME.toLowerCase()) >= 0;
            }
            if (hit) el.style.backgroundImage = ICON_URL;
        }
    } catch (e) { console.error("[{{MOD_ID}}] map icon: " + e); }
}

let pending = false;
const observer = new MutationObserver(() => {
    if (pending) return;
    pending = true;
    setTimeout(() => { pending = false; patchMapIcon(); }, 100);
});
observer.observe(document.body, { childList: true, subtree: true });
patchMapIcon();
console.log("[{{MOD_ID}}] map icon script loaded");
