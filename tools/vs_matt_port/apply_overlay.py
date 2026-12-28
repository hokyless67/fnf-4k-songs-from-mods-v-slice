#!/usr/bin/env python3
"""Bake mods/vs-matt-4k into a Funkin.assets checkout.

The release build packs the upstream `assets` tree (see project.hxp), so the
generated mod files are overlaid directly onto the matching asset libraries
and the vanilla levels, songs and level-only art are removed first.

Usage:
  python tools/vs_matt_port/apply_overlay.py [--assets PATH] [--mod PATH]
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_ASSETS = ROOT / "assets"
DEFAULT_MOD = ROOT / "mods" / "vs-matt-4k"

# Vanilla level asset libraries (project.hxp maps each of these into its own library).
VANILLA_LEVEL_DIRS = [
    "tutorial", "week1", "week2", "week3", "week4", "week5", "week6", "week7",
    "weekend1", "sserafim",
]

# Directories whose *contents* are vanilla-only and should be emptied while
# keeping the directory itself (project.hxp registers those directories).
CLEARED_DIRS = [
    "preload/data/levels",
    "preload/data/songs",
    "songs",
    "videos/videos",
    "preload/images/storymenu/titles",
    "preload/images/storymenu/props",
    "preload/images/freeplay/icons",
    # Scripted vanilla level wrappers instantiate on registry load and read the
    # removed level JSON above, throwing at startup if left in the build.
    "preload/scripts/levels",
] + VANILLA_LEVEL_DIRS

# mod directory -> assets directory
DIR_MAP = [
    ("data", "preload/data"),
    ("images", "preload/images"),
    ("scripts", "preload/scripts"),
    ("shaders", "preload/shaders"),
    ("fonts", "fonts"),
    ("songs", "songs"),
    ("sounds", "shared/sounds"),
    ("videos/videos", "videos/videos"),
]


def clear_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for entry in path.iterdir():
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def copy_tree(src: Path, dst: Path) -> int:
    count = 0
    dst.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in files:
            shutil.copy2(Path(root) / name, target_dir / name)
            count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, default=DEFAULT_ASSETS)
    parser.add_argument("--mod", type=Path, default=DEFAULT_MOD)
    args = parser.parse_args()

    assets = args.assets.resolve()
    mod = args.mod.resolve()
    if not assets.is_dir():
        print(f"assets directory not found: {assets}", file=sys.stderr)
        return 1
    if not mod.is_dir():
        print(f"mod overlay directory not found: {mod}", file=sys.stderr)
        return 1

    for rel in CLEARED_DIRS:
        clear_dir(assets / rel)

    # storymenu/difficulties and shared UI stay; remove only vanilla level art
    # for song capsules/titles that do not belong to the port.
    copied = 0
    for src_rel, dst_rel in DIR_MAP:
        src = mod / src_rel
        if not src.is_dir():
            continue
        copied += copy_tree(src, assets / dst_rel)

    print(f"Removed vanilla levels/songs and copied {copied} overlay files into {assets}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
