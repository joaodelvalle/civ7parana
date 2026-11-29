#!/usr/bin/env python3
"""civ7-map-builder — build, preview and install custom Civilization VII maps.

  python civmap.py new <nome> [--width 60 --height 40 --seed 1 --distant]
  python civmap.py from-image <nome> <imagem.png> --width 80 --height 50
  python civmap.py preview <nome>          -> build/<nome>-preview.png
  python civmap.py check <nome>            -> validates the map
  python civmap.py build <nome>            -> build/<mod-id>/ (the mod folder)
  python civmap.py deploy <nome>           -> build + copy into Civ VII's Mods folder
  python civmap.py pack <nome>             -> build + zip, to share
  python civmap.py generate parana         -> rebuild maps/parana/ from geodata (needs data/raw/)
  python civmap.py test [nome]             -> build + run the map script in the fake engine (Node)
  python civmap.py logs                    -> [civmap] lines from the last game log
  python civmap.py list
"""
import argparse
import json
import sys

from civmap import build as builder
from civmap import deploy as deployer
from civmap import preview as previewer
from civmap.project import BUILD_DIR, DEFAULT_SETTINGS, MAPS_DIR, MapProject, slug


def cmd_new(a):
    from civmap.generators import procedural
    key = slug(a.name)
    path = MAPS_DIR / key
    if path.exists() and not a.force:
        sys.exit(f"{path} já existe (use --force para sobrescrever)")
    distant = [(0.86, 0.5, 0.1, 0.3)] if a.distant else None
    main = [(0.42 if a.distant else 0.5, 0.5, 0.36 if a.distant else 0.42, 0.45)]
    rows, regions = procedural.generate(a.width, a.height, seed=a.seed, blobs=main,
                                        distant_blobs=distant, land_pct=a.land)
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))
    settings["name"] = a.name
    settings["seed"] = a.seed
    if a.distant:
        settings["players"].update({"homeland": 3, "distant": 1})
    proj = MapProject(key, path, settings, rows, regions)
    proj.validate()
    proj.save()
    print(f"Criado maps/{key}/  ({a.width}x{a.height})")
    _preview(proj)


def cmd_from_image(a):
    from civmap.generators import from_image
    key = slug(a.name)
    path = MAPS_DIR / key
    rows = from_image.from_image(a.image, a.width, a.height, auto_biomes=a.auto_biomes)
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))
    settings["name"] = a.name
    proj = MapProject(key, path, settings, rows, [])
    proj.validate()
    proj.save()
    print(f"Criado maps/{key}/ a partir de {a.image}")
    _preview(proj)


def _preview(proj):
    BUILD_DIR.mkdir(exist_ok=True)
    out = previewer.render(proj, BUILD_DIR / f"{proj.key}-preview.png")
    print(f"Preview: {out}")
    return out


def cmd_preview(a):
    _preview(MapProject.load(a.name))


def cmd_check(a):
    proj = MapProject.load(a.name)
    st = proj.stats()
    print(f"OK  {proj.settings['name']}  {st['size']}  terra={st['land_pct']}%  "
          f"distant={st['distant_land_tiles']} tiles  mod-id={proj.mod_id}")
    p = proj.settings["players"]
    land_per_player = st["land_tiles"] / max(1, p["max"])
    if land_per_player < 40:
        print(f"  aviso: só ~{land_per_player:.0f} tiles de terra por jogador com {p['max']} jogadores")
    if p["distant"] > 0 and st["distant_land_tiles"] == 0:
        print("  aviso: players.distant > 0 mas não há Distant Lands (region.txt)")
    from civmap import checks
    checks.report(proj)
    if proj.elevation:
        from civmap import elevation
        elevation.navigation_report(proj)
    return proj


def cmd_build(a):
    proj = cmd_check(a)
    out = builder.build(proj)
    print(f"Mod gerado: {out}")
    return out


def cmd_deploy(a):
    out = cmd_build(a)
    target = deployer.deploy(out)
    print(f"Instalado em: {target}")
    print("No jogo: Conteúdo adicional > Mods > ative o mapa; depois Criar jogo > Tipo de mapa.")


def cmd_pack(a):
    out = cmd_build(a)
    print(f"Zip: {builder.pack(out)}")


def cmd_logs(a):
    folder = deployer.log_folder()
    log = folder / "Scripting.log"
    if not log.exists():
        sys.exit(f"Não achei {log}")
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    hits = [ln for ln in lines if "[civmap]" in ln or "Error" in ln or "error" in ln]
    print("\n".join(hits[-a.lines:]) or "(nenhuma linha [civmap] no log)")


def cmd_generate(a):
    if a.name != "parana":
        sys.exit("Só existe gerador geográfico para 'parana' por enquanto.")
    from civmap.geo import parana
    proj = parana.build()
    _preview(proj)


def cmd_test(a):
    import subprocess
    from pathlib import Path
    names = [a.name] if a.name else [p.name for p in sorted(MAPS_DIR.iterdir()) if (p / "map.json").exists()]
    runner = Path(__file__).resolve().parent / "tests" / "js" / "run-mock.mjs"
    failed = []
    for name in names:
        proj = MapProject.load(name)
        out = builder.build(proj)
        script = out / "maps" / f"{proj.key}-map.js"
        for players in (4, 6, 8):
            r = subprocess.run(["node", str(runner), str(script), str(players)], capture_output=True, text=True)
            ok = r.returncode == 0 and "MOCK RUN OK" in r.stdout
            print(f"{'OK ' if ok else 'ERRO'} {name} ({players} jogadores)")
            if not ok:
                failed.append(name)
                print(r.stdout[-2000:], r.stderr[-2000:])
    if failed:
        sys.exit(1)


def cmd_list(a):
    for p in sorted(MAPS_DIR.iterdir()):
        if (p / "map.json").exists():
            print(p.name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("new", help="novo mapa procedural")
    s.add_argument("name")
    s.add_argument("--width", type=int, default=60)
    s.add_argument("--height", type=int, default=40)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--land", type=int, default=40, help="%% de terra")
    s.add_argument("--distant", action="store_true", help="adiciona uma ilha de Distant Lands")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_new)

    s = sub.add_parser("from-image", help="novo mapa a partir de uma imagem")
    s.add_argument("name")
    s.add_argument("image")
    s.add_argument("--width", type=int, default=80)
    s.add_argument("--height", type=int, default=50)
    s.add_argument("--auto-biomes", action="store_true", help="imagem é só terra (clara) / água (escura)")
    s.set_defaults(fn=cmd_from_image)

    for name, fn in (("preview", cmd_preview), ("check", cmd_check), ("build", cmd_build),
                     ("deploy", cmd_deploy), ("pack", cmd_pack)):
        s = sub.add_parser(name)
        s.add_argument("name")
        s.set_defaults(fn=fn)

    s = sub.add_parser("generate", help="gera um mapa a partir de dados geográficos")
    s.add_argument("name")
    s.set_defaults(fn=cmd_generate)

    s = sub.add_parser("test", help="testa o map script no motor simulado")
    s.add_argument("name", nargs="?")
    s.set_defaults(fn=cmd_test)

    s = sub.add_parser("logs")
    s.add_argument("--lines", type=int, default=80)
    s.set_defaults(fn=cmd_logs)
    sub.add_parser("list").set_defaults(fn=cmd_list)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
