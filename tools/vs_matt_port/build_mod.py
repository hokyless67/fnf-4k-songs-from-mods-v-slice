#!/usr/bin/env python3
"""
Builds the `vs-matt-4k` Polymod package for vanilla Friday Night Funkin' v0.8.6
from the source Psych Engine "Wii Funkin' - VS Matt" mod.

Usage: python tools/vs_matt_port/build_mod.py
"""
import os
import re
import sys
import json
import shutil
import glob
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import OrderedDict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import atlas_bounds as ab

SRC = Path(r"C:\Games\FNF\Wii Funkin' - VS Matt\mods")
BOB = Path(r"C:\Games\FNF\Bob & Bosip\assets")
MOD_ID = "vs-matt-4k"
MOD = ROOT / "mods" / MOD_ID
# Files for the default asset library (data, images, scripts, shaders, fonts)
# live directly at the mod root in v-slice; audio goes in the `songs/` library,
# and videos go in `videos/videos/` (Paths.videos() resolves assets/videos/videos/).
PRE = MOD
DATA = PRE / "data"
IMAGES = PRE / "images"
SCRIPTS = PRE / "scripts"
SHADERS = PRE / "shaders"
FONTS = PRE / "fonts"

GEN_BY = "VS Matt 4K v-slice port"
SPARROW_CACHE = {}
ATLAS_CACHE = {}
CHAR_PSYCH_CAM_X = {}
CHAR_PSYCH_CAM_Y = {}
CHAR_SRC_POS = {}
STAGE_ANCHORS = {}


# ---------------------------------------------------------------------------
# Song definitions (in-scope only: negative/old/6k/7k/9k variants excluded)
# ---------------------------------------------------------------------------
SET_KEY = "sportsgf"  # unused

SONGS = [
    {
        "id": "ruckus",
        "default": {
            "folder": "ruckus", "chart": "ruckus-hard.json", "audio": "ruckus",
            "difficulty": "hard", "rating": 6, "modchart": "ruckus", "events": True,
            "songName": "Ruckus", "scripts": "ruckus",
        },
        "variations": {
            "legacy": {
                "folder": "ruckus", "chart": "ruckus-legacy.json", "audio": "ruckus-legacy",
                "difficulty": "legacy", "rating": 7, "songName": "Ruckus Legacy",
            }
        },
    },
    {
        "id": "target-practice",
        "default": {
            "folder": "target-practice", "chart": "target-practice-hard.json", "audio": "target-practice",
            "difficulty": "hard", "rating": 7, "modchart": "target-practice", "events": True,
            "songName": "Target Practice", "scripts": "target-practice",
        },
        "variations": {
            "legacy": {
                "folder": "target-practice", "chart": "target-practice-legacy.json", "audio": "target-practice-legacy",
                "difficulty": "legacy", "rating": 8, "songName": "Target Practice Legacy",
            }
        },
    },
    {
        "id": "target-practice-wg",
        "default": {
            "folder": "target-practice-wg", "chart": "target-practice-wg-white-gloves.json", "audio": "target-practice-wg",
            "difficulty": "white-gloves", "rating": 8, "modchart": "target-practice-wg", "events": True,
            "songName": "Target Practice WG", "scripts": "target-practice-wg",
        },
        "variations": {},
    },
    {
        "id": "boxing-match",
        "default": {
            "folder": "boxing-match", "chart": "boxing-match-hard.json", "audio": "boxing-match",
            "difficulty": "hard", "rating": 8, "modchart": "boxing-match", "events": True,
            "songName": "Boxing Match", "scripts": "boxing-match",
        },
        "variations": {
            "legacy": {
                "folder": "boxing-match", "chart": "boxing-match-legacy.json", "audio": "boxing-match-legacy",
                "difficulty": "legacy", "rating": 9, "songName": "Boxing Match Legacy",
            }
        },
    },
    {
        "id": "boxing-match-wg",
        "default": {
            "folder": "boxing-match-wg", "chart": "boxing-match-wg-white-gloves.json", "audio": "boxing-match-wg",
            "difficulty": "white-gloves", "rating": 9, "modchart": "boxing-match-wg", "events": True,
            "songName": "Boxing Match WG", "scripts": "boxing-match-wg",
        },
        "variations": {},
    },
    {
        "id": "sporting",
        "default": {
            "folder": "sporting", "chart": "sporting-hard.json", "audio": "sporting",
            "difficulty": "hard", "rating": 8, "modchart": "sporting", "events": True,
            "songName": "Sporting", "scripts": "sporting",
        },
        "variations": {
            "legacy": {
                "folder": "sporting", "chart": "sporting-legacy.json", "audio": "sporting-legacy",
                "difficulty": "legacy", "rating": 9, "songName": "Sporting Legacy",
            }
        },
    },
    {
        "id": "split-ex",
        "default": {
            "root": BOB, "folder": "split", "chart": "split-ex.json", "audio": "split",
            "inst": "InstEX.ogg", "voices": "VoicesEX.ogg",
            "difficulty": "hard", "rating": 9, "songName": "Split EX",
            "scripts": "split-ex",
        },
        "variations": {},
    },
    {
        "id": "intertwined-ex",
        "default": {
            "root": BOB, "folder": "intertwined", "chart": "intertwined-ex.json", "audio": "intertwined",
            "inst": "InstEX.ogg", "voices": "VoicesEX.ogg",
            "difficulty": "hard", "rating": 9, "songName": "Intertwined EX",
            "scripts": "intertwined-ex", "noteStyle": "intertwined-ex",
            "kade_chart": True,
        },
        "variations": {},
    },
]

# All characters referenced by charts, stages, scripts and character swaps.
CHAR_IDS = [
    "sportsbf", "sportsgf", "matt", "mattRuckus1", "mattRuckus2",
    "boxing_bf", "boxingmatt",
    "wgbf", "wggf", "wgmatt2", "wgbf-fly", "wgmatt-fly",
    "wgbf-final", "wgmatt-final", "wgbf-dead", "wgbf-fly-dead", "wgbf-final-dead",
]
# icon id -> source file in mods/images/icons
ICON_FILES = {
    "bf": "icon-bf.png", "matt": "icon-matt.png", "wgmatt": "icon-wgmatt.png",
    "wgbf": "wgbf.png", "gf": None,
}

STAGES = ["arenanew", "arenawg", "boxingnightnew", "eclipsewg", "night", "ITB-Glitch"]
FINAL_OBJECT_NAMES = []  # populated by build_stages(), injected into the eclipsewg stage script
FINAL_OBJECT_DATA = []  # [name, group, x, y] for every eclipsewg final-phase object
# Characters used as the player (Boyfriend). v-slice stores the same `flipX` flag
# as Psych `flip_x` (stock bf.json uses flipX=true); Stage.addCharacter flips BF at runtime.
BF_IDS = {"sportsbf", "boxing_bf", "wgbf", "wgbf-fly", "wgbf-final", "wgbf-dead", "wgbf-fly-dead", "wgbf-final-dead"}

NEXT_CHAR = {"mattRuckus1": "matt", "mattRuckus2": "matt"}  # helper
CHAR_ALIASES = {"amor-ex": "amorex"}


def load_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def write_json(path, data, indent=2):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
        f.write("\n")


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def num(v):
    f = float(v)
    if abs(f - round(f)) < 1e-9:
        return int(round(f))
    return f


# ---------------------------------------------------------------------------
# Chart conversion
# ---------------------------------------------------------------------------
def convert_chart(song, chart_path, difficulty, kade_chart=False):
    data = load_json(chart_path)["song"]
    sections = data.get("notes", [])
    notes = []
    kind_map = {"No Animation": "no-animation"}
    for sec in sections:
        must_hit = bool(sec.get("mustHitSection", False))
        for n in sec.get("sectionNotes", []):
            if not isinstance(n, list) or len(n) < 2:
                continue
            t = float(n[0])
            d = int(n[1])
            length = float(n[2]) if len(n) > 2 and n[2] is not None else 0.0
            if t < 0 or d < 0:
                continue
            if d > 7:
                d = d % 8
            if kade_chart:
                # Kade routes lanes 4-7 to the opposite side (mustHitSection is
                # inverted for them); v-slice expects lane + 0 for player, +4 for opponent.
                lane = d % 4
                is_player = (d < 4) == must_hit
                d = lane + (0 if is_player else 4)
            elif not must_hit:
                d = d - 4 if d >= 4 else d + 4
            rec = OrderedDict()
            rec["t"] = num(round(t, 4))
            rec["d"] = d
            if length > 0:
                rec["l"] = num(round(length, 4))
            if len(n) > 3 and isinstance(n[3], str) and n[3].strip():
                k = n[3].strip()
                rec["k"] = kind_map.get(k, k.lower().replace(" ", "-"))
            notes.append(rec)
    notes.sort(key=lambda r: (r["t"], r["d"]))
    return data, notes


def build_time_changes(chart):
    bpm = float(chart.get("bpm", 100.0))
    changes = [OrderedDict([("t", 0), ("b", 0), ("bpm", num(bpm)), ("bt", [4, 4, 4, 4])])]
    sections = chart.get("notes", [])
    prev_t = 0.0
    prev_bpm = bpm
    beat = 0.0
    for sec in sections:
        if not sec.get("changeBPM"):
            continue
        nb = float(sec.get("bpm", bpm))
        if not sec.get("sectionNotes"):
            continue
        t = float(sec["sectionNotes"][0][0])
        beat = beat + (t - prev_t) / (60000.0 / prev_bpm)
        changes.append(OrderedDict([
            ("t", num(round(t, 4))), ("b", round(beat, 4)),
            ("bpm", num(nb)), ("bt", [4, 4, 4, 4]),
        ]))
        prev_t = t
        prev_bpm = nb
    return changes


def convert_events(chart):
    events = []
    for e in chart.get("events", []) or []:
        if not isinstance(e, list) or len(e) < 2:
            continue
        t = float(e[0])
        if t < 0:
            continue
        payload = e[1]
        if isinstance(payload, list) and payload and isinstance(payload[0], list):
            entries = payload
        elif isinstance(payload, list):
            entries = [payload]
        else:
            continue
        for ent in entries:
            ent = list(ent)
            if not ent:
                continue
            name = str(ent[0])
            if name == "IntroTime":
                continue  # no-op for v-slice
            vals = [("" if v is None else str(v)) for v in ent[1:]]
            while len(vals) < 2:
                vals.append("")
            rec = OrderedDict([("t", num(round(t, 4))), ("e", name)])
            rec["v"] = vals
            events.append(rec)
    events.sort(key=lambda r: r["t"])
    return events


def text_file(path, default=""):
    try:
        return Path(path).read_text(encoding="utf-8-sig").strip()
    except Exception:
        return default


def build_songs():
    song_dir = MOD / "songs"
    for spec in SONGS:
        sid = spec["id"]
        variants = [("default", spec["default"])] + list(spec.get("variations", {}).items())
        default_chart = None
        for var_id, v in variants:
            song_root = Path(v.get("root", SRC))
            folder = song_root / "data" / v["folder"]
            chart_raw, notes = convert_chart(sid, folder / v["chart"], v["difficulty"], bool(v.get("kade_chart", False)))
            time_changes = build_time_changes(chart_raw)
            is_default = var_id == "default"
            suffix = "" if is_default else "-" + var_id
            # chart file
            chart = OrderedDict()
            chart["version"] = "2.0.0"
            chart["scrollSpeed"] = {v["difficulty"]: num(round(float(chart_raw.get("speed", 1.0)), 4))}
            chart["events"] = convert_events(chart_raw) if v.get("events", False) else []
            chart["notes"] = {v["difficulty"]: notes}
            chart["generatedBy"] = GEN_BY
            chart_path = DATA / "songs" / sid / f"{sid}-chart{suffix}.json"
            if is_default:
                chart_path = DATA / "songs" / sid / f"{sid}-chart.json"
            write_json(chart_path, chart)
            # metadata
            artist = text_file(folder / "composer.txt", "Unknown")
            charter = text_file(folder / "charter.txt", "Unknown")
            meta = OrderedDict()
            meta["version"] = "2.2.4"
            meta["songName"] = v.get("songName") or chart_raw.get("song", sid)
            meta["artist"] = artist
            meta["charter"] = charter
            meta["offsets"] = {}
            play = OrderedDict()
            if is_default and spec.get("variations"):
                play["songVariations"] = list(spec["variations"].keys())
            play["difficulties"] = [v["difficulty"]]
            chars = OrderedDict()
            chars["player"] = CHAR_ALIASES.get(chart_raw.get("player1") or "bf", chart_raw.get("player1") or "bf")
            chars["girlfriend"] = CHAR_ALIASES.get(chart_raw.get("gfVersion") or "gf", chart_raw.get("gfVersion") or "gf")
            chars["opponent"] = CHAR_ALIASES.get(chart_raw.get("player2") or "dad", chart_raw.get("player2") or "dad")
            if not is_default:
                chars["instrumental"] = var_id
            chars["altInstrumentals"] = []
            chars["opponentVocals"] = []
            chars["playerVocals"] = []
            play["characters"] = chars
            play["stage"] = chart_raw.get("stage") or "mainStage"
            play["noteStyle"] = v.get("noteStyle") or ("split-ex" if sid == "split-ex" else "funkin")
            play["ratings"] = {v["difficulty"]: v["rating"]}
            play["album"] = None
            play["previewStart"] = 0
            play["previewEnd"] = 0.2
            meta["playData"] = play
            meta["generatedBy"] = GEN_BY
            meta["timeFormat"] = "ms"
            meta["timeChanges"] = time_changes
            meta_path = DATA / "songs" / sid / (f"{sid}-metadata{suffix}.json")
            if is_default:
                meta_path = DATA / "songs" / sid / f"{sid}-metadata.json"
            write_json(meta_path, meta)
            default_chart = chart_raw if is_default else default_chart
            # audio
            src_audio = song_root / "songs" / v["audio"]
            dst_audio = song_dir / sid
            dst_audio.mkdir(parents=True, exist_ok=True)
            for out_kind, src_name in (("Inst", v.get("inst", "Inst.ogg")), ("Voices", v.get("voices", "Voices.ogg"))):
                sp = src_audio / src_name
                if not sp.exists():
                    print("  WARN missing audio", sp)
                    continue
                shutil.copy2(sp, dst_audio / f"{out_kind}{suffix}.ogg")
        print(f"[song] {sid}: {len(variants)} variation(s)")


# ---------------------------------------------------------------------------
# Characters
# ---------------------------------------------------------------------------
def sparrow_idle_info(atlas_path, idle_prefix):
    """Return (w,h,offx,offy) for first frame of prefix from sparrow XML."""
    cache_key = (str(atlas_path), idle_prefix)
    if cache_key in SPARROW_CACHE:
        return SPARROW_CACHE[cache_key]
    xml_path = Path(str(atlas_path) + ".xml")
    root = ET.parse(xml_path).getroot()
    first = None
    for el in root.iter():
        if el.tag.split("}")[-1] != "SubTexture":
            continue
        nm = el.attrib.get("name", "")
        if nm.startswith(idle_prefix):
            first = el.attrib
            break
    if first is None:
        for el in root.iter():
            if el.tag.split("}")[-1] == "SubTexture":
                first = el.attrib
                break
    if first is None:
        res = (0, 0, 0, 0)
    else:
        w = float(first.get("frameWidth") or first.get("width") or 0)
        h = float(first.get("frameHeight") or first.get("height") or 0)
        fx = float(first.get("frameX") or 0)
        fy = float(first.get("frameY") or 0)
        res = (w, h, fx, fy)
    SPARROW_CACHE[cache_key] = res
    return res


def sparrow_frame0_source_size(atlas_path):
    """Psych sets Character.width/height from the first SubTexture in XML order."""
    xml_path = Path(str(atlas_path) + ".xml")
    root = ET.parse(xml_path).getroot()
    for el in root.iter():
        if el.tag.split("}")[-1] != "SubTexture":
            continue
        a = el.attrib
        return float(a.get("frameWidth") or a.get("width") or 0), float(a.get("frameHeight") or a.get("height") or 0)
    return 0.0, 0.0


def atlas_loaded(folder):
    key = str(folder)
    if key not in ATLAS_CACHE:
        ATLAS_CACHE[key] = ab.load_atlas(key)
    return ATLAS_CACHE[key]


def atlas_symbol_bounds(folder, symbol):
    aj, syms, sprites = atlas_loaded(folder)
    if not symbol:
        return None
    # Root timeline ("AN.SN") is also registered as a symbol by FlxAnimate; characters like
    # mattRuckus1/2 animate the root timeline itself (their animation name is AN.SN).
    root_name = aj.get("AN", {}).get("SN")
    if root_name and symbol == root_name:
        return ab.timeline_bounds(aj["AN"].get("TL", {}), [1, 0, 0, 1, 0, 0], syms, sprites)
    sym = syms.get(symbol)
    if sym is None:
        # try case-insensitive / contains
        for k, v in syms.items():
            if k and (k.lower() == symbol.lower()):
                sym = v
                break
    if sym is None and root_name:
        # Psych's addBySymbol matches by prefix (startsWith) across the symbol dictionary.
        candidates = list(syms.keys()) + [root_name]
        for k in candidates:
            if k and k.startswith(symbol):
                if k == root_name:
                    return ab.timeline_bounds(aj["AN"].get("TL", {}), [1, 0, 0, 1, 0, 0], syms, sprites)
                return ab.timeline_bounds(syms[k].get("TL", {}), [1, 0, 0, 1, 0, 0], syms, sprites)
    if sym is None:
        return None
    return ab.timeline_bounds(sym.get("TL", {}), [1, 0, 0, 1, 0, 0], syms, sprites)


def convert_characters():
    char_out = DATA / "characters"
    src_chars = SRC / "characters"
    src_images = SRC / "images"
    info = {}
    for cid in CHAR_IDS:
        jp = src_chars / f"{cid}.json"
        if not jp.exists():
            print("  WARN missing character json", cid)
            continue
        src = load_json(jp)
        image = src.get("image") or f"characters/{cid}"
        img_dir = src_images / image
        is_atlas = (img_dir / "Animation.json").exists()
        render_type = "animateatlas" if is_atlas else "sparrow"
        scale = float(src.get("scale", 1) or 1)
        src_pos = src.get("position") or [0, 0]
        CHAR_SRC_POS[cid] = [float(src_pos[0]), float(src_pos[1])]
        anims = []
        anim_by_name = {}
        idle_offsets = [0.0, 0.0]
        idle_prefix = "idle"
        idle_anim_key = "idle"
        for a in src.get("animations", []):
            anim_name = str(a.get("anim", ""))
            prefix = str(a.get("name", ""))
            offs = a.get("offsets") or [0, 0]
            px_off, py_off = float(offs[0]), float(offs[1])
            if is_atlas:
                # Psych's FlxAnimate draws the symbol at (x - offset + scale * symbolBounds),
                # while v-slice's FlxAnimate normalizes the symbol bounds to (0, 0) and applies
                # `offset` scaled by sprite scale. Convert so both render at the same place.
                b = atlas_symbol_bounds(img_dir, prefix)
                bx = b[0] if b else 0.0
                by = b[1] if b else 0.0
                conv_off = [px_off / scale - bx, py_off / scale - by]
            else:
                conv_off = [px_off, py_off]
            rec = OrderedDict()
            rec["name"] = anim_name
            rec["prefix"] = prefix
            if is_atlas:
                # Psych's atlas characters reference animation *symbols* (e.g. "MattPoses/matt idle").
                rec["animType"] = "symbol"
            rec["offsets"] = [num(round(conv_off[0], 4)), num(round(conv_off[1], 4))]
            rec["looped"] = bool(a.get("loop", False))
            rec["frameRate"] = a.get("fps", 24)
            indices = a.get("indices") or []
            if indices:
                rec["frameIndices"] = [int(x) for x in indices]
            anims.append(rec)
            anim_by_name[anim_name] = (prefix, conv_off, indices)
            if anim_name == "idle":
                idle_offsets = [conv_off[0], conv_off[1]]
                idle_prefix = prefix
        if "danceLeft" not in anim_by_name and "idle" not in anim_by_name and anims:
            # v-slice's Bopper.dance() always tries `idle` on spawn; alias it to the first
            # animation so sprite-only characters (e.g. mattRuckus1/2) land on a valid pose.
            base = dict(anims[0])
            base["name"] = "idle"
            anims.insert(0, base)
            anim_by_name["idle"] = (base["prefix"], [base.get("offsets", [0, 0])[0], base.get("offsets", [0, 0])[1]], [])
        # The animation shown right after resetCharacter() is danceLeft (if present), else idle, else the first one.
        if "danceLeft" in anim_by_name:
            base_key = "danceLeft"
            idle_anim_key = "danceLeft"
        elif "idle" in anim_by_name:
            base_key = "idle"
            idle_anim_key = "idle"
        else:
            base_key = anims[0]["name"] if anims else "idle"
            idle_anim_key = base_key
        base_prefix, base_offs, base_indices = anim_by_name.get(base_key, (idle_prefix, idle_offsets, []))
        # idle frame size (needed to convert Psych stage coordinates to v-slice "feet" coordinates)
        if is_atlas:
            b = atlas_symbol_bounds(img_dir, base_prefix)
            if b:
                fw = b[2] - b[0]
                fh = b[3] - b[1]
            else:
                print("  WARN atlas symbol bounds not found", cid, base_prefix)
                tb, ib, _ = ab.idle_bounds(str(img_dir))
                bb = ib or tb
                fw, fh = (bb[2] - bb[0], bb[3] - bb[1]) if bb else (0, 0)
            # copy whole folder
            dst = IMAGES / image
            shutil.copytree(img_dir, dst, dirs_exist_ok=True)
            # Psych's FlxAnimate atlas Character keeps width/height = 0 (midpoint = x,y).
            psych_mid = [0.0, 0.0]
        else:
            fw, fh, dfx, dfy = sparrow_idle_info(src_images / image, base_prefix)
            for ext in (".png", ".xml"):
                sp = src_images / (image + ext)
                if sp.exists():
                    dp = IMAGES / (image + ext)
                    dp.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sp, dp)
                else:
                    print("  WARN missing sparrow file", sp)
            # Psych sparrow Character midpoint uses the first SubTexture in XML order.
            sx0, sy0 = sparrow_frame0_source_size(src_images / image)
            psych_mid = [sx0 * scale / 2.0, sy0 * scale / 2.0]
        v_mid = [fw * scale / 2.0, fh * scale / 2.0]
        cam = src.get("camera_position") or [0, 0]
        CHAR_PSYCH_CAM_X[cid] = float(cam[0])
        CHAR_PSYCH_CAM_Y[cid] = float(cam[1])
        icon = src.get("healthicon") or cid
        cd = OrderedDict()
        cd["version"] = "1.0.2"
        cd["name"] = cid
        cd["renderType"] = render_type
        cd["assetPath"] = image
        cd["scale"] = num(scale)
        cd["healthIcon"] = {"id": icon}
        src_flip = bool(src.get("flip_x", False))
        cd["flipX"] = src_flip
        # Psych's `position` is folded into the stage character coordinates (see char_slot);
        # v-slice globalOffsets are kept at zero so idle placement math stays exact.
        cd["offsets"] = [0, 0]
        # v-slice focuses the camera at (originalPosition + width/2,height/2 + character cameraOffsets
        # + stage cameraOffsets). Fold the Psych-vs-v-slice midpoint difference into cameraOffsets so
        # cameraFocusPoint matches Psych's getMidpoint()+cameraPosition (BF sign/constant handled in song script).
        cd["cameraOffsets"] = [
            num(round(float(cam[0]) + psych_mid[0] - v_mid[0], 4)),
            num(round(float(cam[1]) + psych_mid[1] - v_mid[1], 4)),
        ]
        cd["singTime"] = num(src.get("sing_duration", 4) or 4)
        cd["danceEvery"] = 2.0
        cd["isPixel"] = bool(src.get("no_antialiasing", False))
        cd["startingAnimation"] = "idle" if any(a["name"] == "idle" for a in anims) else (anims[0]["name"] if anims else None)
        cd["animations"] = anims
        write_json(char_out / f"{cid}.json", cd)
        info[cid] = {
            "src": src, "renderType": render_type, "fw": fw, "fh": fh,
            "idleOffsets": idle_offsets, "idleAnim": idle_anim_key,
            "scale": scale, "image": image,
        }
    # icons
    icons_out = IMAGES / "icons"
    for icon_id, fn in ICON_FILES.items():
        if fn is None:
            continue
        sp = src_images / "icons" / fn
        if sp.exists():
            icons_out.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, icons_out / f"icon-{icon_id}.png")
        else:
            print("  WARN missing icon", sp)
    # Bob & Bosip Split EX cast (not part of the PSYCH VS Matt source tree).
    info.update(convert_bob_ex_characters())
    print(f"[characters] {len(info)} converted")
    return info


def _bob_copy_image(rel):
    _bob_copy_image_as(rel, rel)


def _bob_copy_image_as(src_rel, dst_rel):
    src = BOB / "shared" / "images" / src_rel
    dst = IMAGES / dst_rel
    if not src.exists():
        print("  WARN missing Bob & Bosip image", src)
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def _bob_copy_icon(icon_id, filename):
    src = BOB / "images" / "icons" / filename
    dst = IMAGES / "icons" / f"icon-{icon_id}.png"
    if not src.exists():
        print("  WARN missing Bob & Bosip icon", src)
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def build_split_ex_notestyles():
    """Bob & Bosip note skins: player uses bf, opponent uses amor; holds are
    repacked from Bob's separate piece/end sprites into v-slice's 8-column atlas."""
    from PIL import Image

    notes_src = BOB / "shared" / "images" / "notes"
    notes_dst = IMAGES / "notes"
    notes_dst.mkdir(parents=True, exist_ok=True)
    colors = [
        ("purple hold piece", "pruple end hold"),
        ("blue hold piece", "blue hold end"),
        ("green hold piece", "green hold end"),
        ("red hold piece", "red hold end"),
    ]

    for skin in ("bf", "amor", "ash", "cerbera"):
        for ext in (".png", ".xml"):
            shutil.copy2(notes_src / f"{skin}{ext}", notes_dst / f"{skin}{ext}")

        xr = ET.parse(notes_src / f"{skin}.xml").getroot()
        subs = {e.attrib["name"]: e.attrib for e in xr.iter() if e.tag.split("}")[-1] == "SubTexture"}
        atlas = Image.open(notes_src / f"{skin}.png").convert("RGBA")

        sheet = Image.new("RGBA", (416, 87), (0, 0, 0, 0))
        for d, (piece_key, end_key) in enumerate(colors):
            pa = subs[piece_key + "0000"]
            px, py, pw, ph = [int(pa[k]) for k in ("x", "y", "width", "height")]
            piece = atlas.crop((px, py, px + pw, py + ph))
            # Bob's piece is 50x44 with seamless vertical columns; stretch it to
            # the full column height and drop the semi-transparent edge rows.
            inner = piece.crop((0, 1, pw, ph - 1)).resize((52, 87), Image.LANCZOS)
            sheet.paste(inner, (d * 104, 0))

            ea = subs[end_key + "0000"]
            ex, ey, ew, eh = [int(ea[k]) for k in ("x", "y", "width", "height")]
            end = atlas.crop((ex, ey, ex + ew, ey + eh))
            sheet.paste(end, (d * 104 + 52 + 1, 0))

        sheet.save(notes_dst / f"split-hold-{skin}.png")

    def strum_data():
        out = OrderedDict()
        for dir_name, dir_upper, note_dir in (
            ("left", "LEFT", "purple"),
            ("down", "DOWN", "blue"),
            ("up", "UP", "green"),
            ("right", "RIGHT", "red"),
        ):
            out[dir_name + "Static"] = {"prefix": "arrow" + dir_upper}
            out[dir_name + "Press"] = {"prefix": dir_name + " press"}
            out[dir_name + "Confirm"] = {"prefix": dir_name + " confirm"}
            out[dir_name + "ConfirmHold"] = {"prefix": dir_name + " confirm"}
        return out

    for style_id, skin, name in (
        ("split-ex", "bf", "Split EX (BF)"),
        ("split-ex-opponent", "amor", "Split EX (Amor)"),
        ("intertwined-ex", "bf", "Intertwined EX (BF)"),
        ("intertwined-ex-opponent", "ash", "Intertwined EX (Ash)"),
        ("intertwined-ex-cerbera", "cerbera", "Intertwined EX (Cerbera)"),
    ):
        assets = OrderedDict()
        assets["note"] = OrderedDict([
            ("assetPath", f"notes/{skin}"),
            ("scale", 0.7),
            ("data", OrderedDict([
                ("left", {"prefix": "purple"}),
                ("down", {"prefix": "blue"}),
                ("up", {"prefix": "green"}),
                ("right", {"prefix": "red"}),
            ])),
        ])
        # v-slice centers notes on the 104px lane and centers strum frames via
        # NoteStyle offsets, while Kade left-aligns both custom note sprites.
        # Shift the receptors right so they sit under the incoming arrows.
        strum_offset_x = 24.18 if skin == "bf" else 24.35
        assets["noteStrumline"] = OrderedDict([
            ("assetPath", f"notes/{skin}"),
            ("scale", 0.7),
            ("offsets", [strum_offset_x, 0]),
            ("data", strum_data()),
        ])
        assets["holdNote"] = OrderedDict([
            ("assetPath", f"notes/split-hold-{skin}"),
            ("scale", 0.7),
            ("data", OrderedDict()),
        ])
        style = OrderedDict([
            ("version", "1.1.0"),
            ("name", name),
            ("author", "Bob & Bosip"),
            ("fallback", "funkin"),
            ("assets", assets),
        ])
        write_json(DATA / "notestyles" / f"{style_id}.json", style)


def _bob_anim(name, prefix, offsets=None, loop=False, fps=24, indices=None):
    a = OrderedDict()
    a["name"] = name
    a["prefix"] = prefix
    a["offsets"] = [num(offsets[0]) if offsets else 0, num(offsets[1]) if offsets else 0]
    a["looped"] = loop
    a["frameRate"] = fps
    if indices:
        a["frameIndices"] = indices
    return a


def _bob_character(cid, asset_path, animations, starting, icon_id, flip_x=False):
    cd = OrderedDict()
    cd["version"] = "1.0.2"
    cd["name"] = cid
    cd["renderType"] = "sparrow"
    cd["assetPath"] = asset_path
    cd["scale"] = 1
    cd["healthIcon"] = {"id": icon_id}
    cd["flipX"] = flip_x
    cd["offsets"] = [0, 0]
    cd["cameraOffsets"] = [0, 0]
    cd["singTime"] = 4
    cd["danceEvery"] = 2.0
    cd["isPixel"] = False
    cd["startingAnimation"] = starting
    cd["animations"] = animations
    write_json(DATA / "characters" / f"{cid}.json", cd)


def _bob_sparrow_info(rel, idle_prefix):
    path = BOB / "shared" / "images" / rel
    fw, fh, _, _ = sparrow_idle_info(path, idle_prefix)
    return {
        "src": {"position": [0, 0]},
        "renderType": "sparrow",
        "fw": fw,
        "fh": fh,
        "idleOffsets": [0.0, 0.0],
        "idleAnim": "idle",
        "scale": 1,
        "image": rel,
    }


def convert_bob_ex_characters():
    # bf-night-ex: real atlas symbols are bf_idle_fdg / bf_{left,right,up,down}[_miss].
    _bob_copy_icon("bf-ex", "bf-ex.png")
    _bob_copy_icon("gf-ex", "gf-ex.png")
    _bob_copy_icon("amorex", "amorex.png")
    # Intertwined EX uses the EX variants of Ash, Cerberus and BF.
    # Kade's HealthIcon case for ash-ex/cerbera-ex loads the 12-frame
    # icons/ash-n-cerbex sheet (prefixes ash-ex / smallcerbash-ex /
    # smallashcerb-ex / ashcerb-ex).
    _bob_copy_icon("ash-ex", "ash-n-cerbex.png")
    _bob_copy_icon("cerbera-ex", "ash-n-cerbex.png")
    _bob_copy_image("characters/extra/BoyFriend_Assets_EX_night.png")
    _bob_copy_image("characters/extra/BoyFriend_Assets_EX_night.xml")
    # The EX night atlas is an Adobe Animate export whose per-animation canvases
    # have different source sizes, so the stock BF offsets leave BF's feet sliding
    # down/right on up/down notes. Ground every singing animation on the idle
    # baseline (feet centered and bottom-aligned) instead.
    bf_anims = [
        _bob_anim("idle", "bf_idle_fdg instance", [-5, 0], False),
        _bob_anim("singUP", "bf_up instance", [33, 56], False),
        _bob_anim("singDOWN", "bf_down instance", [-18.5, 74], False),
        _bob_anim("singLEFT", "bf_left instance", [1, 0], False),
        _bob_anim("singRIGHT", "bf_right instance", [-37, 12], False),
        _bob_anim("singUPmiss", "bf_up_miss instance", [28, 56], False),
        _bob_anim("singDOWNmiss", "bf_down_miss instance", [-20, 74], False),
        _bob_anim("singLEFTmiss", "bf_left_miss instance", [1, 1], False),
        _bob_anim("singRIGHTmiss", "bf_right_miss instance", [-41, 10], False),
        _bob_anim("firstDeath", "bf_gameover_1 instance", [37, 11], False),
        _bob_anim("deathLoop", "bf_gameover_2 instance", [37, 5], True),
        _bob_anim("deathConfirm", "bf_gameover_3 instance", [37, 69], False),
    ]
    _bob_character("bf-night-ex", "characters/extra/BoyFriend_Assets_EX_night", bf_anims, "idle", "bf-ex", True)

    # gf-night-ex: atlas has 30 frames (indices 0..29). The original's 30 entry in
    # danceLeft refers to a frame that does not exist in this atlas, so clamp it.
    _bob_copy_image("characters/extra/GF_ass_sets_outfit_with_bb.png")
    _bob_copy_image("characters/extra/GF_ass_sets_outfit_with_bb.xml")
    gf_prefix = "GF Dancing Beat EX instance 1"
    gf_anims = [
        _bob_anim("sad", gf_prefix, [0, 0], False, indices=[0]),
        _bob_anim("danceLeft", gf_prefix, [0, 0], False, indices=list(range(0, 15))),
        _bob_anim("danceRight", gf_prefix, [0, 0], False, indices=list(range(15, 30))),
    ]
    _bob_character("gf-night-ex", "characters/extra/GF_ass_sets_outfit_with_bb", gf_anims, "danceRight", "gf-ex")

    # amorex: Kade declared `amor ... big` prefixes, but the shipped amorex.xml uses
    # `Amor idle dance` / `Amor Sing Note *` / `Amor drop`.
    _bob_copy_image("characters/extra/amorex.png")
    _bob_copy_image("characters/extra/amorex.xml")
    amor_anims = [
        _bob_anim("idle", "Amor idle dance", [0, 0], False),
        _bob_anim("singUP", "Amor Sing Note UP", [5, 41], False),
        _bob_anim("singDOWN", "Amor Sing Note DOWN", [-23, -22], False),
        _bob_anim("singLEFT", "Amor Sing Note LEFT", [24, 2], False),
        _bob_anim("singRIGHT", "Amor Sing Note RIGHT", [-11, 2], False),
        _bob_anim("drop", "Amor drop", [138, 94], False),
    ]
    _bob_character("amorex", "characters/extra/amorex", amor_anims, "idle", "amorex")

    # gf-ex: Intertwined EX Girlfriend (GF_ass_sets_outfit).
    _bob_copy_image("characters/extra/GF_ass_sets_outfit.png")
    _bob_copy_image("characters/extra/GF_ass_sets_outfit.xml")
    gf_ex_anims = [
        _bob_anim("singLEFT", "GF left note", [0, -19], False),
        _bob_anim("singRIGHT", "GF Right Note", [0, -20], False),
        _bob_anim("singUP", "GF Up Note", [0, 4], False),
        _bob_anim("singDOWN", "GF Down Note", [0, -20], False),
        _bob_anim("alright", "GF Alright", [0, -6], False),
        _bob_anim("spin", "GF go for a spin", [0, -8], False),
        _bob_anim("danceLeft", "GF Dancing Beat", [0, -9], False, indices=[30] + list(range(0, 15))),
        _bob_anim("danceRight", "GF Dancing Beat", [0, -9], False, indices=list(range(15, 30))),
    ]
    _bob_character("gf-ex", "characters/extra/GF_ass_sets_outfit", gf_ex_anims, "danceRight", "gf-ex")

    # ash-ex: Intertwined EX opponent (ASHEX). Kade reuses the ASH idle
    # prefixes with the same 0..12 / 13..25 dance split and EX sing offsets.
    _bob_copy_image("characters/extra/ASHEX.png")
    _bob_copy_image("characters/extra/ASHEX.xml")
    ash_ex_anims = [
        _bob_anim("danceLeft", "ASH idle dance", [0, 0], False, indices=list(range(0, 13))),
        _bob_anim("danceRight", "ASH idle dance", [0, 0], False, indices=list(range(13, 26))),
        _bob_anim("danceRightStatic", "ASH idle dance", [0, 0], False, indices=[0]),
        _bob_anim("singUP", "ASH Sing Note UP", [73, 45], False),
        _bob_anim("singDOWN", "ASH Sing Note DOWN", [-25, -53], False),
        _bob_anim("singLEFT", "ASH Sing Note LEFT", [-68, 6], False),
        _bob_anim("singRIGHT", "ASH Sing Note RIGHT", [16, -23], False),
    ]
    _bob_character("ash-ex", "characters/extra/ASHEX", ash_ex_anims, "danceRight", "ash-ex")

    # cerbera-ex: second opponent character (CerbEX) used by cerb/duet notes.
    _bob_copy_image("characters/extra/CerbEX.png")
    _bob_copy_image("characters/extra/CerbEX.xml")
    cerb_ex_anims = [
        _bob_anim("idle", "Cerb idle dance", [0, 0], False),
        _bob_anim("singUP", "Cerb Sing Note UP", [28, 60], False),
        _bob_anim("singDOWN", "Cerb Sing Note DOWN", [-32, -27], False),
        _bob_anim("singLEFT", "Cerb Sing Note LEFT", [19, -17], False),
        _bob_anim("singRIGHT", "Cerb Sing Note RIGHT", [-30, -8], False),
    ]
    _bob_character("cerbera-ex", "characters/extra/CerbEX", cerb_ex_anims, "idle", "cerbera-ex")

    # bf-ex-new: Intertwined EX Boyfriend (EX_BF atlas).
    _bob_copy_image("characters/extra/EX_BF.png")
    _bob_copy_image("characters/extra/EX_BF.xml")
    bf_ex_new_anims = [
        _bob_anim("idle", "bf_idle_fdg instance 1", [-5, 0], False),
        _bob_anim("singUP", "bf_up instance 1", [25, 57], False),
        _bob_anim("singLEFT", "bf_left instance 1", [0, 0], False),
        _bob_anim("singRIGHT", "bf_right instance 1", [-35, 12], False),
        _bob_anim("singDOWN", "bf_down instance 1", [-10, 76], False),
        _bob_anim("singUPmiss", "bf_up_miss instance 1", [23, 57], False),
        _bob_anim("singLEFTmiss", "bf_left_miss instance 1", [-2, 1], False),
        _bob_anim("singRIGHTmiss", "bf_right_miss instance 1", [-42, 9], False),
        _bob_anim("singDOWNmiss", "bf_down_miss instance 1", [-20, 75], False),
        _bob_anim("firstDeath", "bf_gameover_1 instance 1", [97, 158], False),
        _bob_anim("deathLoop", "bf_gameover_2 instance 1", [88, 164], True),
        _bob_anim("deathConfirm", "bf_gameover_3 instance 1", [215, 225], False),
    ]
    _bob_character("bf-ex-new", "characters/extra/EX_BF", bf_ex_new_anims, "idle", "bf-ex", True)
    return {
        "bf-night-ex": _bob_sparrow_info("characters/extra/BoyFriend_Assets_EX_night", "bf_idle_fdg instance"),
        "gf-night-ex": _bob_sparrow_info("characters/extra/GF_ass_sets_outfit_with_bb", "GF Dancing Beat EX instance 1"),
        "amorex": _bob_sparrow_info("characters/extra/amorex", "Amor idle dance"),
        "gf-ex": _bob_sparrow_info("characters/extra/GF_ass_sets_outfit", "GF Dancing Beat"),
        "ash-ex": _bob_sparrow_info("characters/extra/ASHEX", "ASH idle dance"),
        "cerbera-ex": _bob_sparrow_info("characters/extra/CerbEX", "Cerb idle dance"),
        "bf-ex-new": _bob_sparrow_info("characters/extra/EX_BF", "bf_idle_fdg instance 1"),
    }


# ---------------------------------------------------------------------------
# Stages
# ---------------------------------------------------------------------------
def char_slot(info, cid, gx, gy):
    """Convert a Psych stage anchor + character position into v-slice feet coordinates.

    Psych draws the character frame top-left at (gx + json.position.x - animOffset.x,
    gy + json.position.y - animOffset.y). v-slice renders at
    (feet.x - width/2 - animOffset.x, feet.y - height - animOffset.y) with zero globalOffsets,
    so feet = (gx + json.position.x + width/2, gy + json.position.y + height).
    """
    c = info.get(cid)
    if c is None:
        return [num(gx), num(gy)]
    px, py = c["src"].get("position") or [0, 0]
    s = c["scale"]
    fw, fh = c["fw"], c["fh"]
    feet = [num(gx + px + fw * s / 2.0), num(gy + py + fh * s)]
    return feet


def stage_prop(name, asset, pos, scroll, scale=1.0, z=10, zrot=0, anims=None, starting=None, alpha=1.0, flipX=False, animType="sparrow"):
    p = OrderedDict()
    p["zIndex"] = z
    p["danceEvery"] = 0
    p["position"] = [num(round(pos[0], 2)), num(round(pos[1], 2))]
    if isinstance(scale, (list, tuple)):
        p["scale"] = [num(scale[0]), num(scale[1])]
    else:
        p["scale"] = num(scale)
    p["name"] = name
    p["animType"] = animType
    p["isPixel"] = False
    if flipX:
        p["flipX"] = True
    p["scroll"] = [num(scroll[0]), num(scroll[1])]
    p["assetPath"] = asset
    if alpha != 1.0:
        p["alpha"] = alpha
    if anims:
        p["animations"] = anims
        if starting:
            p["startingAnimation"] = starting
    else:
        p["animations"] = []
    return p


def anim_def(name, prefix, fps=24, loop=True, offsets=None, indices=None):
    a = OrderedDict()
    a["name"] = name
    a["prefix"] = prefix
    a["looped"] = loop
    a["frameRate"] = fps
    a["offsets"] = offsets or [0, 0]
    if indices:
        a["frameIndices"] = indices
    return a


def copy_videos():
    vids = ["BM_midcutscene", "BMWG_intro", "BMWG_midcutscene", "TPWG_endcutscene"]
    # Paths.videos() resolves to `videos:assets/videos/videos/<name>.mp4`; for mods,
    # Polymod strips `assets/` and looks up `videos/videos/<name>.mp4` in the mod root.
    vout = MOD / "videos" / "videos"
    vout.mkdir(parents=True, exist_ok=True)
    for name in vids:
        sp = SRC / "videos" / (name + ".mp4")
        if sp.exists():
            shutil.copy2(sp, vout / (name + ".mp4"))
        else:
            print("  WARN missing video", sp)
    print("[videos] copied", len(list(vout.glob("*.mp4"))))


def build_stages(char_info):
    stage_out = DATA / "stages"
    stage_specs = load_json(SRC / "stages" / "arenanew.json")  # not used directly; hard-coded below
    # copy stage image folders
    for folder in ("arena_", "arenawg_", "boxingnight_", "eclipsewg_"):
        sp = SRC / "images" / folder
        dp = IMAGES / folder
        shutil.copytree(sp, dp, dirs_exist_ok=True)
    for fn in ("near.png", "blackBG.png"):
        sp = SRC / "images" / fn
        if sp.exists():
            shutil.copy2(sp, IMAGES / fn)

    # ---------------- arenanew ----------------
    j = load_json(SRC / "stages" / "arenanew.json")
    cam_bf = j.get("camera_boyfriend") or [0, 0]
    cam_dad = j.get("camera_opponent") or [0, 0]
    cam_gf = j.get("camera_girlfriend") or [0, 0]
    props = [
        stage_prop("skyBG", "arena_/skyBG", (-450, -175), (0.3, 0.3), 0.9, 10),
        stage_prop("standsBG", "arena_/standsBG", (-450, -225), (0.47, 0.47), 0.9, 20),
    ]
    crowd_pos = {6: (900, 120), 5: (-400, 130), 4: (-357, 230), 3: (875, 220), 2: (850, 310), 1: (-350, 300)}
    # add order in Lua: 6,5,4,3,2,1 => z increases in that order
    z = 30
    for numi in (6, 5, 4, 3, 2, 1):
        x, y = crowd_pos[numi]
        props.append(stage_prop(f"crowd{numi}", "arena_/crowd", (x, y), (0.47, 0.47), 0.9, z,
                                anims=[anim_def(f"crowd {numi}", f"crowd {numi}", 24, False)]))
        z += 1
    props.append(stage_prop("railingnew", "arena_/railingBG", (-450, -200), (0.52, 0.52), 0.9, 40))
    props.append(stage_prop("groundBG", "arena_/groundBG", (-450, -100), (1.0, 1.0), 0.9, 50))
    chars = OrderedDict()
    chars["bf"] = OrderedDict([("zIndex", 300), ("scale", 1), ("position", char_slot(char_info, j.get("player1", "sportsbf"), *j["boyfriend"])), ("cameraOffsets", cam_bf)])
    chars["dad"] = OrderedDict([("zIndex", 200), ("scale", 1), ("position", char_slot(char_info, j.get("player2", "matt"), *j["opponent"])), ("cameraOffsets", cam_dad)])
    chars["gf"] = OrderedDict([("zIndex", 100), ("scale", 1), ("position", char_slot(char_info, j.get("gfVersion", "sportsgf"), *j["girlfriend"])), ("cameraOffsets", cam_gf)])
    st = OrderedDict()
    st["version"] = "1.0.2"
    st["name"] = "Arena New"
    st["cameraZoom"] = num(j.get("defaultZoom", 0.7))
    st["directory"] = ""
    st["characters"] = chars
    st["props"] = props
    write_json(stage_out / "arenanew.json", st)
    STAGE_ANCHORS["arenanew"] = {"bf": j["boyfriend"], "dad": j["opponent"], "gf": j["girlfriend"]}

    # ---------------- arenawg ----------------
    j = load_json(SRC / "stages" / "arenawg.json")
    props = []
    props.append(stage_prop("sky", "arenawg_/sky", (-450, -500), (0.1, 0.1), 2.0, 5))
    # moon (Target Practice WG) and sun (kept for completeness, hidden by default)
    # x is screen-centered at runtime by the stage script.
    props.append(stage_prop("moon", "arenawg_/moon", (1124, 43), (0.02, 0.02), 0.8, 8))
    props.append(stage_prop("sun", "arenawg_/sun", (1445, 40), (0.02, 0.02), 0.8, 8, alpha=0.0))
    for i in range(4):
        props.append(stage_prop(f"blackBG{i}", "blackBG", (-450, 100 + i * 10), (0.75 - i * 0.1, 0.75 - i * 0.1), (2560, 2), 20 + i))
    props.append(stage_prop("ground", "arenawg_/ground", (-450, 809), (1.0, 1.0), 1.0, 70))
    chars = OrderedDict()
    chars["bf"] = OrderedDict([("zIndex", 300), ("scale", 1), ("position", char_slot(char_info, j.get("player1", "wgbf"), *j["boyfriend"])), ("cameraOffsets", [0, 0])])
    chars["dad"] = OrderedDict([("zIndex", 200), ("scale", 1), ("position", char_slot(char_info, j.get("player2", "wgmatt2"), *j["opponent"])), ("cameraOffsets", [0, 0])])
    chars["gf"] = OrderedDict([("zIndex", 100), ("scale", 1), ("position", char_slot(char_info, j.get("gfVersion", "wggf"), *j["girlfriend"])), ("cameraOffsets", [0, 0])])
    st = OrderedDict()
    st["version"] = "1.0.2"
    st["name"] = "Arena WG"
    st["cameraZoom"] = num(j.get("defaultZoom", 0.7))
    st["directory"] = ""
    st["characters"] = chars
    st["props"] = props
    write_json(stage_out / "arenawg.json", st)
    STAGE_ANCHORS["arenawg"] = {"bf": j["boyfriend"], "dad": j["opponent"], "gf": j["girlfriend"]}

    # ---------------- boxingnightnew ----------------
    j = load_json(SRC / "stages" / "boxingnightnew.json")
    cam_bf = j.get("camera_boyfriend") or [0, 0]
    cam_dad = j.get("camera_opponent") or [0, 0]
    cam_gf = j.get("camera_girlfriend") or [0, 0]
    props = [
        stage_prop("bg", "boxingnight_/bg", (-500, -125), (0.7, 0.7), (1.8, 1.8), 10),
        stage_prop("crowd1", "boxingnight_/crowd1", (-500, -325 + 400 * 0.9), (0.3, 0.3), (1.8, 1.8), 20),
        stage_prop("crowd2", "boxingnight_/crowd2", (-500, -325 + 641 * 0.9), (0.5, 0.5), (1.8, 1.8), 21),
        stage_prop("crowd3", "boxingnight_/crowd3", (-500, -325 + 768 * 0.9), (0.7, 0.7), (1.8, 1.8), 22),
        stage_prop("ring", "boxingnight_/ring", (-600, -300 + 484 * 0.9), (1.0, 1.0), 0.9, 30),
    ]
    chars = OrderedDict()
    chars["bf"] = OrderedDict([("zIndex", 300), ("scale", 1), ("position", char_slot(char_info, j.get("player1", "boxing_bf"), *j["boyfriend"])), ("cameraOffsets", cam_bf)])
    chars["dad"] = OrderedDict([("zIndex", 200), ("scale", 1), ("position", char_slot(char_info, j.get("player2", "boxingmatt"), *j["opponent"])), ("cameraOffsets", cam_dad)])
    chars["gf"] = OrderedDict([("zIndex", 100), ("scale", 1), ("position", char_slot(char_info, j.get("gfVersion", "sportsgf"), *j["girlfriend"])), ("cameraOffsets", cam_gf)])
    st = OrderedDict()
    st["version"] = "1.0.2"
    st["name"] = "Boxing Night New"
    st["cameraZoom"] = num(j.get("defaultZoom", 0.7))
    st["directory"] = ""
    st["characters"] = chars
    st["props"] = props
    write_json(stage_out / "boxingnightnew.json", st)
    STAGE_ANCHORS["boxingnightnew"] = {"bf": j["boyfriend"], "dad": j["opponent"], "gf": j["girlfriend"]}

    # ---------------- eclipsewg ----------------
    j = load_json(SRC / "stages" / "eclipsewg.json")
    props = []
    props.append(stage_prop("spaceE", "eclipsewg_/spaceCombinedEmpty", (-1300, -750), (0.03, 0.03), 2.0, 5, alpha=1.0))
    props.append(stage_prop("space", "eclipsewg_/spaceCombined", (-1900, -1350), (0.1, 0.1), 3.0, 6, alpha=0.001))
    props.append(stage_prop("wiikz", "eclipsewg_/wiikz", (-1050 + 28, -100 + 1123), (0.6, 1.0), 2.0, 8, alpha=0.001))
    props.append(stage_prop("bluematt", "eclipsewg_/bluematt", (-1050 + 4429, -100 + 1174), (0.6, 1.0), 2.0, 9, alpha=0.001))
    props.append(stage_prop("moon", "eclipsewg_/moon", (-450 + 894, -100 + 1926), (1.0, 1.0), 2.0, 12, alpha=0.001))
    # final phase sky objects
    props.append(stage_prop("sunF", "eclipsewg_/final/Sun", (100, -250), (0.02, 0.02), 1.0, 4, alpha=0.001))
    props.append(stage_prop("earthF", "eclipsewg_/final/Earth", (-500, 400), (0.02, 0.02), 1.0, 4, alpha=0.001))
    props.append(stage_prop("astF", "eclipsewg_/final/Asteroids", (-500, 500), (0.05, 0.05), 1.0, 4, alpha=0.001))
    # final phase objects (read from source stage script table)
    src_lua = (SRC / "stages" / "eclipsewg.lua").read_text(encoding="utf-8-sig")
    m = re.search(r"local finalPhaseObjects\s*=\s*\{(.*?)\n\}", src_lua, re.S)
    final_objs = []
    if m:
        for om in re.finditer(r"\{(\d+),\s*'([^']+)',\s*(-?\d+),\s*(-?\d+)\}", m.group(1)):
            grp, asset, x, y = int(om.group(1)), om.group(2), int(om.group(3)), int(om.group(4))
            final_objs.append((grp, asset, x, y))
    FINAL_OBJECT_NAMES.clear()
    FINAL_OBJECT_DATA.clear()
    for grp, asset, x, y in final_objs:
        nm = asset.split("/")[-1]
        FINAL_OBJECT_NAMES.append(nm)
        FINAL_OBJECT_DATA.append([nm, grp, x, y])
        offset = 2560 * (grp - 1)
        props.append(stage_prop(nm, "eclipsewg_/final/" + asset, (x - 100 + offset, y - 100), (0.2, 0.2), 1.0, 15, alpha=0.001))
    # splash/dummy props referenced by scripts (created in stage script)
    chars = OrderedDict()
    # eclipsewg.lua onCreatePost: dad.x += 750; boyfriend.x -= 750 for the flying phase.
    bf_pos = char_slot(char_info, j.get("player1", "wgbf-fly"), *j["boyfriend"])
    dad_pos = char_slot(char_info, j.get("player2", "wgmatt-fly"), *j["opponent"])
    bf_pos[0] -= 750
    dad_pos[0] += 750
    chars["bf"] = OrderedDict([("zIndex", 300), ("scale", 1), ("position", bf_pos), ("cameraOffsets", [0, 0])])
    chars["dad"] = OrderedDict([("zIndex", 200), ("scale", 1), ("position", dad_pos), ("cameraOffsets", [0, 0])])
    chars["gf"] = OrderedDict([("zIndex", 100), ("scale", 1), ("position", char_slot(char_info, j.get("gfVersion", "wggf"), *j["girlfriend"])), ("cameraOffsets", [0, 0])])
    st = OrderedDict()
    st["version"] = "1.0.2"
    st["name"] = "Eclipse WG"
    st["cameraZoom"] = num(j.get("defaultZoom", 0.6))
    st["directory"] = ""
    st["characters"] = chars
    st["props"] = props
    write_json(stage_out / "eclipsewg.json", st)
    STAGE_ANCHORS["eclipsewg"] = {"bf": j["boyfriend"], "dad": j["opponent"], "gf": j["girlfriend"]}

    # ---------------- night (Bob & Bosip Split EX) ----------------
    for fn in (
        "BG1.png", "BG2.png", "BG3.png", "BG4.png",
        "bobsip.png", "bobsip.xml", "pixelthing.png", "pixelthing.xml",
        "pc.png", "pc.xml",
        "light0.png", "light1.png", "light2.png", "light3.png",
        "Glow0.png", "Glow1.png", "Glow2.png", "Glow3.png",
    ):
        _bob_copy_image("night/" + fn)
    for fn in ("ARE.png", "YOU.png", "READY.png", "1.png", "2.png", "3.png", "go.png"):
        _bob_copy_image(fn)
    # Split EX ending: Kade looks up `night/amor_falling_lol` even though the
    # shipped Bob & Bosip atlas lives under `endanimation`.
    for ext in (".png", ".xml"):
        _bob_copy_image_as("endanimation/amor_falling_lol" + ext, "night/amor_falling_lol" + ext)
    # Kade sets FlxSprite.scale directly without updateHitbox(), so its sprites
    # scale around the centered origin; v-slice calls updateHitbox() and keeps
    # the top-left anchor. Convert each scaled prop to the effective Kade
    # top-left: x + frameWidth * (1 - scale) / 2, y likewise.
    # Raw Kade coords: BG1(-970,-580)*.8, BG2(-1240,-650)*.5,
    # bobsip(818,189)*.5, BG3(-630,-330)*.8, BG4(-1390,-740)*.6,
    # pixelthing(-34,90)*1.4; pc(115,166) is unscaled.
    night_props = [
        stage_prop("BG1", "night/BG1", (-586, -364), (0.3, 0.3), 0.8, 10),
        stage_prop("BG2", "night/BG2", (-280, -110), (0.6, 0.6), 0.5, 15),
        stage_prop("bobsip", "night/bobsip", (953.5, 346), (0.6, 0.6), 0.5, 20,
                   anims=[anim_def("idle", "bobsip", 24, False)], starting="idle"),
        stage_prop("BG3", "night/BG3", (-374, -186), (1.0, 1.0), 0.8, 22),
        stage_prop("BG4", "night/BG4", (-622, -308), (1.0, 1.0), 0.6, 24),
        stage_prop("pixelthing", "night/pixelthing", (-290, -54), (1.0, 1.0), 1.4, 60,
                   anims=[anim_def("idle", "pixelthing", 24, True)], starting="idle"),
        stage_prop("pc", "night/pc", (115, 166), (1.0, 1.0), 1.0, 70,
                   anims=[
                       anim_def("idle", "PC idle", 24, False),
                       anim_def("singUP", "PC Note UP", 24, False),
                       anim_def("singDOWN", "PC Note DOWN", 24, False),
                       anim_def("singLEFT", "PC Note LEFT", 24, False),
                       anim_def("singRIGHT", "PC Note RIGHT", 24, False),
                   ], starting="idle"),
    ]
    night_chars = OrderedDict()
    # Kade positions after the night-stage repositioning:
    # BF (770+191, 450-20); GF (400+300-30, 130-50-40); Dad (100-370, 100).
    # Feet coordinates: (x + frameWidth/2, y + frameHeight).
    night_chars["bf"] = OrderedDict([
        ("zIndex", 300), ("scale", 1), ("position", [1153.5, 820]),
        ("cameraOffsets", [0, 0]), ("scroll", [1, 1]),
    ])
    night_chars["dad"] = OrderedDict([
        ("zIndex", 200), ("scale", 1), ("position", [-45, 900]),
        ("cameraOffsets", [0, 0]), ("scroll", [1, 1]),
    ])
    night_chars["gf"] = OrderedDict([
        ("zIndex", 100), ("scale", 1), ("position", [1108.5, 748]),
        ("cameraOffsets", [0, 0]), ("scroll", [0.95, 0.95]),
    ])
    st = OrderedDict()
    st["version"] = "1.0.2"
    st["name"] = "Night"
    st["cameraZoom"] = 0.75
    st["directory"] = ""
    st["characters"] = night_chars
    st["props"] = night_props
    write_json(stage_out / "night.json", st)

    # ---------------- ITB-Glitch (Bob & Bosip Intertwined EX) ----------------
    for fn in ("ash1.png", "ash2.png", "ash3.png", "ash4.png"):
        _bob_copy_image("ITB/glitch/" + fn)
    # Intertwined EX ending sprite: Kade loads ITB/glitch/intertwinedEX_ENDING,
    # while the source atlas ships under endanimation/.
    for ext in (".png", ".xml"):
        _bob_copy_image_as("endanimation/intertwinedEX_ENDING" + ext, "ITB/glitch/intertwinedEX_ENDING" + ext)
    # Ending voice line. apply_overlay maps mod sounds/ -> shared/sounds/ so the
    # script can use Paths.sound("voiceline/ash_cerb", "shared") like Kade.
    snd_src = BOB / "shared" / "sounds" / "voiceline" / "ash_cerb.ogg"
    snd_dst = MOD / "sounds" / "voiceline" / "ash_cerb.ogg"
    if snd_src.exists():
        snd_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(snd_src, snd_dst)
    else:
        print("  WARN missing Bob & Bosip sound", snd_src)

    itb_props = [
        stage_prop("ash1", "ITB/glitch/ash1", (-701, -300), (0.3, 0.3), 1.0, 10),
        stage_prop("ash2", "ITB/glitch/ash2", (-701, -300), (0.7, 0.7), 1.0, 20),
        stage_prop("ash3", "ITB/glitch/ash3", (-701, -300), (1.0, 1.0), 1.0, 30),
        stage_prop("ash4", "ITB/glitch/ash4", (-701, -340), (1.0, 1.0), 1.0, 40),
    ]
    itb_chars = OrderedDict()
    # Kade coordinates after all repositioning:
    # GF (400-239, 130); Dad (100-30-380, 100+80-10); BF (770-70, 450+30).
    itb_chars["bf"] = OrderedDict([
        ("zIndex", 300), ("scale", 1), ("position", char_slot(char_info, "bf-ex-new", 700, 480)),
        ("cameraOffsets", [0, 0]), ("scroll", [1, 1]),
    ])
    itb_chars["dad"] = OrderedDict([
        ("zIndex", 200), ("scale", 1), ("position", char_slot(char_info, "ash-ex", -310, 170)),
        ("cameraOffsets", [0, 0]), ("scroll", [1, 1]),
    ])
    itb_chars["gf"] = OrderedDict([
        ("zIndex", 100), ("scale", 1), ("position", char_slot(char_info, "gf-ex", 161, 130)),
        ("cameraOffsets", [0, 0]), ("scroll", [1, 1]),
    ])
    st = OrderedDict()
    st["version"] = "1.0.2"
    st["name"] = "ITB-Glitch"
    st["cameraZoom"] = 0.7
    st["directory"] = ""
    st["characters"] = itb_chars
    st["props"] = itb_props
    write_json(stage_out / "ITB-Glitch.json", st)
    STAGE_ANCHORS["ITB-Glitch"] = {"bf": [700, 480], "dad": [-310, 170], "gf": [161, 130]}

    # copy stage assets referenced directly by scripts (BMWG death sounds not needed)
    print("[stages] built", len(STAGES), "stages;", len(final_objs), "eclipse final objects")


# ---------------------------------------------------------------------------
# Freeplay levels
# ---------------------------------------------------------------------------
def build_levels():
    # copy source week title cards
    titles = IMAGES / "storymenu" / "titles"
    for fn in ("wiik1.png", "wiik2.png", "wiikwg.png"):
        sp = SRC / "images" / "storymenu" / fn
        if sp.exists():
            titles.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, titles / fn)
    specs = [
        ("vs-matt-wiik1", "1wiik1.json", "wiik1", "WIIK 1", ["ruckus", "target-practice"]),
        ("vs-matt-wiik2", "2wiik2.json", "wiik2", "WIIK 2", ["sporting", "boxing-match"]),
        ("vs-matt-wg", "5wiikWG.json", "wiikwg", "WHITE GLOVES", ["target-practice-wg", "boxing-match-wg"]),
    ]
    levels_out = DATA / "levels"
    for lid, wfn, title, capname, songs in specs:
        wp = SRC / "weeks" / wfn
        week = load_json(wp) if wp.exists() else {}
        color = week.get("freeplayColor") or [146, 113, 253]
        bg = "#%02X%02X%02X" % (int(color[0]), int(color[1]), int(color[2]))
        lv = OrderedDict()
        lv["version"] = "1.0.2"
        lv["name"] = week.get("storyName") or lid
        lv["capsule"] = {"name": capname}
        lv["titleAsset"] = f"storymenu/titles/{title}"
        lv["props"] = []
        lv["visible"] = True
        lv["songs"] = songs
        lv["background"] = bg
        write_json(levels_out / f"{lid}.json", lv)
    # Split EX is a bonus Freeplay entry, not a Story week. Freeplay iterates
    # every level regardless of `visible`, while StoryMenu hides it.
    split_title_src = BOB / "images" / "freeplay" / "text" / "splitTitle.png"
    if split_title_src.exists():
        shutil.copy2(split_title_src, titles / "splitex.png")
    else:
        print("  WARN missing split title", split_title_src)
    lv = OrderedDict()
    lv["version"] = "1.0.2"
    lv["name"] = "Split EX"
    lv["capsule"] = {"name": "SPLIT EX"}
    lv["titleAsset"] = "storymenu/titles/splitex"
    lv["props"] = []
    lv["visible"] = False
    lv["songs"] = ["split-ex"]
    lv["background"] = "#9271FD"
    write_json(levels_out / "vs-matt-split-ex.json", lv)
    print("[levels] built", len(specs) + 1, "freeplay levels")


# ---------------------------------------------------------------------------
# Shaders (copy/translate GLSL + collect metadata)
# ---------------------------------------------------------------------------
SHADER_SOURCES = {
    "GreyscaleEffect": ["GreyscaleEffect.frag", "GreyscaleEffect.txt"],
    "BlurEffect": ["BlurEffect.frag", "BlurEffectNew.txt"],
    "BloomEffect": ["BloomEffect.frag", "BloomEffect.txt"],
    "MirrorRepeatWarpEffect": ["MirrorRepeatWarpEffect.frag", "MirrorRepeatWarpEffect.txt"],
    "BarsEffect": ["BarsEffect.frag", "BarsEffect.txt"],
    "ColorFillEffect": ["ColorFillEffect.frag", "ColorFillEffect.txt"],
    "SpeedEffect": ["SpeedEffect.frag", "SpeedEffect.txt"],
    "PerlinSmokeEffect": ["PerlinSmokeEffect.frag", "PerlinSmokeEffect.txt"],
    "ChromAbEffect": ["ChromAbEffect.frag", "ChromAbEffect.txt"],
    "PerlinMirrorRepeatEffect": ["PerlinMirrorRepeatEffect.frag", "PerlinMirrorRepeatEffect.txt", "PerlinMirrorRepeatEffect.vert"],
    "VHSEffect": ["VHSEffect.frag", "VHSEffect.txt"],
}


def parse_shader_defaults(txt_path):
    defaults = OrderedDict()
    for line in txt_path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            try:
                defaults[parts[0]] = float(parts[1])
            except ValueError:
                pass
    return defaults


def shader_uniforms(frag_text, vert_text):
    names = set()
    for txt in (frag_text or "", vert_text or ""):
        for m in re.finditer(r"uniform\s+(?:float|int|bool)\s+([A-Za-z_][A-Za-z0-9_]*)", txt):
            names.add(m.group(1))
    return names


def prepare_shaders():
    out = SHADERS / "vs-matt"
    out.mkdir(parents=True, exist_ok=True)
    src_shaders = SRC / "shaders"
    meta = {}
    for shader_name, files in SHADER_SOURCES.items():
        frag_file = files[0]
        frag_text = (src_shaders / frag_file).read_text(encoding="utf-8-sig")
        vert_file = next((f for f in files if f.endswith(".vert")), None)
        vert_text = (src_shaders / vert_file).read_text(encoding="utf-8-sig") if vert_file else None
        txt_file = next((f for f in files if f.endswith(".txt")), None)
        defaults = parse_shader_defaults(src_shaders / txt_file) if txt_file else OrderedDict()
        uniforms = shader_uniforms(frag_text, vert_text)
        (out / frag_file).write_text(frag_text, encoding="utf-8", newline="\n")
        if vert_file:
            (out / vert_file).write_text(vert_text, encoding="utf-8", newline="\n")
        meta[shader_name] = {
            "frag": f"vs-matt/{Path(frag_file).stem}",
            "vert": (f"vs-matt/{vert_file}") if vert_file else None,
            "defaults": defaults,
            "uniforms": uniforms,
            "hasTime": ("iTime" in uniforms),
        }
    # perspective shaders used by the eclipsewg stage
    for base, vert_file, frag_out in (
        ("perspective", "perspective.vert", None),
        ("perspectiveBeam", "perspectiveBeam.vert", "perspectiveBeam.frag"),
    ):
        vtxt = (src_shaders / vert_file).read_text(encoding="utf-8-sig")
        (out / vert_file).write_text(vtxt, encoding="utf-8", newline="\n")
        if frag_out:
            ftxt = (src_shaders / frag_out).read_text(encoding="utf-8-sig")
            (out / frag_out).write_text(ftxt, encoding="utf-8", newline="\n")
            frag_path = f"vs-matt/{Path(frag_out).stem}"
        else:
            # passthrough fragment shader for perspective vertex shader
            ftxt = "#pragma header\nvoid main() {\n\tgl_FragColor = flixel_texture2D(bitmap, openfl_TextureCoordv);\n}\n"
            (out / f"{base}.frag").write_text(ftxt, encoding="utf-8", newline="\n")
            frag_path = f"vs-matt/{base}"
        meta[base] = {
            "frag": frag_path,
            "vert": f"vs-matt/{vert_file}",
            "defaults": OrderedDict(),
            "uniforms": shader_uniforms(ftxt, vtxt) | {"viewMatrix", "perspectiveMatrix", "zOffset", "vertexXOffset", "vertexYOffset", "vertexZOffset", "iTime"},
            "hasTime": True,
        }
    print("[shaders] prepared", len(meta))
    return meta


def parse_modchart(song_key, shader_meta):
    """Parse modchart.xml into (shader inits, camera assignments, tween events)."""
    root = ET.parse(SRC / "data" / song_key / "modchart.xml").getroot()
    inits = []
    shaders_by_name = OrderedDict()
    cam_shaders = {"game": [], "hud": [], "other": []}
    for el in root.find("Init"):
        a = el.attrib
        typ = a.get("type")
        if typ == "initShader":
            name = a.get("name")
            shaders_by_name[name] = {"name": name, "type": a.get("shader"), "props": OrderedDict()}
        elif typ == "setCameraShader":
            cam = a.get("camera", "game").lower()
            nm = a.get("name")
            if cam not in cam_shaders:
                cam_shaders[cam] = []
            if nm not in cam_shaders[cam]:
                cam_shaders[cam].append(nm)
        elif typ == "setShaderProperty":
            nm = a.get("name")
            if nm in shaders_by_name:
                shaders_by_name[nm]["props"][a.get("property")] = float(a.get("value"))
    events = []
    ease_map = {"cubeOut": 0, "cubeIn": 1, "cubeInOut": 2, "expoOut": 3, "expoIn": 4, "linear": 5, "quartOut": 6, "quartIn": 7}
    for el in root.find("Events"):
        a = el.attrib
        if a.get("type") != "tweenShaderProperty":
            continue
        events.append([
            int(a.get("step", 0)), a.get("name"), a.get("property"),
            float(a.get("startValue", 0)), float(a.get("value", 0)),
            float(a.get("time", 0)), ease_map.get(a.get("ease", "cubeOut"), 0),
        ])
    events.sort(key=lambda e: e[0])
    return list(shaders_by_name.values()), cam_shaders, events


# ---------------------------------------------------------------------------
# HScript: song scripts
# ---------------------------------------------------------------------------
HS_HEADER = """// Generated by tools/vs_matt_port/build_mod.py
import StringTools;
import flixel.FlxCamera;
import flixel.FlxG;
import flixel.FlxSprite;
import flixel.addons.display.FlxRuntimeShader;
import flixel.text.FlxText;
import flixel.tweens.FlxEase;
import flixel.tweens.FlxTween;
import flixel.util.FlxColor;
import flixel.util.FlxTimer;
import funkin.Preferences;
import openfl.filters.ShaderFilter;
import openfl.utils.Assets;
import funkin.Conductor;
import funkin.Paths;
import funkin.modding.events.ScriptEvent;
import funkin.modding.events.PauseScriptEvent;
import funkin.modding.events.SongRetryEvent;
import funkin.modding.events.SongEventScriptEvent;
import funkin.modding.events.SongTimeScriptEvent;
import funkin.modding.events.UpdateScriptEvent;
import funkin.modding.events.NoteScriptEvent;
import funkin.play.PlayState;
import funkin.play.song.Song;
import funkin.play.stage.StageProp;
import funkin.play.character.BaseCharacter;
import funkin.play.character.AnimateAtlasCharacter;
import funkin.play.character.SparrowCharacter;
import funkin.play.character.BaseCharacter.CharacterType;
import funkin.graphics.video.FunkinVideoSprite;
import funkin.play.cutscene.VideoCutscene;
import funkin.play.cutscene.CutsceneType;
import funkin.data.character.CharacterDataParser;
"""

SHADER_RUNTIME = r"""
  var shaders:Map<String, FlxRuntimeShader> = ["__none__" => null];
  var activeTweens:Map<String, FlxTween> = ["__none__" => null];
  var activeTweenList:Array<FlxTween> = [];
  var timeShaders:Array<String> = [];
  var gameFilters:Array<ShaderFilter> = [];
  var hudFilters:Array<ShaderFilter> = [];
  var otherFilters:Array<ShaderFilter> = [];
  var filtersReady:Bool = false;

  function getCam(name:String):FlxCamera {
    if (name == "hud") return PlayState.instance.camHUD;
    if (name == "other") return PlayState.instance.camCutouts;
    return PlayState.instance.camGame;
  }

  function getFilterList(name:String):Array<ShaderFilter> {
    if (name == "hud") return hudFilters;
    if (name == "other") return otherFilters;
    return gameFilters;
  }

  function addShader(name:String, fragKey:String, ?vertFile:String, ?props:Array<Array<Dynamic>>):Void {
    var fragText:String = Assets.getText(Paths.frag(fragKey));
    var vertText:String = null;
    if (vertFile != null && vertFile != "") {
      vertText = Assets.getText(Paths.file("shaders/" + vertFile));
    }
    var sh:FlxRuntimeShader = new FlxRuntimeShader(fragText, vertText);
    if (props != null) {
      for (p in props) {
        sh.setFloat(p[0], p[1]);
      }
    }
    shaders.set(name, sh);
    if (hasTimeShader(name)) {
      timeShaders.push(name);
    }
  }

  function hasTimeShader(name:String):Bool {
    return TIME_SHADERS.indexOf(name) >= 0;
  }

  function attachCamera(name:String, shaderName:String):Void {
    var camName:String = name;
    if (shaderName == null) return;
    var sh = shaders.get(shaderName);
    if (sh == null) return;
    if (filtersReady) {
      // attach immediately after setup
      var list = getFilterList(camName);
      list.push(new ShaderFilter(sh));
      getCam(camName).filters = list;
      getCam(camName).filtersEnabled = true;
    } else {
      pendingAttach.push([camName, shaderName]);
    }
  }

  var pendingAttach:Array<Array<String>> = [];

  function finishShaderSetup():Void {
    filtersReady = true;
    for (a in pendingAttach) {
      var list = getFilterList(a[0]);
      var sh = shaders.get(a[1]);
      if (sh != null) list.push(new ShaderFilter(sh));
    }
    applyAllFilters();
    pendingAttach = [];
  }

  function applyAllFilters():Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    ps.camGame.filters = gameFilters.length > 0 ? gameFilters : null;
    ps.camHUD.filters = hudFilters.length > 0 ? hudFilters : null;
    ps.camCutouts.filters = otherFilters.length > 0 ? otherFilters : null;
    if (gameFilters.length > 0) ps.camGame.filtersEnabled = true;
    if (hudFilters.length > 0) ps.camHUD.filtersEnabled = true;
  }

  function cleanupShaderRuntime():Void {
    var ps = PlayState.instance;
    if (ps != null) {
      try { ps.camGame.filters = null; } catch (e:Dynamic) { }
      try { ps.camHUD.filters = null; } catch (e:Dynamic) { }
      try { ps.camCutouts.filters = null; } catch (e:Dynamic) { }
    }
    for (tw in activeTweenList) {
      if (tw != null) tw.cancel();
    }
    activeTweenList = [];
    activeTweens = ["__none__" => null];
    gameFilters = [];
    hudFilters = [];
    otherFilters = [];
    pendingAttach = [];
    filtersReady = false;
    shaders = ["__none__" => null];
    timeShaders = [];
    mcIdx = 0;
  }

  function getEase(i:Int):Float->Float {
    switch (i) {
      case 0: return FlxEase.cubeOut;
      case 1: return FlxEase.cubeIn;
      case 2: return FlxEase.cubeInOut;
      case 3: return FlxEase.expoOut;
      case 4: return FlxEase.expoIn;
      case 5: return FlxEase.linear;
      case 6: return FlxEase.quartOut;
      case 7: return FlxEase.quartIn;
      default: return FlxEase.cubeOut;
    }
  }

  function parseEaseName(n:String):Float->Float {
    switch (n) {
      case "cubeOut": return FlxEase.cubeOut;
      case "cubeIn": return FlxEase.cubeIn;
      case "cubeInOut": return FlxEase.cubeInOut;
      case "expoOut": return FlxEase.expoOut;
      case "expoIn": return FlxEase.expoIn;
      case "expoInOut": return FlxEase.expoInOut;
      case "linear": return FlxEase.linear;
      case "quartOut": return FlxEase.quartOut;
      case "quartIn": return FlxEase.quartIn;
      case "sineOut": return FlxEase.sineOut;
      case "sineInOut": return FlxEase.sineInOut;
      case "backOut": return FlxEase.backOut;
      case "bounceOut": return FlxEase.bounceOut;
      case "smootherStepInOut": return FlxEase.smootherStepInOut;
      default: return FlxEase.linear;
    }
  }

  function triggerShaderEvent(ev:Array<Dynamic>):Void {
    var name:String = ev[1];
    var prop:String = ev[2];
    var from:Float = ev[3];
    var to:Float = ev[4];
    var steps:Float = ev[5];
    var easeIdx:Int = ev[6];
    var sh = shaders.get(name);
    if (sh == null) return;
    var key:String = name + "." + prop;
    var old = activeTweens.get(key);
    if (old != null) {
      old.cancel();
      activeTweens.remove(key);
    }
    sh.setFloat(prop, from);
    var dur:Float = steps * Conductor.instance.stepLengthMs / 1000.0;
    if (dur <= 0.0001) {
      sh.setFloat(prop, to);
      return;
    }
    var tw = FlxTween.num(from, to, dur, {ease: getEase(easeIdx), onUpdate: function(t:FlxTween) {
      sh.setFloat(prop, cast(t, flixel.tweens.NumTween).value);
    }});
    activeTweens.set(key, tw);
    activeTweenList.push(tw);
  }

  var mcIdx:Int = 0;

  function processModchart():Void {
    if (mcEvents.length == 0) return;
    var step:Int = Conductor.instance.currentStep;
    while (mcIdx < mcEvents.length && mcEvents[mcIdx][0] <= step) {
      triggerShaderEvent(mcEvents[mcIdx]);
      mcIdx++;
    }
  }

  function updateShaderTime():Void {
    if (timeShaders.length == 0) return;
    var t:Float = Conductor.instance.songPosition / 1000.0;
    for (name in timeShaders) {
      var sh = shaders.get(name);
      if (sh != null) sh.setFloat("iTime", t);
    }
  }
"""


def hs_val(v):
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return "true" if v else "false"
    return repr(float(v)) if isinstance(v, float) else str(v)


def shader_setup_code(modchart_key, shader_meta):
    """Return (has_time_list, setup_body_lines, mc_events)."""
    if not modchart_key:
        return [], [], []
    shader_inits, cam_shaders, events = parse_modchart(modchart_key, shader_meta)
    lines = []
    time_names = []
    for si in shader_inits:
        name = si["name"]
        st = shader_meta.get(si["type"])
        if st is None:
            print("  WARN unknown shader type", si["type"])
            continue
        # defaults from .txt, then init setShaderProperty overrides
        props = OrderedDict()
        for k, v in st["defaults"].items():
            if k in st["uniforms"]:
                props[k] = float(v)
        for k, v in si["props"].items():
            if k in st["uniforms"]:
                props[k] = float(v)
            else:
                # still pass through; some shader names differ from txt names
                props[k] = float(v)
        if st["hasTime"] and "iTime" not in props:
            props["iTime"] = 0.0
            time_names.append(name)
        if st["hasTime"] and name not in time_names:
            time_names.append(name)
        prop_str = ", ".join(f'["{k}", {hs_val(v)}]' for k, v in props.items())
        vert = st["vert"] or ""
        lines.append(f'    addShader("{name}", "{st["frag"]}", "{vert}", [{prop_str}]);')
    for cam, names in cam_shaders.items():
        for nm in names:
            lines.append(f'    attachCamera("{cam}", "{nm}");')
    lines.append("    finishShaderSetup();")
    return time_names, lines, events


def song_class_name(sid, variation="default"):
    base = re.sub(r"[^A-Za-z0-9]", " ", sid).title().replace(" ", "")
    if variation == "default":
        return base + "Song"
    vb = re.sub(r"[^A-Za-z0-9]", " ", variation).title().replace(" ", "")
    return base + vb + "Song"


def section_modes_for_chart(chart_raw):
    """Psych section camera targets: 0 = BF, 1 = dad, 2 = GF (gfSection wins)."""
    modes = []
    for sec in chart_raw.get("notes", []):
        if sec.get("gfSection"):
            modes.append(2)
        elif bool(sec.get("mustHitSection", False)):
            modes.append(0)
        else:
            modes.append(1)
    return modes


def build_helpers_hs(section_modes, include_title=True):
    cam_map = ", ".join(f'"{cid}" => {float(v)}' for cid, v in sorted(CHAR_PSYCH_CAM_X.items()))
    anchor_x = []
    anchor_y = []
    for sid, slots in sorted(STAGE_ANCHORS.items()):
        for slot, xy in slots.items():
            anchor_x.append(f'"{sid}:{slot}" => {float(xy[0])}')
            anchor_y.append(f'"{sid}:{slot}" => {float(xy[1])}')
    pos_x = ", ".join(f'"{cid}" => {float(xy[0])}' for cid, xy in sorted(CHAR_SRC_POS.items()))
    pos_y = ", ".join(f'"{cid}" => {float(xy[1])}' for cid, xy in sorted(CHAR_SRC_POS.items()))
    helpers = HELPERS_HS
    if not include_title:
        start = helpers.index("  function setupTitle():Void {")
        end = helpers.index("  function doCameraFlash(duration:Float):Void {")
        helpers = helpers[:start] + helpers[end:]
    return (helpers
            .replace("__SECTION_MODES__", json.dumps(section_modes))
            .replace("__CHAR_CAM_X__", cam_map)
            .replace("__STAGE_ANCHOR_X__", ", ".join(anchor_x))
            .replace("__STAGE_ANCHOR_Y__", ", ".join(anchor_y))
            .replace("__CHAR_POS_X__", pos_x)
            .replace("__CHAR_POS_Y__", pos_y))


def split_ex_fx_events():
    data = load_json(BOB / "data" / "split" / "effects-ex.json")["song"]
    events = []
    for sec in data.get("notes", []):
        for n in sec.get("sectionNotes", []):
            if not isinstance(n, list) or len(n) < 2:
                continue
            kind = str(n[3]) if len(n) > 3 and n[3] is not None else "normal"
            events.append((float(n[0]), int(n[1]), kind))
    events.sort(key=lambda e: (e[0], e[1]))
    return events


def build_split_ex_overlay_code():
    events = split_ex_fx_events()
    fields = []
    fields.append("  var splitAre:Array<FlxSprite> = [];")
    fields.append("  var splitLights:Array<FlxSprite> = [];")
    fields.append("  var splitGlows:Array<FlxSprite> = [];")
    fields.append("  var splitGlowsMirror:Array<FlxSprite> = [];")
    fields.append("  var splitStageSprites:Array<FlxSprite> = [];")
    fields.append("  var splitMode:Bool = false;")
    fields.append("  var splitSoftMode:Bool = false;")
    fields.append("  var splitCamMode:Bool = false;")
    fields.append("  var splitExtraZoom:Bool = false;")
    fields.append("  var splitCurLight:Int = 0;")
    fields.append("  var splitStageLightness:Float = 1.0;")
    fields.append("  var splitDefaultZoom:Float = 0.75;")
    fields.append("  var splitFollowX:Float = 600.92;")
    fields.append("  var splitFollowY:Float = 447.52;")
    fields.append("  var splitFxEvents:Array<Array<Dynamic>> = [")
    for i, (t, lane, kind) in enumerate(events):
        comma = "," if i < len(events) - 1 else ""
        fields.append(f'    [{t:.6f}, {lane}, "{kind}"]{comma}')
    fields.append("  ];")
    fields.append("  var splitFxIndex:Int = 0;")
    fields.append("  var coolerText:Bool = false;")
    fields.append("  var coolerHue:Float = 0.0;")
    fields.append("  var splitCountdownSprites:Array<FlxSprite> = [];")
    fields.append("  var splitCountdownIndex:Int = 0;")

    init = ["    initSplitEx();"]
    update = ["    updateSplitEx(event.elapsed);", "    updateSplitCamera();"]
    beat = ["    updateSplitModes(event.beat);"]

    helpers = r"""
  function cleanupSplitEx():Void {
    var ps = PlayState.instance;
    tintSplitStage(1.0);
    for (spr in splitAre) {
      if (spr != null) {
        FlxTween.cancelTweensOf(spr);
        if (ps != null) { try { ps.remove(spr); } catch (e:Dynamic) { } }
        try { spr.destroy(); } catch (e:Dynamic) { }
      }
    }
    for (spr in splitLights) {
      if (spr != null) {
        FlxTween.cancelTweensOf(spr);
        if (ps != null) { try { ps.remove(spr); } catch (e:Dynamic) { } }
        try { spr.destroy(); } catch (e:Dynamic) { }
      }
    }
    for (spr in splitGlows) {
      if (spr != null) {
        FlxTween.cancelTweensOf(spr);
        if (ps != null) { try { ps.remove(spr); } catch (e:Dynamic) { } }
        try { spr.destroy(); } catch (e:Dynamic) { }
      }
    }
    for (spr in splitGlowsMirror) {
      if (spr != null) {
        FlxTween.cancelTweensOf(spr);
        if (ps != null) { try { ps.remove(spr); } catch (e:Dynamic) { } }
        try { spr.destroy(); } catch (e:Dynamic) { }
      }
    }
    for (spr in splitCountdownSprites) {
      if (spr != null) {
        FlxTween.cancelTweensOf(spr);
        if (ps != null) { try { ps.remove(spr); } catch (e:Dynamic) { } }
        try { spr.destroy(); } catch (e:Dynamic) { }
      }
    }
    splitAre = [];
    splitLights = [];
    splitGlows = [];
    splitGlowsMirror = [];
    splitStageSprites = [];
    splitMode = false;
    splitSoftMode = false;
    splitCamMode = false;
    splitExtraZoom = false;
    splitCurLight = 0;
    splitStageLightness = 1.0;
    splitDefaultZoom = 0.75;
    splitFollowX = 0.0;
    splitFollowY = 0.0;
    splitFxIndex = 0;
    coolerText = false;
    coolerHue = 0.0;
    splitCountdownSprites = [];
    splitCountdownIndex = 0;
    if (ps != null) {
      try { ps.camHUD.stopFlash(); } catch (e:Dynamic) { }
      try { ps.cameraFollowPoint.setPosition(0.0, 0.0); } catch (e:Dynamic) { }
    }
  }

  function initSplitEx():Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    ps.cameraZoomRate = 0;
    splitMode = false;
    splitSoftMode = false;
    splitCamMode = false;
    splitExtraZoom = false;
    splitCurLight = 0;
    splitStageLightness = 1.0;
    splitDefaultZoom = 0.75;
    splitFxIndex = 0;
    coolerText = false;
    coolerHue = 0.0;
    splitFollowX = 0.0;
    splitFollowY = 0.0;
    splitCountdownSprites = [];
    splitCountdownIndex = 0;
    try { ps.cameraFollowPoint.setPosition(0.0, 0.0); } catch (e:Dynamic) { }
    splitLights = [];
    for (i in 0...4) {
      var light = new FlxSprite(0, 0);
      light.loadGraphic(Paths.image("night/light" + i));
      light.scrollFactor.set(0, 0);
      light.cameras = [ps.camHUD];
      light.visible = false;
      light.updateHitbox();
      light.antialiasing = true;
      light.zIndex = 500;
      ps.add(light);
      splitLights.push(light);
    }
    splitGlows = [];
    splitGlowsMirror = [];
    for (i in 0...4) {
      var glow = new FlxSprite(0, 0);
      glow.loadGraphic(Paths.image("night/Glow" + i));
      glow.scrollFactor.set(0, 0);
      glow.cameras = [ps.camHUD];
      glow.visible = false;
      glow.updateHitbox();
      glow.antialiasing = true;
      glow.zIndex = 510;
      ps.add(glow);
      splitGlows.push(glow);

      var glow2 = new FlxSprite(0, 0);
      glow2.loadGraphic(Paths.image("night/Glow" + i));
      glow2.scrollFactor.set(0, 0);
      glow2.cameras = [ps.camHUD];
      glow2.visible = false;
      glow2.updateHitbox();
      glow2.antialiasing = true;
      glow2.zIndex = 515;
      ps.add(glow2);
      splitGlowsMirror.push(glow2);
    }
    splitStageSprites = [];
    if (ps.currentStage != null) {
      var stageNames:Array<String> = ["BG1", "BG2", "BG3", "BG4"];
      for (n in stageNames) {
        var prop = ps.currentStage.getNamedProp(n);
        if (prop != null) splitStageSprites.push(prop);
      }
    }
    tintSplitStage(1.0);
    splitAre = [];
    var names:Array<String> = ["ARE", "YOU", "READY"];
    for (i in 0...3) {
      var spr = new FlxSprite(0, 0);
      spr.loadGraphic(Paths.image(names[i]));
      spr.scrollFactor.set(0, 0);
      spr.cameras = [ps.camHUD];
      spr.visible = false;
      spr.zIndex = 650;
      ps.add(spr);
      splitAre.push(spr);
    }
  }

  function showSplitLight(idx:Int, alpha:Float, dur:Float):Void {
    for (light in splitLights) {
      if (light != null) light.visible = false;
    }
    if (idx >= 0 && idx < splitLights.length) {
      var l = splitLights[idx];
      if (l != null) {
        l.visible = true;
        l.alpha = alpha;
        FlxTween.tween(l, {alpha: 0.0}, dur, {ease: FlxEase.linear});
      }
    }
  }

  function updateSplitEx(elapsed:Float):Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    var songPos:Float = Conductor.instance.songPosition;
    var halfStep:Float = Conductor.instance.stepCrochet * 0.5;
    while (splitFxIndex < splitFxEvents.length && (splitFxEvents[splitFxIndex][0] - songPos) < halfStep) {
      var ev:Array<Dynamic> = splitFxEvents[splitFxIndex];
      splitFxIndex++;
      handleSplitFx(Std.int(ev[1]), Std.string(ev[2]));
    }
    if (coolerText) {
      coolerHue += 2.0;
      if (coolerHue > 358.0) coolerHue = 0.0;
      for (spr in splitAre) {
        if (spr != null) spr.color = FlxColor.fromHSL(coolerHue, 1.0, 1.0, 1.0);
      }
    }
    updateSplitCountdown();
  }

  function spawnSplitCountdown(index:Int):Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    var names:Array<String> = ["3", "2", "1", "go"];
    if (index < 0 || index >= names.length) return;
    var spr = new FlxSprite(0, 0);
    spr.loadGraphic(Paths.image(names[index]));
    spr.scrollFactor.set(0, 0);
    spr.cameras = [ps.camHUD];
    spr.x = (FlxG.initialWidth - spr.width) * 0.5;
    spr.y = (FlxG.initialHeight - spr.height) * 0.5;
    spr.zIndex = 640;
    ps.add(spr);
    splitCountdownSprites.push(spr);
    var dur:Float = Conductor.instance.beatLengthMs / 1000.0;
    FlxTween.tween(spr, {y: spr.y + 100.0, alpha: 0.0}, dur, {
      ease: FlxEase.cubeInOut,
      onComplete: function(twn:FlxTween) {
        var idx:Int = splitCountdownSprites.indexOf(spr);
        if (idx >= 0) splitCountdownSprites[idx] = null;
        if (ps != null) { try { ps.remove(spr); } catch (e:Dynamic) { } }
        try { spr.destroy(); } catch (e:Dynamic) { }
      }
    });
  }

  function updateSplitCountdown():Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    if (splitCountdownIndex >= 4) return;
    var beatMs:Float = Conductor.instance.beatLengthMs;
    if (beatMs <= 0) beatMs = 60000.0 / 170.0;
    var elapsedMs:Float = Conductor.instance.songPosition - ps.startTimestamp;
    while (splitCountdownIndex < 4 && elapsedMs >= splitCountdownIndex * beatMs) {
      spawnSplitCountdown(splitCountdownIndex);
      splitCountdownIndex++;
    }
  }

  function handleSplitFx(lane:Int, kind:String):Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    if (lane == 0) {
      if (kind == "drop") {
        ps.camGame.zoom += 0.030;
        ps.camHUD.zoom += 0.04;
      } else if (Preferences.flashingLights) {
        if (splitAre.length > 0) splitAre[0].visible = true;
        showSplitLight(0, 1.0, 0.2);
      }
    } else if (lane == 1) {
      if (kind == "drop") {
        splitCamMode = !splitCamMode;
      } else if (Preferences.flashingLights) {
        if (splitAre.length > 1) splitAre[1].visible = true;
        showSplitLight(0, 1.0, 0.2);
      }
    } else if (lane == 2) {
      if (kind == "drop") {
        splitExtraZoom = !splitExtraZoom;
      } else if (Preferences.flashingLights) {
        if (splitAre.length > 2) splitAre[2].visible = true;
        showSplitLight(0, 1.0, 0.2);
      }
    } else if (lane == 3) {
      if (kind == "drop") {
        ps.camHUD.flash(FlxColor.WHITE, 0.7);
      } else {
        for (spr in splitAre) {
          if (spr != null) spr.visible = false;
        }
      }
    } else if (lane == 4) {
      if (Preferences.flashingLights) showSplitLight(1, 1.0, 0.2);
    } else if (lane == 5) {
      splitMode = !splitMode;
    } else if (lane == 6) {
      splitSoftMode = !splitSoftMode;
    } else if (lane == 7) {
      for (spr in splitAre) {
        if (spr != null) spr.color = FlxColor.RED;
      }
      coolerHue = 0.0;
      coolerText = !coolerText;
    }
  }

  function hideSplitGroup(arr:Array<FlxSprite>):Void {
    for (spr in arr) {
      if (spr != null) spr.visible = false;
    }
  }

  function tintSplitStage(lightness:Float):Void {
    for (spr in splitStageSprites) {
      if (spr != null) spr.color = FlxColor.fromHSL(0.0, 0.0, lightness, 1.0);
    }
    splitStageLightness = lightness;
  }

  function updateSplitCamera():Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    ps.cameraZoomRate = 0;
    var section:Int = Math.floor(Conductor.instance.currentStep / 16);
    if (section >= 0 && section < sectionModes.length) {
      var mustHit:Bool = sectionModes[section] == 0;
      for (g in splitGlows) {
        if (g != null) g.flipX = mustHit;
      }
      for (m in splitGlowsMirror) {
        if (m != null) m.flipX = !mustHit;
      }
      if (splitCamMode) {
        splitFollowX = 600.92;
        splitFollowY = 447.52;
      } else if (mustHit) {
        splitFollowX = 790.36 + (splitFollowX - 790.36) * 0.1;
        splitFollowY = 480.91 + (splitFollowY - 480.91) * 0.1;
      } else {
        splitFollowX = 295.92 + (splitFollowX - 295.92) * 0.1;
        splitFollowY = 447.52 + (splitFollowY - 447.52) * 0.1;
      }
      ps.cameraFollowPoint.setPosition(splitFollowX, splitFollowY);
    }
    ps.camGame.zoom = splitDefaultZoom + (ps.camGame.zoom - splitDefaultZoom) * 0.95;
    ps.camHUD.zoom = 1.0 + (ps.camHUD.zoom - 1.0) * 0.95;
  }

  function updateSplitModes(beat:Int):Void {
    var ps = PlayState.instance;
    if (ps == null) return;

    if (splitCamMode) {
      splitDefaultZoom = 0.65;
      if (splitExtraZoom) splitDefaultZoom = 0.75;
    }

    if (Preferences.flashingLights && splitMode) {
      tintSplitStage(0.7);
      hideSplitGroup(splitLights);
      hideSplitGroup(splitGlows);
      hideSplitGroup(splitGlowsMirror);

      splitCurLight++;
      if (splitCurLight > splitLights.length - 1) splitCurLight = 0;
      if (splitCurLight >= 0 && splitCurLight < splitLights.length) {
        var l = splitLights[splitCurLight];
        if (l != null) {
          l.visible = true;
          l.alpha = 1.0;
          FlxTween.tween(l, {alpha: 0.0}, 0.3, {ease: FlxEase.linear});
        }
      }
      if (splitCurLight >= 0 && splitCurLight < splitGlows.length) {
        var g = splitGlows[splitCurLight];
        if (g != null) {
          g.visible = true;
          g.alpha = 0.8;
          FlxTween.tween(g, {alpha: 0.0}, 0.3, {ease: FlxEase.linear});
        }
      }
      if (!splitCamMode) {
        splitDefaultZoom = 0.9;
      } else if (splitCurLight >= 0 && splitCurLight < splitGlowsMirror.length) {
        var mg = splitGlowsMirror[splitCurLight];
        if (mg != null) {
          mg.visible = true;
          mg.alpha = 0.8;
          FlxTween.tween(mg, {alpha: 0.0}, 0.3, {ease: FlxEase.linear});
        }
      }
      ps.camGame.zoom += 0.030;
      ps.camHUD.zoom += 0.04;
    } else if (!splitSoftMode) {
      if (splitStageLightness < 1.0) {
        tintSplitStage(1.0);
        splitDefaultZoom = 0.75;
      }
    }

    if (Preferences.flashingLights && splitSoftMode) {
      tintSplitStage(0.8);
      if (beat % 2 == 0) {
        hideSplitGroup(splitLights);
        splitCurLight++;
        if (splitCurLight > splitLights.length - 1) splitCurLight = 0;
        if (splitCurLight >= 0 && splitCurLight < splitLights.length) {
          var l2 = splitLights[splitCurLight];
          if (l2 != null) {
            l2.visible = true;
            l2.alpha = 0.8;
            FlxTween.tween(l2, {alpha: 0.0}, 0.3, {ease: FlxEase.linear});
          }
        }
      }
      splitDefaultZoom = 0.75;
      ps.camGame.zoom += 0.030;
      ps.camHUD.zoom += 0.04;
    } else if (!splitMode) {
      if (splitStageLightness < 1.0) {
        tintSplitStage(1.0);
      }
    }

    if (ps.camGame.zoom < 1.35 && beat % 4 == 0) {
      ps.camGame.zoom += 0.015;
      ps.camHUD.zoom += 0.03;
    }
  }
"""
    return fields, init, update, beat, helpers


def generate_song_scripts(shader_meta):
    out = SCRIPTS / "songs"
    out.mkdir(parents=True, exist_ok=True)
    for spec in SONGS:
        sid = spec["id"]
        v = spec["default"]
        cls = song_class_name(sid)
        time_names, setup_lines, mc_events = shader_setup_code(v.get("modchart"), shader_meta)
        has_modchart = bool(v.get("modchart"))
        # load chart events for special handling
        chart_events = []
        song_root = Path(v.get("root", SRC))
        folder = song_root / "data" / v["folder"]
        chart_raw = load_json(folder / v["chart"])["song"]
        chart_events = convert_events(chart_raw)
        section_modes = section_modes_for_chart(chart_raw)
        ev_names = sorted(set(e["e"] for e in chart_events))
        event_code = generate_song_event_code(sid, ev_names)
        cutscene_init = generate_cutscene_code(sid)
        mc_base_code = SHADER_RUNTIME if has_modchart else ""
        if has_modchart:
            mc_base_code = mc_base_code.replace("TIME_SHADERS", "[" + ", ".join(f'"{n}"' for n in time_names) + "]")

        has_title = sid != "split-ex"
        body = []
        body.append(HS_HEADER)
        body.append(f"class {cls} extends Song")
        body.append("{")
        # fields
        if has_title:
            body.append("  var titleText:FlxText;")
            body.append("  var titleBars:Array<FlxSprite> = [];")
            body.append("  var titleBarW:Float = 0.0;")
            body.append("  var subtitleText:FlxText;")
            body.append("  var subDisplay:String = \"\";")
            body.append("  var subSeparated:Array<String> = [];")
            body.append("  var subInterval:Float = 0.1;")
            body.append("  var subWaited:Float = 0.0;")
        body.append("  var camMoveX:Float = 0.0;")
        body.append("  var camMoveY:Float = 0.0;")
        body.append("  var camFocusDad:Bool = false;")
        body.append("  var flashSprite:FlxSprite;")
        body.append("  var flashTween:FlxTween;")
        body.append("  var betterZoomTween:FlxTween;")
        body.append("  var extraSprite:FlxSprite;")
        body.append(cutscene_init)
        body.append("  var curDefaultZoom:Float = 1.0;")
        body.append("  var initialized:Bool = false;")
        if has_modchart:
            body.append(mc_base_code)
            body.append("  var mcEvents:Array<Array<Dynamic>> = [")
            for ev in mc_events:
                body.append("    " + json.dumps(ev) + ",")
            body.append("  ];")
        split_fields = []
        split_init = []
        split_update = []
        split_beat = []
        split_helpers = ""
        if sid == "split-ex":
            split_fields, split_init, split_update, split_beat, split_helpers = build_split_ex_overlay_code()
            body.extend(split_fields)
        body.append("")
        body.append("  public function new() {")
        body.append(f'    super("{sid}");')
        body.append("  }")
        body.append("")
        # lifecycle helpers
        body.append("  function cleanupSongState():Void {")
        body.append("    cleanupVideoAndCameraState();")
        if has_title:
            body.append("    cleanupTitleState();")
        body.append("    var ps = PlayState.instance;")
        body.append("    if (flashTween != null) { flashTween.cancel(); flashTween = null; }")
        body.append("    if (flashSprite != null) { if (ps != null) { try { ps.remove(flashSprite); } catch (e:Dynamic) { } } try { flashSprite.destroy(); } catch (e:Dynamic) { } flashSprite = null; }")
        body.append("    if (betterZoomTween != null) { betterZoomTween.cancel(); betterZoomTween = null; }")
        body.append("    camMoveX = 0.0;")
        body.append("    camMoveY = 0.0;")
        body.append("    camFocusDad = false;")
        body.append("    csStarted = false;")
        body.append("    csEnding = false;")
        body.append("    videoSprites = [];")
        body.append("    videoIndex = 0;")
        body.append("    noteColorTargets = [];")
        if has_modchart:
            body.append("    cleanupShaderRuntime();")
        if sid == "split-ex":
            body.append("    cleanupSplitEx();")
        if sid == "boxing-match-wg":
            body.append("    cleanupBoxingWg();")
        if sid == "boxing-match":
            body.append("    cleanupBoxingHud();")
        body.append("  }")
        body.append("")
        body.append("  function prepareSong():Void {")
        body.append("    cleanupSongState();")
        body.append("    var ps = PlayState.instance;")
        body.append("    if (ps == null) return;")
        body.append("    curDefaultZoom = ps.stageZoom;")
        if has_modchart:
            body.extend(setup_lines)
        if has_title:
            body.append("    setupTitle();")
        if split_init:
            body.extend(split_init)
        cutscene_init_oncreate = generate_cutscene_oncreate(sid)
        for line in cutscene_init_oncreate.splitlines():
            if line.strip():
                body.append(line)
        body.append("  }")
        body.append("")
        # onCreate
        body.append("  override function onCreate(event:ScriptEvent):Void {")
        body.append("    super.onCreate(event);")
        body.append("    if (initialized) return;")
        body.append("    initialized = true;")
        body.append("    prepareSong();")
        body.append("  }")
        body.append("")
        # onSongRetry
        body.append("  override function onSongRetry(event:SongRetryEvent):Void {")
        body.append("    super.onSongRetry(event);")
        body.append("    prepareSong();")
        body.append("    restoreInitialCharacters();")
        body.append("  }")
        body.append("")
        # onDestroy
        body.append("  override function onDestroy(event:ScriptEvent):Void {")
        body.append("    super.onDestroy(event);")
        body.append("    cleanupSongState();")
        body.append("    initialized = false;")
        body.append("  }")
        body.append("")
        if sid in ("boxing-match", "boxing-match-wg"):
            body.append("  override function onPause(event:PauseScriptEvent):Void {")
            body.append("    super.onPause(event);")
            body.append("    pauseMidVideos();")
            body.append("  }")
            body.append("")
            body.append("  override function onResume(event:ScriptEvent):Void {")
            body.append("    super.onResume(event);")
            body.append("    resumeMidVideos();")
            body.append("  }")
            body.append("")
        # onUpdate
        body.append("  override function onUpdate(event:UpdateScriptEvent):Void {")
        body.append("    super.onUpdate(event);")
        if has_modchart:
            body.append("    processModchart();")
            body.append("    updateShaderTime();")
        body.append("    updateSectionCamera();")
        if has_title:
            body.append("    updateTitle(event.elapsed);")
            body.append("    updateSubtitle(event.elapsed);")
        if split_update:
            body.extend(split_update)
        body.append(cutscene_update := generate_cutscene_update(sid))
        body.append("  }")
        body.append("")
        # onStepHit
        body.append("  override function onStepHit(event:SongTimeScriptEvent):Void {")
        body.append("    super.onStepHit(event);")
        body.append("    onCameraStep(event.step);")
        if has_modchart:
            body.append("    processModchart();")
        body.append(cutscene_step := generate_cutscene_step(sid))
        body.append("  }")
        body.append("")
        if split_beat:
            body.append("  override function onBeatHit(event:SongTimeScriptEvent):Void {")
            body.append("    super.onBeatHit(event);")
            body.extend(split_beat)
            body.append("  }")
            body.append("")
        # onSongStart
        body.append("  override function onSongStart(event:ScriptEvent):Void {")
        body.append("    super.onSongStart(event);")
        body.append(cutscene_songstart := generate_cutscene_songstart(sid))
        body.append("  }")
        body.append("")
        if sid == "split-ex":
            # Split EX's instrumental contains its own intro countdown; skip the vanilla countdown.
            body.append("  override function onCountdownStart(event:CountdownScriptEvent):Void {")
            body.append("    super.onCountdownStart(event);")
            body.append("    event.cancelEvent();")
            body.append("    var ps = PlayState.instance;")
            body.append("    if (ps == null) return;")
            body.append("    ps.isInCountdown = true;")
            body.append("    ps.isInCutscene = false;")
            body.append("    ps.camHUD.visible = true;")
            body.append("    Conductor.instance.update(ps.startTimestamp);")
            body.append("  }")
            body.append("")
        # onSongEnd
        body.append("  override function onSongEnd(event:ScriptEvent):Void {")
        body.append("    super.onSongEnd(event);")
        body.append(cutscene_songend := generate_cutscene_songend(sid))
        body.append("  }")
        body.append("")
        # onSongEvent
        body.append("  override function onSongEvent(scriptEvent:SongEventScriptEvent):Void {")
        body.append("    super.onSongEvent(scriptEvent);")
        body.append("    var data = scriptEvent.eventData;")
        body.append("    var kind = data.eventKind;")
        body.append("    var v:Array<Dynamic> = cast(data.value, Array<Dynamic>);")
        body.append("    var v1:String = v != null && v.length > 0 ? Std.string(v[0]) : \"\";")
        body.append("    var v2:String = v != null && v.length > 1 ? Std.string(v[1]) : \"\";")
        body.append(event_code)
        body.append(cutscene_events := generate_cutscene_events(sid))
        body.append("    scriptEvent.cancelEvent();")
        body.append("  }")
        body.append("")
        # helpers
        body.append(build_helpers_hs(section_modes, has_title))
        if split_helpers:
            body.append(split_helpers)
        if sid == "ruckus":
            body.append(RUCKUS_EXTRA_HS)
        if sid == "boxing-match":
            body.append(BOXING_HUD_EXTRA_HS)
        if sid == "boxing-match-wg":
            body.append(BOXING_WG_EXTRA_HS)
        body.append(cutscene_helpers := "")
        body.append("}")
        write_text(out / f"{sid}.hxc", "\n".join(body))

        # Variation scripts (title + section camera for legacy)
        for var_id in spec.get("variations", {}):
            var_spec = spec["variations"][var_id]
            var_root = Path(var_spec.get("root", v.get("root", SRC)))
            var_chart_path = var_root / "data" / var_spec.get("folder", v["folder"]) / var_spec.get("chart", v["chart"])
            var_modes = section_modes_for_chart(load_json(var_chart_path)["song"]) if var_chart_path.exists() else []
            vcls = song_class_name(sid, var_id)
            vb = []
            vb.append(HS_HEADER)
            vb.append(f"class {vcls} extends Song")
            vb.append("{")
            vb.append("  var titleText:FlxText;")
            vb.append("  var titleBars:Array<FlxSprite> = [];")
            vb.append("  var titleBarW:Float = 0.0;")
            vb.append("  var subtitleText:FlxText;")
            vb.append("  var subDisplay:String = \"\";")
            vb.append("  var subSeparated:Array<String> = [];")
            vb.append("  var subInterval:Float = 0.1;")
            vb.append("  var subWaited:Float = 0.0;")
            vb.append("  var initialized:Bool = false;")
            vb.append("  public function new() {")
            vb.append(f'    super("{sid}", {{variation: "{var_id}"}});')
            vb.append("  }")
            vb.append("  function cleanupVariationSongState():Void {")
            vb.append("    cleanupVideoAndCameraState();")
            vb.append("    cleanupTitleState();")
            vb.append("  }")
            vb.append("  function prepareSong():Void {")
            vb.append("    cleanupVariationSongState();")
            vb.append("    setupTitle();")
            vb.append("  }")
            vb.append("  override function onCreate(event:ScriptEvent):Void {")
            vb.append("    super.onCreate(event);")
            vb.append("    if (initialized) return;")
            vb.append("    initialized = true;")
            vb.append("    prepareSong();")
            vb.append("  }")
            vb.append("  override function onSongRetry(event:SongRetryEvent):Void {")
            vb.append("    super.onSongRetry(event);")
            vb.append("    prepareSong();")
            vb.append("    restoreInitialCharacters();")
            vb.append("  }")
            vb.append("  override function onDestroy(event:ScriptEvent):Void {")
            vb.append("    super.onDestroy(event);")
            vb.append("    cleanupVariationSongState();")
            vb.append("    initialized = false;")
            vb.append("  }")
            vb.append("  override function onUpdate(event:UpdateScriptEvent):Void {")
            vb.append("    super.onUpdate(event);")
            vb.append("    updateSectionCamera();")
            vb.append("    updateTitle(event.elapsed);")
            vb.append("  }")
            vb.append("  override function onStepHit(event:SongTimeScriptEvent):Void {")
            vb.append("    super.onStepHit(event);")
            vb.append("    onCameraStep(event.step);")
            vb.append("  }")
            vb.append(build_helpers_hs(var_modes))
            vb.append("}")
            write_text(out / f"{sid}-{var_id}.hxc", "\n".join(vb))
        print(f"[script] {sid}.hxc events={len(chart_events)} mc={len(mc_events)}")


def generate_song_event_code(sid, ev_names):
    """Generate handling for chart events (common to all songs)."""
    code = []
    # common event handlers
    code.append("""    if (kind == "Better Zoom") {
      var parts:Array<String> = v1.split(",");
      var vals:Array<String> = v2.split(",");
      var easeName:String = parts.length > 1 ? StringTools.trim(parts[1]) : "linear";
      var delta:Float = vals.length > 0 ? Std.parseFloat(StringTools.trim(vals[0])) : 0.0;
      var dur:Float = vals.length > 1 ? Std.parseFloat(StringTools.trim(vals[1])) : 0.0;
      var ps = PlayState.instance;
      var from:Float = curDefaultZoom;
      var to:Float = curDefaultZoom + delta;
      curDefaultZoom = to;
      if (betterZoomTween != null) {
        betterZoomTween.cancel();
        betterZoomTween = null;
      }
      if (dur <= 0.001) {
        ps.currentCameraZoom = to;
      } else {
        betterZoomTween = FlxTween.num(from, to, dur, {ease: parseEaseName(easeName), onUpdate: function(t:FlxTween) {
          ps.currentCameraZoom = cast(t, flixel.tweens.NumTween).value;
        }});
      }
    } else if (kind == "Change Character") {
      changeCharacter(v1, v2);
    } else if (kind == "Play Animation") {
      playCharacterAnim(v2, v1, true);
    } else if (kind == "subtitle") {
      handleSubtitle(v1, v2);
    } else if (kind == "Flash Camera") {
      var dur:Float = Std.parseFloat(v1);
      if (Math.isNaN(dur) || dur <= 0) dur = 0.5;
      doCameraFlash(dur);
    } else if (kind == "FocusCamera") {
      camFocusDad = v1 == "1";
    }""")
    if sid == "split-ex":
        code[0] = code[0].replace(
            '    } else if (kind == "subtitle") {\n'
            '      handleSubtitle(v1, v2);\n'
            '    } else if (kind == "Flash Camera") {',
            '    } else if (kind == "Flash Camera") {'
        )
    return "\n".join(code)


def generate_cutscene_code(sid):
    init = """  var csStarted:Bool = false;
  var csEnding:Bool = false;
  var videoSprites:Array<Dynamic> = [];
  var videoIndex:Int = 0;
  var noteColorTargets:Array<Int> = [];"""
    return init


def generate_cutscene_oncreate(sid):
    if sid == "boxing-match-wg":
        return """    preloadMidVideo("BMWG_intro");
    preloadMidVideo("BMWG_midcutscene");
    setupBoxingWg();"""
    if sid == "boxing-match":
        return """    preloadMidVideo("BM_midcutscene");"""
    return ""


def generate_cutscene_update(sid):
    if sid == "boxing-match-wg":
        return """    cleanupMidVideo();
    updateBoxingWg(event.elapsed);"""
    if sid == "boxing-match":
        return """    cleanupMidVideo();"""
    return ""


def generate_cutscene_step(sid):
    if sid == "boxing-match":
        return """    if (event.step == 1536) {
      playMidVideo("BM_midcutscene");
    }
    updateBoxingHud(event.step);"""
    if sid == "boxing-match-wg":
        return """    stepBoxingWg(event.step);"""
    return ""


def generate_cutscene_songstart(sid):
    if sid == "boxing-match-wg":
        return """    setupBoxingWg();
    playMidVideo("BMWG_intro", 0, true);"""
    return ""


def generate_cutscene_songend(sid):
    if sid == "target-practice-wg":
        return """    if (!csEnding) {
      csEnding = true;
      event.cancelEvent();
      PlayState.instance.camGame.visible = false;
      PlayState.instance.isInCutscene = true;
      VideoCutscene.play(Paths.videos("TPWG_endcutscene"), CutsceneType.ENDING);
    }"""
    return ""


def generate_cutscene_events(sid):
    return ""


# Helper HScript code shared by song scripts
HELPERS_HS = r"""
  var preloadedMidVideos:Map<String, Dynamic> = ["__none__" => null];
  var preloadedMidVideoList:Array<Dynamic> = [];
  var activeVideos:Array<Dynamic> = [];
  var activeVideoBackdrop:FlxSprite = null;
  var pendingVideoCleanup:Bool = false;
  var midVideosPausedByMenu:Bool = false;

  function fitMidVideo(v:Dynamic, cam:Dynamic):Void {
    if (v == null || cam == null) return;
    try {
      if (v.bitmap == null || v.bitmap.bitmapData == null) return;
      var vw:Float = v.bitmap.bitmapData.width;
      var vh:Float = v.bitmap.bitmapData.height;
      var camW:Float = cam.width;
      var camH:Float = cam.height;
      if (vw <= 0 || vh <= 0 || camW <= 0 || camH <= 0) return;
      var sc:Float = Math.min(camW / vw, camH / vh);
      v.setGraphicSize(vw * sc, vh * sc);
      v.updateHitbox();
      v.x = (camW - v.width) * 0.5;
      v.y = (camH - v.height) * 0.5;
    } catch (e:Dynamic) { }
  }

  function makeMidVideoSprite(name:String):Dynamic {
    var ps = PlayState.instance;
    if (ps == null) return null;
    var vid:Dynamic = null;
    try {
      vid = new FunkinVideoSprite(0, 0);
    } catch (e:Dynamic) {
      return null;
    }
    if (vid == null) return null;
    try {
      // Psych's mid-song videos are silent overlays; they never pause the song.
      // Disable audio output entirely so LibVLC cannot interfere with OpenAL music.
      vid.bitmap.volumeAdjust = 0.0;
      vid.bitmap.volume = 0.0;
    } catch (e:Dynamic) { }
    try {
      vid.bitmap.onFormatSetup.add(function():Void {
        var targetCam:Dynamic = null;
        try {
          if (vid.cameras != null && vid.cameras.length > 0) targetCam = vid.cameras[0];
        } catch (e:Dynamic) { }
        if (targetCam == null) targetCam = ps.camHUD;
        fitMidVideo(vid, targetCam);
      });
      vid.bitmap.onEndReached.add(function():Void {
        if (activeVideos.indexOf(vid) >= 0) pendingVideoCleanup = true;
      });
      vid.bitmap.onEncounteredError.add(function(msg:String):Void {
        if (activeVideos.indexOf(vid) >= 0) pendingVideoCleanup = true;
      });
    } catch (e:Dynamic) { }
    vid.scrollFactor.set(0, 0);
    vid.visible = false;
    vid.active = false;
    ps.add(vid);
    ps.refresh();
    return vid;
  }

  function preloadMidVideo(name:String):Void {
    // Open and prepare the video during the loading/countdown so that starting
    // it on the exact chart step has no load delay and stays in sync with audio.
    var ps = PlayState.instance;
    if (ps == null) return;
    if (preloadedMidVideos.exists(name)) {
      var existing:Dynamic = preloadedMidVideos.get(name);
      if (existing != null) return;
    }
    var path:String = Paths.videos(name);
    if (!Assets.exists(path)) return;
    var vid:Dynamic = makeMidVideoSprite(name);
    if (vid == null) return;
    var opts:Array<String> = [":no-audio", ":sub-language=none"];
    var ok:Bool = false;
    try {
      ok = vid.precache(path, opts);
    } catch (e:Dynamic) {
      ok = false;
    }
    if (!ok) {
      try { if (ps != null) ps.remove(vid); } catch (e:Dynamic) { }
      try { vid.destroy(); } catch (e:Dynamic) { }
      return;
    }
    preloadedMidVideos.set(name, vid);
    preloadedMidVideoList.push(vid);
  }

  function takePreloadedVideo(name:String):Dynamic {
    var vid:Dynamic = null;
    if (preloadedMidVideos.exists(name)) vid = preloadedMidVideos.get(name);
    if (vid == null) return null;
    preloadedMidVideos.set(name, null);
    var idx:Int = preloadedMidVideoList.indexOf(vid);
    if (idx >= 0) preloadedMidVideoList[idx] = null;
    return vid;
  }

  function destroyVideoSprite(v:Dynamic):Void {
    if (v == null) return;
    var ps = PlayState.instance;
    try { v.stop(); } catch (e:Dynamic) { }
    try { if (ps != null) ps.remove(v); } catch (e:Dynamic) { }
    try { v.destroy(); } catch (e:Dynamic) { }
  }

  function stopActiveVideos():Void {
    var ps = PlayState.instance;
    for (v in activeVideos) {
      destroyVideoSprite(v);
    }
    activeVideos = [];
    if (activeVideoBackdrop != null) {
      try { if (ps != null) ps.remove(activeVideoBackdrop); } catch (e:Dynamic) { }
      try { activeVideoBackdrop.destroy(); } catch (e:Dynamic) { }
      activeVideoBackdrop = null;
    }
    pendingVideoCleanup = false;
    midVideosPausedByMenu = false;
  }

  function clearPreloadedVideos():Void {
    for (v in preloadedMidVideoList) {
      if (v != null) destroyVideoSprite(v);
    }
    preloadedMidVideoList = [];
    preloadedMidVideos = ["__none__" => null];
  }

  function pauseMidVideos():Void {
    if (activeVideos.length == 0) return;
    var pausedAny:Bool = false;
    for (v in activeVideos) {
      if (v != null) {
        try {
          v.pause();
          pausedAny = true;
        } catch (e:Dynamic) { }
      }
    }
    if (pausedAny) midVideosPausedByMenu = true;
  }

  function resumeMidVideos():Void {
    if (!midVideosPausedByMenu) return;
    midVideosPausedByMenu = false;
    for (v in activeVideos) {
      if (v != null) {
        try { v.resume(); } catch (e:Dynamic) { }
      }
    }
  }

  function cleanupMidVideo():Void {
    if (!pendingVideoCleanup) return;
    stopActiveVideos();
  }

  function cleanupVideoAndCameraState():Void {
    stopActiveVideos();
    clearPreloadedVideos();
    camSectionInited = false;
    lastCamSection = -1;
  }

  function restoreInitialCharacters():Void {
    var ps = PlayState.instance;
    if (ps == null || ps.currentStage == null || ps.currentChart == null) return;
    var chars = ps.currentChart.characters;
    if (chars == null) return;
    var stage = ps.currentStage;
    if (chars.opponent != null && chars.opponent != "") {
      var dad = stage.getDad();
      if (dad == null || dad.characterId != chars.opponent) changeCharacter("dad", chars.opponent);
    }
    if (chars.player != null && chars.player != "") {
      var bf = stage.getBoyfriend();
      if (bf == null || bf.characterId != chars.player) changeCharacter("bf", chars.player);
    }
    if (chars.girlfriend != null && chars.girlfriend != "") {
      var gf = stage.getGirlfriend();
      if (gf == null || gf.characterId != chars.girlfriend) changeCharacter("gf", chars.girlfriend);
    }
  }

  function playMidVideo(name:String, ?videoIdx:Int, ?placeOnHUD:Bool = false):Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    stopActiveVideos();
    var path:String = Paths.videos(name);
    if (!Assets.exists(path)) return;
    var vid:Dynamic = takePreloadedVideo(name);
    var needsLoad:Bool = false;
    if (vid == null) {
      vid = makeMidVideoSprite(name);
      if (vid == null) return;
      needsLoad = true;
    }
    // Psych's mid-song videos are silent overlays; they never pause the song.
    // placeOnHUD == false (default): draw on the top cutscene camera over the HUD.
    // placeOnHUD == true: draw on camHUD behind the notes/HUD, covering the stage.
    var onHud:Bool = placeOnHUD == true;
    var cam:FlxCamera = onHud ? ps.camHUD : ps.camCutscene;
    var bgIndex:Int = onHud ? -900 : 400;
    var vidIndex:Int = onHud ? -899 : 500;
    // Fullscreen black backdrop hides the stage and HUD in letterboxed areas
    // when the video's aspect ratio does not match the display.
    var backdrop:FlxSprite = new FlxSprite(-200, -200);
    backdrop.makeGraphic(FlxG.width * 2, FlxG.height * 2, 0xFF000000);
    backdrop.scrollFactor.set(0, 0);
    backdrop.cameras = [cam];
    backdrop.zIndex = bgIndex;
    vid.cameras = [cam];
    vid.zIndex = vidIndex;
    fitMidVideo(vid, cam);
    vid.visible = true;
    vid.active = false;
    try { vid.alpha = 1.0; } catch (e:Dynamic) { }
    ps.add(backdrop);
    ps.refresh();
    var opts:Array<String> = [":no-audio", ":sub-language=none"];
    var started:Bool = false;
    try {
      if (needsLoad) {
        if (vid.load(path, opts)) {
          try { vid.bitmap.position = 0.0; } catch (e:Dynamic) { }
          started = vid.play();
        }
      } else {
        // Preloaded and paused at the first frame: start immediately on the beat.
        try { vid.bitmap.position = 0.0; } catch (e:Dynamic) { }
        started = vid.play();
      }
    } catch (e:Dynamic) {
      started = false;
    }
    if (started) {
      activeVideos.push(vid);
      activeVideoBackdrop = backdrop;
      midVideosPausedByMenu = false;
    } else {
      destroyVideoSprite(vid);
      try { ps.remove(backdrop); } catch (e:Dynamic) { }
      try { backdrop.destroy(); } catch (e:Dynamic) { }
    }
  }
  function setupTitle():Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    var songDisplay:String = songName;
    var composerName:String = songArtist;
    var charterName:String = charter;
    // Auto-width text so the intro bars match the original header.lua sizing.
    titleText = new FlxText(-500, 214, 0, songDisplay + "\nComposer: " + composerName + "\nCharter: " + charterName, 30);
    titleText.setFormat(Paths.font("vcr.ttf"), 30, 0xFFFFFFFF, "left");
    titleText.cameras = [ps.camHUD];
    titleText.scrollFactor.set(0, 0);
    titleText.zIndex = 1000;
    titleBarW = titleText.width + 250.0;
    titleBars = [];
    for (i in 0...11) {
      var bar = new FlxSprite(0, 200 + (12 * i + 1));
      bar.makeGraphic(Std.int(titleBarW), 12, 0xFF000000);
      bar.x = -titleBarW;
      bar.alpha = 0.7;
      bar.cameras = [ps.camHUD];
      bar.scrollFactor.set(0, 0);
      bar.zIndex = 999;
      ps.add(bar);
      titleBars.push(bar);
    }
    titleText.x = -30.0 - titleBarW;
    ps.add(titleText);
    subtitleText = new FlxText(0, 500, 1280, "", 27);
    subtitleText.setFormat(Paths.font("vcr.ttf"), 27, 0xFFFFFFFF, "center");
    subtitleText.cameras = [ps.camHUD];
    subtitleText.scrollFactor.set(0, 0);
    subtitleText.zIndex = 1000;
    subtitleText.visible = false;
    ps.add(subtitleText);
  }

  var titleTweened:Bool = false;
  var titleTimer:Float = -1.0;

  function updateTitle(elapsed:Float):Void {
    if (titleText == null) return;
    if (!titleTweened && Conductor.instance.songPosition > 0) {
      titleTweened = true;
      for (i in 0...titleBars.length) {
        var bar = titleBars[i];
        if (bar == null) continue;
        var even:Bool = i % 2 == 0;
        var tx:Float = -50.0 - (5.0 * i + 1.0) - (even ? 0.0 : 70.0);
        FlxTween.tween(bar, {x: tx}, even ? 1.0 : 1.3, {ease: FlxEase.backOut});
      }
      FlxTween.tween(titleText, {x: 30}, 0.7, {ease: FlxEase.sineOut});
      titleTimer = 6.0;
    }
    if (titleTimer > 0) {
      titleTimer -= elapsed;
      if (titleTimer <= 0) {
        for (i in 0...titleBars.length) {
          var bar = titleBars[i];
          if (bar == null) continue;
          var even:Bool = i % 2 == 0;
          FlxTween.tween(bar, {x: -200.0 - titleBarW}, even ? 1.3 : 1.0, {ease: FlxEase.smootherStepInOut});
        }
        FlxTween.tween(titleText, {x: -170.0 - titleBarW}, 1.0, {ease: FlxEase.smootherStepInOut});
      }
    }
  }

  function updateSubtitle(elapsed:Float):Void {
    if (subtitleText == null) return;
    if (subDisplay != "" && subSeparated.length == 0) {
      subWaited = 0;
    }
    subWaited += elapsed;
    while (subWaited > subInterval && subSeparated.length > 0) {
      subDisplay += subSeparated.shift();
      subWaited -= subInterval;
    }
    subtitleText.visible = subDisplay != "";
    subtitleText.text = subDisplay;
  }

  function handleSubtitle(v1:String, v2:String):Void {
    var parts:Array<String> = v1.split(",");
    var cps:Float = parts.length > 0 ? Std.parseFloat(StringTools.trim(parts[0])) : 0.0;
    var mode:String = parts.length > 1 ? StringTools.trim(parts[1]) : "replace";
    if (mode == "remove" || mode == "replace") {
      subDisplay = "";
      subSeparated = [];
    }
    if (mode == "remove") return;
    subInterval = cps > 0 ? 1.0 / cps : 0.1;
    if (mode == "addNext") {
      subSeparated.push("\n");
    }
    if (cps <= 0) {
      while (subSeparated.length > 0) subDisplay += subSeparated.shift();
      subDisplay += v2;
    } else {
      for (i in 0...v2.length) {
        subSeparated.push(v2.substr(i, 1));
      }
    }
  }

  function cleanupTitleState():Void {
    var ps = PlayState.instance;
    if (titleText != null) {
      FlxTween.cancelTweensOf(titleText);
      if (ps != null) { try { ps.remove(titleText); } catch (e:Dynamic) { } }
      try { titleText.destroy(); } catch (e:Dynamic) { }
      titleText = null;
    }
    for (bar in titleBars) {
      if (bar != null) {
        FlxTween.cancelTweensOf(bar);
        if (ps != null) { try { ps.remove(bar); } catch (e:Dynamic) { } }
        try { bar.destroy(); } catch (e:Dynamic) { }
      }
    }
    titleBars = [];
    titleBarW = 0.0;
    titleTweened = false;
    titleTimer = -1.0;
    if (subtitleText != null) {
      if (ps != null) { try { ps.remove(subtitleText); } catch (e:Dynamic) { } }
      try { subtitleText.destroy(); } catch (e:Dynamic) { }
      subtitleText = null;
    }
    subDisplay = "";
    subSeparated = [];
    subInterval = 0.1;
    subWaited = 0.0;
  }

  function doCameraFlash(duration:Float):Void {
    var ps = PlayState.instance;
    if (flashSprite != null) {
      ps.remove(flashSprite);
      flashSprite.destroy();
    }
    if (flashTween != null) flashTween.cancel();
    flashSprite = new FlxSprite(0, 0);
    flashSprite.makeGraphic(1280, 720, 0xFFFFFFFF);
    flashSprite.scrollFactor.set(0, 0);
    flashSprite.cameras = [ps.camGame];
    flashSprite.zIndex = 900;
    flashSprite.alpha = 1.0;
    ps.add(flashSprite);
    flashTween = FlxTween.tween(flashSprite, {alpha: 0.0}, duration, {ease: FlxEase.linear, onComplete: function(t:FlxTween) {
      if (flashSprite != null) {
        ps.remove(flashSprite);
        flashSprite.destroy();
        flashSprite = null;
      }
    }});
  }

  function makeCharacter(id:String):BaseCharacter {
    // fetchCharacter() creates the right subclass and dispatches the CREATE event
    // (which loads the atlas/sparrow frames); constructing characters directly leaves them empty.
    return CharacterDataParser.fetchCharacter(id);
  }

  function changeCharacter(target:String, charId:String):Void {
    var ps = PlayState.instance;
    if (ps == null || ps.currentStage == null) return;
    var stage = ps.currentStage;
    if (charId == null || charId == "") return;
    var charType:CharacterType = CharacterType.OTHER;
    var slot:String = "";
    var oldChar:BaseCharacter = null;
    if (target == "dad" || target == "opponent") {
      charType = CharacterType.DAD;
      slot = "dad";
      oldChar = stage.getDad(true);
    } else if (target == "bf" || target == "boyfriend" || target == "player") {
      charType = CharacterType.BF;
      slot = "bf";
      oldChar = stage.getBoyfriend(true);
    } else if (target == "gf" || target == "girlfriend") {
      charType = CharacterType.GF;
      slot = "gf";
      oldChar = stage.getGirlfriend(true);
    }
    if (oldChar != null) {
      oldChar.kill();
    }
    var newChar = makeCharacter(charId);
    if (newChar == null) { trace("[PORT] changeCharacter FAILED " + charId); return; }
    stage.addCharacter(newChar, charType);
    // Psych anchors a swapped character at stageAnchor + sourceJson.position regardless
    // of the new sprite's dimensions. v-slice's Stage.addCharacter derives it from the
    // stage's feet position, so restore the Psych anchor here.
    var sk:String = StringTools.trim(ps.currentStageId) + ":" + slot;
    if (slot != "" && stageAnchorX.exists(sk) && charPosX.exists(charId)) {
      var nx:Float = stageAnchorX.get(sk) + charPosX.get(charId);
      var ny:Float = stageAnchorY.get(sk) + charPosY.get(charId);
      newChar.x = nx;
      newChar.y = ny;
      newChar.originalPosition.set(nx, ny);
    }
    stage.refresh();
    trace("[PORT] changeCharacter " + target + " -> " + charId + " current=" + newChar.getCurrentAnimation());
  }

  function playCharacterAnim(target:String, anim:String, force:Bool = true):Void {
    var ps = PlayState.instance;
    if (ps == null || ps.currentStage == null) return;
    var c:BaseCharacter = null;
    if (target == "dad" || target == "opponent") c = ps.currentStage.getDad();
    else if (target == "bf" || target == "boyfriend" || target == "player") c = ps.currentStage.getBoyfriend();
    else if (target == "gf" || target == "girlfriend") c = ps.currentStage.getGirlfriend();
    if (c != null) {
      c.playAnimation(anim, force, false);
      trace("[PORT] playCharacterAnim " + target + " " + anim + " current=" + c.getCurrentAnimation());
    } else trace("[PORT] playCharacterAnim NO CHARACTER " + target);
  }

  // ---------------------------------------------------------------------------
  // Psych moveCameraSection()/moveCamera() port.
  // Psych focuses the camera on the current chart section: gfSection -> GF,
  // mustHitSection == false -> dad (focus + 150/-100), otherwise BF
  // (focus - 100/-100, with the character's camera_position.x negated).
  // Character cameraOffsets were pre-adjusted in build_mod.py so
  // cameraFocusPoint equals Psych's getMidpoint()+cameraPosition+stageOffset.
  // ---------------------------------------------------------------------------
  var sectionModes:Array<Int> = __SECTION_MODES__;
  var charCamX:Map<String, Float> = [__CHAR_CAM_X__];
  var stageAnchorX:Map<String, Float> = [__STAGE_ANCHOR_X__];
  var stageAnchorY:Map<String, Float> = [__STAGE_ANCHOR_Y__];
  var charPosX:Map<String, Float> = [__CHAR_POS_X__];
  var charPosY:Map<String, Float> = [__CHAR_POS_Y__];
  var camSectionInited:Bool = false;
  var lastCamSection:Int = -1;

  function getCharCamX(id:String):Float {
    if (id != null && charCamX.exists(id)) {
      var v = charCamX.get(id);
      if (v != null) return v;
    }
    return 0.0;
  }

  function moveCameraSection(sec:Int):Void {
    var ps = PlayState.instance;
    if (ps == null || ps.currentStage == null) return;
    if (sec < 0) sec = 0;
    if (sec >= sectionModes.length) return;
    var stage = ps.currentStage;
    var mode:Int = sectionModes[sec];
    var tx:Float = 0.0;
    var ty:Float = 0.0;
    if (mode == 2) {
      var gf = stage.getGirlfriend();
      if (gf == null) return;
      tx = gf.cameraFocusPoint.x;
      ty = gf.cameraFocusPoint.y;
    } else if (mode == 1) {
      var dad = stage.getDad();
      if (dad == null) return;
      tx = dad.cameraFocusPoint.x + 150.0;
      ty = dad.cameraFocusPoint.y - 100.0;
    } else {
      var bf = stage.getBoyfriend();
      if (bf == null) return;
      tx = bf.cameraFocusPoint.x - 100.0 - 2.0 * getCharCamX(bf.characterId);
      ty = bf.cameraFocusPoint.y - 100.0;
    }
    ps.cancelCameraFollowTween();
    ps.cameraFollowPoint.setPosition(tx, ty);
  }

  function updateSectionCamera():Void {
    var ps = PlayState.instance;
    if (ps == null || ps.currentStage == null) return;
    if (!camSectionInited) {
      if (ps.currentStage.getBoyfriend() == null || ps.currentStage.getDad() == null) return;
      camSectionInited = true;
      lastCamSection = 0;
      moveCameraSection(0);
    }
  }

  function onCameraStep(step:Int):Void {
    if (step < 0) return;
    if (step % 16 != 0) return;
    var sec:Int = Math.floor(step / 16);
    if (sec != lastCamSection) {
      lastCamSection = sec;
      moveCameraSection(sec);
    }
  }
"""

RUCKUS_EXTRA_HS = r"""
"""  # default event handlers already cover Change Character + Play Animation

BOXING_WG_EXTRA_HS = r"""
  var whiteBg:FlxSprite;
  var missNameTxt:FlxText;
  var missTxt:FlxText;
  var wgMissCount:Int = 0;
  var wgInitialized:Bool = false;
  var splashMatt:FlxSprite;
  var splashBf:FlxSprite;

  function setupBoxingWg():Void {
    var ps = PlayState.instance;
    if (ps == null || wgInitialized) return;
    if (ps.healthBar == null) return;
    wgInitialized = true;
    if (ps.healthBar != null) ps.healthBar.visible = false;
    if (ps.scoreText != null) ps.scoreText.visible = false;
    if (ps.iconP1 != null) ps.iconP1.visible = false;
    if (ps.iconP2 != null) ps.iconP2.visible = false;
    // white flash background over the HUD
    whiteBg = new FlxSprite(0, 0);
    whiteBg.makeGraphic(1280, 720, 0xFFFFFFFF);
    whiteBg.scrollFactor.set(0, 0);
    whiteBg.cameras = [ps.camHUD];
    whiteBg.zIndex = 800;
    whiteBg.alpha = 0.0;
    ps.add(whiteBg);
    // hidden miss counter texts for the final results
    missNameTxt = new FlxText(0, 310, 1280, "Misses", 32);
    missNameTxt.setFormat(Paths.font("vcr.ttf"), 32, 0xFFFFFFFF, "center");
    missNameTxt.cameras = [ps.camHUD];
    missNameTxt.scrollFactor.set(0, 0);
    missNameTxt.alpha = 0.0;
    missNameTxt.zIndex = 900;
    ps.add(missNameTxt);
    missTxt = new FlxText(0, 380, 1280, "0", 36);
    missTxt.setFormat(Paths.font("vcr.ttf"), 36, 0xFFFFFFFF, "center");
    missTxt.cameras = [ps.camHUD];
    missTxt.scrollFactor.set(0, 0);
    missTxt.alpha = 0.0;
    missTxt.zIndex = 900;
    ps.add(missTxt);
    // Impact splashes shown at step 544 (screen-space overlay over the HUD camera).
    try {
      var spFrames = Paths.getSparrowAtlas("eclipsewg_/impact");
      splashMatt = new FlxSprite(0, 0);
      splashMatt.frames = spFrames;
      splashMatt.animation.addByPrefix("Matt", "Matt Drop Effect  instance ", 12, false);
      splashMatt.animation.addByPrefix("BF", "BF Drop Effect instance ", 12, false);
      splashMatt.scale.set(2.5, 2.5);
      splashMatt.updateHitbox();
      splashMatt.x = (FlxG.initialWidth - splashMatt.width) * 0.5;
      splashMatt.y = (FlxG.initialHeight - splashMatt.height) * 0.5;
      splashMatt.scrollFactor.set(0, 0);
      splashMatt.cameras = [ps.camHUD];
      splashMatt.zIndex = 700;
      splashMatt.visible = false;
      ps.add(splashMatt);
      splashBf = new FlxSprite(0, 0);
      splashBf.frames = spFrames;
      splashBf.animation.addByPrefix("Matt", "Matt Drop Effect  instance ", 12, false);
      splashBf.animation.addByPrefix("BF", "BF Drop Effect instance ", 12, false);
      splashBf.scale.set(2.5, 2.5);
      splashBf.updateHitbox();
      splashBf.x = (FlxG.initialWidth - splashBf.width) * 0.5;
      splashBf.y = (FlxG.initialHeight - splashBf.height) * 0.5;
      splashBf.scrollFactor.set(0, 0);
      splashBf.cameras = [ps.camHUD];
      splashBf.zIndex = 700;
      splashBf.visible = false;
      ps.add(splashBf);
    } catch (e:Dynamic) { }
  }

  function cleanupBoxingWg():Void {
    var ps = PlayState.instance;
    if (whiteBg != null) {
      FlxTween.cancelTweensOf(whiteBg);
      if (ps != null) { try { ps.remove(whiteBg); } catch (e:Dynamic) { } }
      try { whiteBg.destroy(); } catch (e:Dynamic) { }
      whiteBg = null;
    }
    if (missNameTxt != null) {
      FlxTween.cancelTweensOf(missNameTxt);
      if (ps != null) { try { ps.remove(missNameTxt); } catch (e:Dynamic) { } }
      try { missNameTxt.destroy(); } catch (e:Dynamic) { }
      missNameTxt = null;
    }
    if (missTxt != null) {
      FlxTween.cancelTweensOf(missTxt);
      if (ps != null) { try { ps.remove(missTxt); } catch (e:Dynamic) { } }
      try { missTxt.destroy(); } catch (e:Dynamic) { }
      missTxt = null;
    }
    if (splashMatt != null) {
      if (ps != null) { try { ps.remove(splashMatt); } catch (e:Dynamic) { } }
      try { splashMatt.destroy(); } catch (e:Dynamic) { }
      splashMatt = null;
    }
    if (splashBf != null) {
      if (ps != null) { try { ps.remove(splashBf); } catch (e:Dynamic) { } }
      try { splashBf.destroy(); } catch (e:Dynamic) { }
      splashBf = null;
    }
    wgMissCount = 0;
    wgInitialized = false;
    if (ps != null) {
      if (ps.healthBar != null) ps.healthBar.visible = true;
      if (ps.scoreText != null) ps.scoreText.visible = true;
      if (ps.iconP1 != null) ps.iconP1.visible = true;
      if (ps.iconP2 != null) ps.iconP2.visible = true;
    }
  }

  function beginFinalPhaseStage():Void {
    var ps = PlayState.instance;
    if (ps == null || ps.currentStage == null) return;
    var stage = ps.currentStage;
    for (nm in ["spaceE", "sunF", "earthF", "astF"])
    {
      var p = stage.getNamedProp(nm);
      if (p != null) p.alpha = 1.0;
    }
    for (nm in ["space", "wiikz", "bluematt", "moon"])
    {
      var p = stage.getNamedProp(nm);
      if (p != null) p.alpha = 0.001;
    }
    changeCharacter("dad", "wgmatt-final");
    changeCharacter("bf", "wgbf-final");
    // The eclipsewg stage script detects the wgmatt-final swap on its next update and
    // enables the final-phase object motion (showFinalObjects + updateFinalPhase).
    // Replicate the Psych final-phase layout: screenCenter(dad) - (370, 100) with
    // scrollFactor (0, 0.5), and screenCenter(bf) + (0, 350) with scrollFactor (0, 0.3).
    var cam = ps.camGame;
    ps.resetCamera(true, true, true);
    var zoom:Float = cam.zoom;
    if (zoom <= 0.01) zoom = 0.6;
    var followX:Float = ps.cameraFollowPoint.x;
    var followY:Float = ps.cameraFollowPoint.y;
    var stageW:Float = FlxG.initialWidth;
    var stageH:Float = FlxG.initialHeight;
    var scrollX:Float = followX - stageW * 0.5;
    var scrollY:Float = followY - stageH * 0.5;
    var dad = stage.getDad();
    if (dad != null) {
      dad.scrollFactor.set(0, 0.5);
      dad.x = scrollX * 0.0 + (stageW * 0.5) - 370.0 / zoom - dad.width * 0.5;
      dad.y = scrollY * 0.5 + (stageH * 0.5) - 100.0 / zoom - dad.height * 0.5;
    }
    var bf = stage.getBoyfriend();
    if (bf != null) {
      bf.scrollFactor.set(0, 0.3);
      bf.x = (stageW * 0.5) - bf.width * 0.5;
      bf.y = scrollY * 0.3 + (stageH * 0.5) + 350.0 / zoom - bf.height * 0.5;
    }
  }

  function endFlyStage():Void {
    var ps = PlayState.instance;
    if (ps == null || ps.currentStage == null) return;
    var stage = ps.currentStage;
    var spaceE = stage.getNamedProp("spaceE");
    if (spaceE != null) spaceE.alpha = 0.001;
    for (nm in ["space", "wiikz", "bluematt", "moon"])
    {
      var p = stage.getNamedProp(nm);
      if (p != null) p.alpha = 1.0;
    }
    changeCharacter("dad", "wgmatt2");
    changeCharacter("bf", "wgbf");
  }

  function endFly():Void {
    endFlyStage();
  }

  function beginFinalPhase():Void {
    beginFinalPhaseStage();
  }

  override function onNoteMiss(event:NoteScriptEvent):Void {
    super.onNoteMiss(event);
    wgMissCount++;
  }

  function updateBoxingWg(elapsed:Float):Void {
    if (missTxt != null && missTxt.alpha > 0) {
      missTxt.text = Std.string(wgMissCount);
    }
  }

  function stepBoxingWg(step:Int):Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    if (step == 287) {
      doCameraFlash(0.5);
    } else if (step == 2816) {
      doCameraFlash(0.5);
    }
    if (step == 288) {
      if (ps.healthBar != null) ps.healthBar.visible = true;
      if (ps.iconP1 != null) ps.iconP1.visible = true;
      if (ps.iconP2 != null) ps.iconP2.visible = true;
    } else if (step == 512) {
      if (whiteBg != null) FlxTween.tween(whiteBg, {alpha: 1.0}, 1.2, {ease: FlxEase.cubeIn});
    } else if (step == 528) {
      if (whiteBg != null) FlxTween.tween(whiteBg, {alpha: 0.0}, 1.2, {ease: FlxEase.linear});
      if (splashMatt != null) splashMatt.visible = false;
      if (splashBf != null) splashBf.visible = false;
      endFlyStage();
      ps.currentCameraZoom = 0.4;
      var dad0 = ps.currentStage.getDad();
      if (dad0 != null) dad0.visible = false;
      var bf0 = ps.currentStage.getBoyfriend();
      if (bf0 != null) bf0.visible = false;
    } else if (step == 544) {
      var dad1 = ps.currentStage.getDad();
      if (dad1 != null) dad1.visible = true;
      var bf1 = ps.currentStage.getBoyfriend();
      if (bf1 != null) bf1.visible = true;
      if (splashMatt != null) {
        splashMatt.visible = true;
        splashMatt.animation.play("Matt", true);
      }
      if (splashBf != null) {
        splashBf.visible = true;
        splashBf.animation.play("BF", true);
      }
      ps.currentCameraZoom = 0.6;
    } else if (step == 2784) {
      playMidVideo("BMWG_midcutscene", 1, true);
      if (ps.healthBar != null) ps.healthBar.visible = false;
      if (ps.iconP1 != null) ps.iconP1.visible = false;
      if (ps.iconP2 != null) ps.iconP2.visible = false;
    } else if (step == 2816) {
      if (ps.healthBar != null) ps.healthBar.visible = true;
      if (ps.iconP1 != null) ps.iconP1.visible = true;
      if (ps.iconP2 != null) ps.iconP2.visible = true;
      beginFinalPhaseStage();
    } else if (step == 6144) {
      // Port of script.lua curStep == 6144: with zero misses show "Good Job!",
      // otherwise fade in "Misses" + the miss counter.
      if (wgMissCount == 0) {
        if (missNameTxt != null) {
          missNameTxt.text = "Good Job!";
          FlxTween.tween(missNameTxt, {alpha: 1.0}, 2.0, {ease: FlxEase.cubeOut});
        }
      } else {
        if (missNameTxt != null) FlxTween.tween(missNameTxt, {alpha: 1.0}, 2.0, {ease: FlxEase.cubeOut});
        if (missTxt != null) {
          missTxt.text = Std.string(wgMissCount);
          FlxTween.tween(missTxt, {alpha: 1.0}, 2.0, {ease: FlxEase.cubeOut});
        }
      }
    }
  }
"""

BOXING_HUD_EXTRA_HS = r"""
  var hudFadeInit:Bool = false;
  var hudAlphaTween:FlxTween;

  function cleanupBoxingHud():Void {
    var ps = PlayState.instance;
    if (hudAlphaTween != null) {
      hudAlphaTween.cancel();
      hudAlphaTween = null;
    }
    hudFadeInit = false;
    if (ps != null) {
      try {
        if (ps.camHUD != null) ps.camHUD.alpha = 1.0;
      } catch (e:Dynamic) { }
    }
  }

  function updateBoxingHud(step:Int):Void {
    var ps = PlayState.instance;
    if (ps == null) return;
    if (!hudFadeInit) {
      hudFadeInit = true;
      ps.camHUD.alpha = 1;
    }
    var beat:Int = Std.int(step / 4);
    if (beat == 385) {
      ps.camHUD.alpha = 0;
    } else if (beat == 450) {
      if (hudAlphaTween != null) hudAlphaTween.cancel();
      hudAlphaTween = FlxTween.num(0, 1, 1.0, {ease: FlxEase.quadOut}, function(v:Float) { ps.camHUD.alpha = v; });
    }
  }
"""


def generate_stage_scripts():
    out = SCRIPTS / "stages"
    out.mkdir(parents=True, exist_ok=True)
    # arenanew
    write_text(out / "arenanew.hxc", ARENANEW_STAGE_HS)
    write_text(out / "arenawg.hxc", ARENAWG_STAGE_HS)
    ecl_hs = ECLIPSEWG_STAGE_HS.replace("__FINAL_DATA__", json.dumps(FINAL_OBJECT_DATA))
    write_text(out / "eclipsewg.hxc", ecl_hs)
    write_text(out / "night.hxc", NIGHT_STAGE_HS)
    print("[scripts] stage scripts written")


NIGHT_STAGE_HS = r"""// Night stage (Split EX).
import flixel.FlxSprite;
import funkin.Paths;
import funkin.modding.events.HitNoteScriptEvent;
import funkin.modding.events.ScriptEvent;
import funkin.modding.events.SongRetryEvent;
import funkin.modding.events.UpdateScriptEvent;
import funkin.play.PlayState;
import funkin.play.stage.Stage;
import funkin.play.stage.StageProp;

class NightStage extends Stage
{
  var fallSprite:FlxSprite = null;

  public function new()
  {
    super("night");
  }

  function cleanupFallSprite():Void
  {
    if (fallSprite != null)
    {
      try { remove(fallSprite); } catch (e:Dynamic) { }
      try { fallSprite.destroy(); } catch (e:Dynamic) { }
      fallSprite = null;
    }
    var dadRestore = getDad();
    if (dadRestore != null) dadRestore.alpha = 1.0;
  }

  override function buildStage():Void
  {
    fallSprite = null;
    super.buildStage();
    // Split EX only ships in its EX form, so the small animated bobsip prop
    // (hidden in Kade's EX difficulty) is always excluded.
    var bobsip = getNamedProp("bobsip");
    if (bobsip != null)
    {
      bobsip.visible = false;
      bobsip.alpha = 0;
    }
  }

  override function onSongRetry(event:SongRetryEvent):Void
  {
    super.onSongRetry(event);
    cleanupFallSprite();
  }

  override function onDestroy(event:ScriptEvent):Void
  {
    cleanupFallSprite();
    super.onDestroy(event);
  }

  override function onUpdate(event:UpdateScriptEvent):Void
  {
    super.onUpdate(event);
    var dad = getDad();
    if (dad == null) return;
    // Kade Split EX: PC idles whenever Amorex is idling.
    if (dad.getCurrentAnimation() == "idle")
    {
      var pc = getNamedProp("pc");
      if (pc != null && pc.animation != null)
      {
        pc.animation.play("idle");
      }
    }
  }

  override function onNoteHit(event:HitNoteScriptEvent):Void
  {
    super.onNoteHit(event);
    if (event.eventCanceled || event.note == null || event.note.noteData == null) return;
    if (event.note.noteData.getMustHitNote()) return;
    var dad = getDad();
    if (dad == null) return;
    if (event.note.kind == "drop")
    {
      dad.holdTimer = 0;
      dad.playAnimation("drop", true);
      // Kade Split EX: the final drop hides Amorex and plays the full
      // falling-off-the-chair ending sprite in his place.
      if (fallSprite == null)
      {
        fallSprite = new FlxSprite(dad.x - 100.0, dad.y - 100.0);
        fallSprite.antialiasing = true;
        fallSprite.frames = Paths.getSparrowAtlas("night/amor_falling_lol");
        fallSprite.animation.addByPrefix("fall", "amor_falling_lol instance 1", 24, false);
        fallSprite.animation.play("fall");
        fallSprite.zIndex = 350;
        dad.alpha = 0;
        add(fallSprite);
        refresh();
      }
      return;
    }
    var pc = getNamedProp("pc");
    if (pc != null && pc.animation != null)
    {
      var dir:Int = event.note.noteData.getDirection();
      var anim:String = "singLEFT";
      if (dir == 1) anim = "singDOWN";
      else if (dir == 2) anim = "singUP";
      else if (dir == 3) anim = "singRIGHT";
      pc.animation.play(anim, true);
    }
  }
}
"""


ARENANEW_STAGE_HS = r"""// Crowd bop behavior for arenanew
import funkin.modding.events.SongTimeScriptEvent;
import funkin.play.PlayState;
import funkin.play.stage.Stage;
import funkin.play.stage.StageProp;

class ArenaNewStage extends Stage
{
  public function new()
  {
    super("arenanew");
  }

  override function onBeatHit(event:SongTimeScriptEvent):Void
  {
    super.onBeatHit(event);
    if (event.beat % 2 == 0)
    {
      playCrowds();
    }
  }

  function playCrowds():Void
  {
    for (i in 1...7)
    {
      var p = getNamedProp("crowd" + i);
      if (p != null && p.animation != null)
      {
        p.animation.play("crowd " + i, true);
      }
    }
  }
}
"""

ARENAWG_STAGE_HS = r"""// Particle + background behavior for arenawg
import flixel.FlxSprite;
import flixel.tweens.FlxEase;
import flixel.tweens.FlxTween;
import funkin.Paths;
import funkin.modding.events.SongRetryEvent;
import funkin.modding.events.SongTimeScriptEvent;
import funkin.modding.events.UpdateScriptEvent;
import funkin.play.PlayState;
import funkin.play.stage.Stage;
import funkin.play.stage.StageProp;
import openfl.utils.Assets;

class ArenaWgStage extends Stage
{
  var particles:Array<FlxSprite> = [];
  var counter:Int = 300;
  var lifetime:Float = 3.0;
  var updateTime:Float = 0.01;
  var time:Float = 0.0;
  var currentParticle:Int = 0;
  var rng:Dynamic = null;

  public function new()
  {
    super("arenawg");
  }

  override function buildStage():Void
  {
    particles = [];
    counter = 300;
    lifetime = 3.0;
    updateTime = 0.01;
    time = 0.0;
    currentParticle = 0;
    rng = null;
    super.buildStage();
    var ps = PlayState.instance;
    // center moon horizontally (source: screenCenter('moon', 'x'))
    var moon = getNamedProp("moon");
    if (moon != null)
    {
      moon.x = (1280 - moon.width) / 2.0;
    }
    // particles (the original uses 300 tiny bouncing black rectangles)
    if (ps != null && ps.songName == "Target Practice WG")
    {
      for (i in 0...counter)
      {
        var s = new FlxSprite(-3000, -3000);
        s.loadGraphic(Paths.image("near"));
        s.color = 0xFF000000;
        s.visible = false;
        s.zIndex = 30;
        addProp(s, "p" + i);
        particles.push(s);
      }
      refresh();
    }
  }

  override function onSongRetry(event:SongRetryEvent):Void
  {
    super.onSongRetry(event);
    time = 0.0;
    currentParticle = 0;
    for (s in particles)
    {
      if (s != null)
      {
        FlxTween.cancelTweensOf(s.scale);
        s.visible = false;
        s.x = -3000;
        s.y = -3000;
        s.scale.set(1.0, 1.0);
        s.updateHitbox();
        s.velocity.set(0, 0);
        s.acceleration.set(0, 0);
      }
    }
  }

  override function onUpdate(event:UpdateScriptEvent):Void
  {
    super.onUpdate(event);
    if (particles.length == 0) return;
    time += event.elapsed;
    if (time > updateTime)
    {
      time -= updateTime;
      currentParticle++;
      if (currentParticle >= counter) currentParticle = 0;
      var s = particles[currentParticle];
      if (s == null) return;
      var r1:Int = Math.floor(Math.random() * 901) + 100;
      var r2:Int = Math.floor(Math.random() * 401) + 600;
      var r3:Int = Math.floor(Math.random() * 2301) - 700;
      s.visible = true;
      s.setScale(r1 / 100.0);
      s.updateHitbox();
      s.y = r2;
      s.x = r3;
      s.velocity.y = -300.0 - r1 / 4.0;
      s.acceleration.y = 120.0;
      s.scrollFactor.set(0.3 + r1 / 1500.0, 1.0);
      FlxTween.tween(s.scale, {x: 0.0, y: 0.0}, lifetime, {ease: FlxEase.bounceOut});
    }
  }
}
"""

ECLIPSEWG_STAGE_HS = r"""// Eclipse WG stage: dynamic particles, perspective characters and final phase.
import flixel.FlxSprite;
import flixel.addons.display.FlxRuntimeShader;
import flixel.tweens.FlxEase;
import flixel.tweens.FlxTween;
import openfl.utils.Assets;
import funkin.Paths;
import funkin.Conductor;
import funkin.modding.events.SongRetryEvent;
import funkin.modding.events.SongTimeScriptEvent;
import funkin.modding.events.UpdateScriptEvent;
import funkin.play.PlayState;
import funkin.play.character.BaseCharacter;
import funkin.play.stage.Stage;
import funkin.play.stage.StageProp;

class EclipseWgStage extends Stage
{
  var flying:Bool = true;
  var finalPhase:Bool = false;
  var iTime:Float = 0.0;
  var sinVal:Float = 0.0;
  var finalTime:Float = 0.0;
  var finalObjs:Array<Dynamic> = [];
  var baseProps:Array<Dynamic> = [];
  var perspShader:FlxRuntimeShader;

  public function new()
  {
    super("eclipsewg");
  }

  var finalData:Array<Dynamic> = __FINAL_DATA__;

  override function buildStage():Void
  {
    flying = true;
    finalPhase = false;
    iTime = 0.0;
    sinVal = 0.0;
    finalTime = 0.0;
    finalObjs = [];
    baseProps = [];
    super.buildStage();
    var captureNames:Array<String> = ["spaceE", "space", "wiikz", "bluematt", "moon", "sunF", "earthF", "astF"];
    for (d in finalData) captureNames.push(d[0]);
    for (nm in captureNames)
    {
      var p = getNamedProp(nm);
      if (p != null)
      {
        baseProps.push([p, p.alpha, p.x, p.y, p.visible, p.scrollFactor.x, p.scrollFactor.y, p.scale.x, p.scale.y]);
      }
    }
    // Collect the final-phase objects (they start at alpha 0.001 and are revealed at step 2816).
    for (d in finalData)
    {
      var p = getNamedProp(d[0]);
      if (p != null) finalObjs.push(p);
    }
  }

  function resetEclipseWgState():Void
  {
    flying = true;
    finalPhase = false;
    iTime = 0.0;
    sinVal = 0.0;
    finalTime = 0.0;
    for (bp in baseProps)
    {
      var p:FlxSprite = cast(bp[0], FlxSprite);
      if (p != null)
      {
        p.alpha = bp[1];
        p.x = bp[2];
        p.y = bp[3];
        p.visible = bp[4];
        p.scrollFactor.set(bp[5], bp[6]);
        p.scale.set(bp[7], bp[8]);
      }
    }
  }

  override function onSongRetry(event:SongRetryEvent):Void
  {
    super.onSongRetry(event);
    resetEclipseWgState();
  }

  override function onUpdate(event:UpdateScriptEvent):Void
  {
    super.onUpdate(event);
    iTime += event.elapsed;
    sinVal += event.elapsed * 1.5;
    var ps = PlayState.instance;
    if (ps == null) return;
    var wiikz = getNamedProp("wiikz");
    if (wiikz != null) wiikz.y += Math.cos(sinVal) * -0.3;
    var bluematt = getNamedProp("bluematt");
    if (bluematt != null)
    {
      bluematt.x += Math.sin(sinVal) * 0.1;
      bluematt.y += Math.cos(sinVal) * 0.5;
    }
    // Fallback trigger: the song script swaps dad to wgmatt-final when the final phase starts.
    if (!finalPhase)
    {
      var curDad = ps.currentStage != null ? ps.currentStage.getDad() : null;
      if (curDad != null && curDad.characterId == "wgmatt-final")
      {
        beginFinalPhase();
      }
    }
    if (finalPhase)
    {
      updateFinalPhase(event.elapsed);
    }
  }

  function endFly():Void
  {
    flying = false;
    var ps = PlayState.instance;
    var spaceE = getNamedProp("spaceE");
    if (spaceE != null) spaceE.alpha = 0.001;
    for (nm in ["space", "wiikz", "bluematt", "moon"])
    {
      var p = getNamedProp(nm);
      if (p != null) p.alpha = 1.0;
    }
  }

  function showFinalObjects():Void
  {
    for (p in finalObjs) p.alpha = 1.0;
  }

  function beginFinalPhase():Void
  {
    finalPhase = true;
    var ps = PlayState.instance;
    for (nm in ["spaceE", "sunF", "earthF", "astF"])
    {
      var p = getNamedProp(nm);
      if (p != null) p.alpha = 1.0;
    }
    for (nm in ["space", "wiikz", "bluematt", "moon"])
    {
      var p = getNamedProp(nm);
      if (p != null) p.alpha = 0.001;
    }
    for (p in finalObjs) p.alpha = 1.0;
  }

  function updateFinalPhase(elapsed:Float):Void
  {
    // Faithful port of eclipsewg.lua updateFinalPhase():
    //   time += elapsed * 1800; wrap at 2560 * objectGroups;
    //   pos = obj.x - 100 + 2560 * obj.group - time, wrapped below -2560 * (objectGroups - 1);
    //   y = obj.y - 100 + sin(songPos + i) * 20.
    finalTime += elapsed * 1800.0;
    var total:Float = 2560.0 * 8.0;
    if (finalTime > total) finalTime -= total;
    var songPos:Float = Conductor.instance.songPosition * 0.001;
    var idx:Int = 0;
    for (d in finalData)
    {
      idx++;
      var p = getNamedProp(d[0]);
      if (p == null) continue;
      var grp:Float = d[1];
      var bx:Float = d[2];
      var by:Float = d[3];
      var pos:Float = bx - 100.0 + 2560.0 * grp - finalTime;
      if (pos < -2560.0 * 7.0) pos += total;
      p.x = pos;
      p.y = by - 100.0 + Math.sin(songPos + idx) * 20.0;
    }
  }
}
"""


def clean_mod_dir(root):
    """Delete old mod files; tolerate directories still held open by an external process."""
    if not root.exists():
        return
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for fn in filenames:
            try:
                os.unlink(os.path.join(dirpath, fn))
            except OSError as e:
                print("  WARN could not remove file", os.path.join(dirpath, fn), e)
        for dn in dirnames:
            try:
                os.rmdir(os.path.join(dirpath, dn))
            except OSError:
                pass


def main():
    clean_mod_dir(MOD)
    PRE.mkdir(parents=True, exist_ok=True)
    write_json(MOD / "_polymod_meta.json", OrderedDict([
        ("title", "VS Matt 4K (v-slice port)"),
        ("description", "Port of Wii Funkin' VS Matt 4K: Ruckus, Target Practice, Sporting, Boxing Match and White Gloves."),
        ("contributors", []),
        ("api_version", "0.8.6"),
        ("mod_version", "1.0.0"),
        ("license", "MIT"),
    ]))
    build_songs()
    copy_videos()
    char_info = convert_characters()
    build_split_ex_notestyles()
    build_stages(char_info)
    build_levels()
    shader_meta = prepare_shaders()
    # custom note kind used by boxing-match-wg
    write_text(SCRIPTS / "notekinds" / "noanim.hxc", """import funkin.play.notes.notekind.NoteKind;

class NoAnimationNoteKind extends NoteKind
{
  public function new()
  {
    super("no-animation", "No Animation (VS Matt)", null, null, true, "");
  }
}
""")
    # Split EX hidden drop note (Kade: invisible, no sing anim, no receptor confirm)
    write_text(SCRIPTS / "notekinds" / "drop.hxc", """import funkin.play.notes.notekind.NoteKind;
import funkin.modding.events.NoteScriptEvent;
import funkin.modding.events.HitNoteScriptEvent;

class SplitDropNoteKind extends NoteKind
{
  public function new()
  {
    super("drop", "Split EX Drop", null, null, true, "", true);
  }

  override function onNoteIncoming(event:NoteScriptEvent):Void
  {
    super.onNoteIncoming(event);
    if (event.note != null) event.note.visible = false;
  }

  override function onNoteHit(event:HitNoteScriptEvent):Void
  {
    super.onNoteHit(event);
    if (event.note != null) event.note.visible = false;
  }
}
""")
    generate_song_scripts(shader_meta)
    generate_stage_scripts()
    print("Done ->", MOD)


if __name__ == "__main__":
    main()
