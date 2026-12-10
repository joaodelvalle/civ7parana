"""Turn a map project into a Civ VII mod folder under build/<mod-id>/."""
import json
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from .project import BUILD_DIR, ROOT

TEMPLATE = Path(__file__).resolve().parent / "templates" / "map-script.js"


def _mouth(proj, river):
    """Water tile the river's last tile drains into (lake/sea first, else another
    river), so the last river segment points into it instead of ending blind."""
    from .checks import neighbors
    path = [tuple(p) for p in river["path"]]
    if len(path) < 2:
        return None
    own = set(path)
    last = path[-1]
    cands = [n for n in neighbors(*last, proj.width, proj.height)
             if n not in own and proj.rows[n[1]][n[0]] in ".~="]
    if not cands:
        return None
    prev = path[-2]
    # prefer open water, then the tile most in line with the flow
    def score(n):
        straight = abs((n[0] - last[0]) - (last[0] - prev[0])) + abs((n[1] - last[1]) - (last[1] - prev[1]))
        return (proj.rows[n[1]][n[0]] == "=", straight)
    return list(min(cands, key=score))


def build(proj):
    s = proj.settings
    mod_id = proj.mod_id
    out = BUILD_DIR / mod_id
    if out.exists():
        shutil.rmtree(out)
    (out / "config").mkdir(parents=True)
    (out / "data").mkdir()
    (out / "maps").mkdir()

    script_name = f"{proj.key}-map.js"
    script_ref = f"{{{mod_id}}}maps/{script_name}"
    size_type = f"MAPSIZE_{proj.key.upper().replace('-', '_')}_{proj.width}X{proj.height}"
    players = s["players"]

    # ---- map script ----
    H = proj.height

    def gxy(cr):
        return [cr[0], H - 1 - cr[1]]       # terrain.txt [col,row] -> game [x,y]

    map_json = {
        "name": s["name"], "width": proj.width, "height": proj.height,
        "latitude": s["latitude"], "wrapX": bool(s["wrapX"]),
        "options": s["options"], "starts": s.get("starts", []),
        "rivers": [dict({"name": r["name"], "kind": r["kind"], "path": [gxy(p) for p in r["path"]]},
                        **({"mouth": gxy(m)} if (m := _mouth(proj, r)) else {}))
                   for r in proj.rivers],
        "wonders": [dict(w, at=gxy(w["at"])) for w in s.get("wonders", [])],
        "resourceHints": [dict(h, hexes=[gxy(x) for x in h["hexes"]]) for h in s.get("resourceHints", [])],
        # elevation rows are stored north-first like terrain.txt; flatten to game index y*W+x
        "elevation": [v for row in reversed(proj.elevation) for v in row] if proj.elevation else [],
    }
    js = TEMPLATE.read_text(encoding="utf-8")
    import datetime
    import subprocess
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        rev = "?"
    build_id = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " git " + (rev or "?")
    (out / "BUILD.txt").write_text(build_id + "\n", encoding="utf-8")
    js = (js.replace("{{FILE_NAME}}", script_name)
            .replace("{{BUILD_ID}}", build_id)
            .replace("{{MAP_KEY}}", proj.key)
            .replace("{{MAP_JSON}}", json.dumps(map_json, ensure_ascii=False))
            .replace("{{TERRAIN_ROWS}}", _js_rows(proj.rows))
            .replace("{{REGION_ROWS}}", _js_rows(proj.regions))
            .replace("{{FEATURE_ROWS}}", _js_rows(proj.features)))
    (out / "maps" / script_name).write_text(js, encoding="utf-8")

    ui_items = ""
    text_group = ""
    named = [dict(w, feature=f) for w in s.get("wonders", []) if w.get("name")
             for f in w.get("features", [w.get("feature")])[:1]]   # only the real one; fallbacks keep their names
    if named:
        (out / "text").mkdir()
        en = "".join(f'    <Replace Tag="LOC_{w["feature"]}_NAME">\n      <Text>{escape(w["name"])}</Text>\n    </Replace>\n' for w in named)
        pt = "".join(f'    <Replace Tag="LOC_{w["feature"]}_NAME" Language="pt_BR">\n      <Text>{escape(w["name"])}</Text>\n    </Replace>\n' for w in named)
        (out / "text" / "wonders_en.xml").write_text(
            f'<?xml version="1.0" encoding="utf-8"?>\n<Database>\n  <EnglishText>\n{en}  </EnglishText>\n</Database>\n', encoding="utf-8")
        (out / "text" / "wonders_pt_BR.xml").write_text(
            f'<?xml version="1.0" encoding="utf-8"?>\n<Database>\n  <LocalizedText>\n{pt}  </LocalizedText>\n</Database>\n', encoding="utf-8")
        # loaded last so wonder DLCs insert their own text first and we only replace it
        text_group = f"""
    <ActionGroup id="{mod_id}-text" scope="game" criteria="always">
      <Properties>
        <LoadOrder>5000</LoadOrder>
      </Properties>
      <Actions>
        <UpdateText>
          <Item>text/wonders_en.xml</Item>
          <Item locale="pt_BR">text/wonders_pt_BR.xml</Item>
        </UpdateText>
      </Actions>
    </ActionGroup>"""
    if proj.cities:
        (out / "ui").mkdir(exist_ok=True)
        names_js = (TEMPLATE.parent / "city-names.js").read_text(encoding="utf-8")
        cities = [{"name": c["name"], "x": c["hex"][0], "y": H - 1 - c["hex"][1], "pop": c.get("pop", 0)}
                  for c in proj.cities]
        names_js = (names_js.replace("{{CITIES}}", json.dumps(cities, ensure_ascii=False))
                    .replace("{{WIDTH}}", str(proj.width)).replace("{{HEIGHT}}", str(proj.height)))
        rpath = proj.path / "city-restore.json"
        restore = json.loads(rpath.read_text(encoding="utf-8")) if rpath.exists() else {}
        names_js = names_js.replace("{{RESTORE}}", json.dumps(restore, ensure_ascii=False))
        (out / "ui" / "city-names.js").write_text(names_js, encoding="utf-8")
        if (s.get("rules") or {}).get("refundInfluencePenalties"):
            (out / "ui" / "sandbox.js").write_text(
                (TEMPLATE.parent / "sandbox.js").read_text(encoding="utf-8"), encoding="utf-8")
        (out / "ui" / "diag-influence.js").write_text(
            (TEMPLATE.parent / "diag-influence.js").read_text(encoding="utf-8"), encoding="utf-8")
        ui_items += """
        <UIScripts>
          <Item>ui/city-names.js</Item>
          <Item>ui/diag-influence.js</Item>""" + ("""
          <Item>ui/sandbox.js</Item>""" if (s.get("rules") or {}).get("refundInfluencePenalties") else "") + """
        </UIScripts>"""

    name = s["name"]
    desc = s["description"]

    # ---- map icon (map-select screen) ----
    shell_extra = ""
    if proj.regions:
        from . import logo
        (out / "icons").mkdir(exist_ok=True)
        icon_file = f"{proj.key}-map.png"
        logo.render_icon(proj, out / "icons" / icon_file)
        icon_js = ((TEMPLATE.parent / "map-icon.js").read_text(encoding="utf-8")
                   .replace("{{MOD_ID}}", mod_id).replace("{{ICON_FILE}}", icon_file)
                   .replace("{{MAP_NAME}}", json.dumps(s["name"], ensure_ascii=False)))
        (out / "ui").mkdir(exist_ok=True)
        (out / "ui" / "map-icon.js").write_text(icon_js, encoding="utf-8")
        shell_extra = f"""
        <ImportFiles>
          <Item>icons/{icon_file}</Item>
        </ImportFiles>
        <UIScripts>
          <Item>ui/map-icon.js</Item>
        </UIScripts>"""

    # ---- optional rule changes (map.json settings.rules) ----
    rule_items = ""
    rules = s.get("rules") or {}
    drop = []
    if rules.get("noRazeInfluencePenalty"):
        drop.append(("TRAIT_MOD_NEGATIVE_INFLUENCE_RAZED_SETTLEMENTS", "arrasar: -2 influência/turno por assentamento (escala com a era)"))
    if rules.get("noConquestInfluencePenalty"):
        drop.append(("TRAIT_MOD_NEGATIVE_INFLUENCE_CONQUERED_SETTLEMENTS", "conquistar: -2 influência/turno por assentamento (escala com a era)"))
    if rules.get("noOverCapHappinessPenalty"):
        drop.append(("TRAIT_MOD_PENALTY_OVER_SETTLEMENT_CAP_SETTLEMENTS", "acima do limite: -5 felicidade em cada assentamento por assentamento excedente"))
    if drop:
        (out / "data").mkdir(exist_ok=True)
        sql = ["-- Optional rule changes from map.json \"rules\". The age modules attach these",
               "-- modifiers to every civ trait; this group loads late (LoadOrder) to run after them.",
               "-- Applies to NEW games: a saved game keeps the modifiers it already has."]
        for mid, why in drop:
            sql.append(f"-- {why}")
            sql.append(f"DELETE FROM TraitModifiers WHERE ModifierId = '{mid}';")
        (out / "data" / "rules.sql").write_text("\n".join(sql) + "\n", encoding="utf-8")
        rule_items = f"""
    <ActionGroup id="{mod_id}-rules" scope="game" criteria="always">
      <Properties>
        <LoadOrder>6000</LoadOrder>
      </Properties>
      <Actions>
        <UpdateDatabase>
          <Item>data/rules.sql</Item>
        </UpdateDatabase>
      </Actions>
    </ActionGroup>"""

    # ---- .modinfo ----
    modinfo = f"""<?xml version="1.0" encoding="utf-8"?>
<Mod id="{mod_id}" version="1" xmlns="ModInfo">
  <Properties>
    <Name>{escape(name)}</Name>
    <Description>{escape(desc)}</Description>
    <Authors>{escape(s['author'])}</Authors>
    <Package>Mod</Package>
    <AffectsSavedGames>1</AffectsSavedGames>
  </Properties>
  <Dependencies>
    <Mod id="base-standard" title="LOC_MODULE_BASE_STANDARD_NAME"/>
  </Dependencies>
  <ActionCriteria>
    <Criteria id="always">
      <AlwaysMet></AlwaysMet>
    </Criteria>
  </ActionCriteria>
  <ActionGroups>
    <ActionGroup id="{mod_id}-shell" scope="shell" criteria="always">
      <Actions>
        <UpdateDatabase>
          <Item>config/config.xml</Item>
        </UpdateDatabase>{shell_extra}
      </Actions>
    </ActionGroup>
    <ActionGroup id="{mod_id}-game" scope="game" criteria="always">
      <Actions>
        <UpdateDatabase>
          <Item>data/maps.xml</Item>
        </UpdateDatabase>{ui_items}
      </Actions>
    </ActionGroup>{text_group}{rule_items}
  </ActionGroups>
</Mod>
"""
    (out / f"{mod_id}.modinfo").write_text(modinfo, encoding="utf-8")

    # ---- shell config (setup screen) ----
    size_label = f"{proj.width} x {proj.height}"
    config = f"""<?xml version="1.0" encoding="utf-8"?>
<Database>
  <Maps>
    <Row File="{script_ref}" Name={quoteattr(name)} Description={quoteattr(desc)} SortIndex="90" MapCategoryType="{s.get('mapCategory', 'MAP_CATEGORY_REGIONAL')}"/>
  </Maps>
  <UnsupportedValuesByAge>
    <Row AgeType="AGE_EXPLORATION" Domain="StandardMaps" Value="{script_ref}"/>
    <Row AgeType="AGE_MODERN" Domain="StandardMaps" Value="{script_ref}"/>
  </UnsupportedValuesByAge>
  <MapSizes>
    <Row Domain="StandardMapSizes" MapSizeType="{size_type}" Name="{size_label}" Description="{size_label}" MinPlayers="{players['min']}" MaxPlayers="{players['max']}" MaxHumans="{players['max']}" DefaultPlayers="{players['default']}" SortIndex="90"/>
    <Row Domain="DistantLandsMapSizes" MapSizeType="{size_type}" Name="{size_label}" Description="{size_label}" MinPlayers="{players['min']}" MaxPlayers="{players['max']}" MaxHumans="{players['max']}" DefaultPlayers="{players['default']}" SortIndex="90"/>
  </MapSizes>
  <SupportedValuesByMap>
    <Row Map="{script_ref}" Domain="StandardMapSizes" Value="{size_type}"/>
    <Row Map="{script_ref}" Domain="DistantLandsMapSizes" Value="{size_type}"/>
  </SupportedValuesByMap>
  <ParameterDependencies>
    <Row ParameterID="MapSeaLevel" ConfigurationGroup="Map" ConfigurationKey="MapScript" Operator="NotEquals" ConfigurationValue="{script_ref}"/>
  </ParameterDependencies>
</Database>
"""
    (out / "config" / "config.xml").write_text(config, encoding="utf-8")

    # ---- gameplay data (map size row) ----
    rows = max(2, round(proj.height / 16))
    cols = max(2, round(proj.width / 24))
    maps_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<Database>
  <Types>
    <Replace Type="{size_type}" Kind="KIND_MAPSIZE"/>
  </Types>
  <Maps>
    <Row MapSizeType="{size_type}" Name="{size_label}" Description="{size_label}" DefaultPlayers="{players['default']}" PlayersLandmass1="{players['homeland']}" PlayersLandmass2="{players['distant']}" GridWidth="{proj.width}" GridHeight="{proj.height}" NumNaturalWonders="{s['naturalWonders']}" OceanWidth="4" LakeSizeCutoff="{s.get('lakeSizeCutoff', 250)}" LakeGenerationFrequency="25" Continents="2" StartSectorRows="{rows}" StartSectorCols="{cols}"/>
  </Maps>
</Database>
"""
    (out / "data" / "maps.xml").write_text(maps_xml, encoding="utf-8")
    return out


def pack(mod_dir):
    zip_path = mod_dir.parent / f"{mod_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(mod_dir.rglob("*")):
            if f.is_file():
                z.write(f, Path(mod_dir.name) / f.relative_to(mod_dir))
    return zip_path


def _js_rows(rows):
    if not rows:
        return "[]"
    return "[\n" + ",\n".join("    " + json.dumps(r) for r in rows) + "\n]"
