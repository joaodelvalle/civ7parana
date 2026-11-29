"""Copy a built mod into the Civ VII Mods folder."""
import os
import platform
import shutil
from pathlib import Path


def mods_folder():
    """Where Civ VII looks for local mods (override with CIV7_MODS_DIR)."""
    env = os.environ.get("CIV7_MODS_DIR")
    if env:
        return Path(env)
    system = platform.system()
    if system == "Windows":
        return Path(os.environ["LOCALAPPDATA"]) / "Firaxis Games" / "Sid Meier's Civilization VII" / "Mods"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Civilization VII" / "Mods"
    return Path.home() / "My Games" / "Sid Meier's Civilization VII" / "Mods"


def log_folder():
    system = platform.system()
    if system == "Windows":
        return Path(os.environ["LOCALAPPDATA"]) / "Firaxis Games" / "Sid Meier's Civilization VII" / "Logs"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Civilization VII" / "Logs"
    return Path.home() / "My Games" / "Sid Meier's Civilization VII" / "Logs"


def deploy(mod_dir):
    target_root = mods_folder()
    if not target_root.parent.exists():
        raise SystemExit(
            f"Não achei a pasta do Civ VII em {target_root.parent}.\n"
            "Abra o jogo uma vez, ou defina CIV7_MODS_DIR com o caminho da pasta Mods.")
    target_root.mkdir(exist_ok=True)
    target = target_root / mod_dir.name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(mod_dir, target)
    return target
