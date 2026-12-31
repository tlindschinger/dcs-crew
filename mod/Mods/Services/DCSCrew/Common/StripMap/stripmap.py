#!/usr/bin/env python3
"""
stripmap.py - DCSCrew strip-map builder (v0.9)

DCSCrew v1.24: minute marks along the track on the window maps and the kneeboard
pages - a small tick across the track every minute, a bigger tick labelled with the
minutes ("5", "10", ...) every 5 minutes. Route map: counted from the first waypoint
at the planned leg speeds (the CUM times); divert map: from the origin at the speed
of its header time.

DCSCrew v1.25: a small minute number beside each 1-minute tick too (kneeboard_core
draw_minute_marks), on the 5-minute labels' side, clear of the waypoint labels.

DCSCrew v1.36 (VERSION unchanged): scoring the tile files no longer reads every file's whole tiles
table (v1.34's SELECT DISTINCT zoom_level - a suspect for Toni's builds that never finished, with
a OneDrive folder of big files): one indexed lookup per zoom level, at most SCORE_ZOOM_BUDGET_S per
file (too slow = metadata maxzoom). ASSUMED (not tested on Toni's files): that this was the hang.

DCSCrew v1.34 (VERSION unchanged): the zoom comes from the levels that really have tiles (Toni's
SYRIA_ESRI_LVL12: tiles to 12, all grey for a very short leg). coverage() scores and checks
at the real deepest level; status.txt gets a zoom= line (per leg: zoom chosen, real and
metadata ranges, tiles found / missing), logged by the hook. ASSUMED: not tested in DCS.

v0.42 (DCSCrew v1.23): each route leg's header line ends with the planned time
from the route start to the end of that leg, "<t> CUM" (sum of the legs' own
times at their own planned speeds; m:ss, h:mm:ss from 60 minutes); not on the
divert map. A header too long for the strip width gets a smaller font, down to
12 px, then wraps onto two lines (before the CUM part, 11 px at least). The status leg= lines
get an 11th field, the cumulative minutes. The leg time is h:mm:ss from 60
minutes too, and the kneeboard pages' LEG TIME / CUMULATIVE use the same format
and the same times as the strip header.

v0.41 (DCSCrew v1.21): a --mbtiles-force file outside the map folders (Options >
Browse... / path box) is scored and listed in the maps index too.

v0.40 (DCSCrew v1.20): --mbtiles-force <file> uses that tile file whatever its
coverage (the strip map Options panel's choice, saved per map); the status says
"tilesforced=1" and the message names the file. --maps-index <file> writes the
list of every candidate .mbtiles with its bounds and how much of the route it
covers (the hook can't read sqlite, so its Options panel reads this file);
--index-only writes just that index (no maps, no Pillow needed).

Started by the DCSCrew hook while you fly. Reads the route the
Navigator sends (route.csv, same columns as waypoint_export.csv plus Name,
Speed_kts and Alt_m) and draws one track-up map per leg with Toni's
kneeboard_core classes:

  <out>/win_leg<N>_b<BUILD>.png   420x560 track-up map for the DCSCrew map window
  <out>/status.txt                build result, read by the hook (written last)
  <kneeboard>/<prefix>_leg<N>.png optional full 1200x1600 kneeboard pages
                                  (DCS shows them after the next respawn)

  --kind divert (v0.30): one-leg diversion map from the fix (your position
  when you asked, named "FIX hh:mm") to the active target:
  <out>/win_div_b<BUILD>.png - no kneeboard page (DCS reads the kneeboard
  only when you spawn).

Each build gets new file names (b<BUILD>) because DCS keeps pictures it has
already loaded; older builds are deleted.

Can also be run by hand:
  py stripmap.py --csv route.csv --out . --build 1 [--theatre Caucasus]
                 [--mbtiles caucasus.mbtiles] [--mbtiles-dir E:\\Maps]
The tile file is chosen per route: every .mbtiles in the --mbtiles-dir folders
(and --mbtiles) is checked for how many waypoints it covers (its 'bounds', or
tiles under the waypoints); ties go to the given --mbtiles, then a file name
that matches the map (caucasus, syria, channel, ...), then the deepest zoom.
Needs Pillow:  py -m pip install pillow  (or run Install Python for DCSCrew.bat;
DCSCrew 1.23 also comes with its own Python 3.12 + Pillow in Mods\\Services\\DCSCrew\\Python)
"""

import argparse
import csv
import glob
import math
import os
import re
import sys
import time
import traceback

VERSION = "0.42"
HERE = os.path.dirname(os.path.abspath(__file__))


def write_status(out_dir, lines):
    """status.txt is replaced in one step so the hook never reads half a file."""
    path = os.path.join(out_dir, "status.txt")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path)


def clean(text):
    return re.sub(r"[|\r\n]", " ", str(text)).strip()


def load_route(csv_path):
    wps = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                wps.append({
                    "group": row["GroupName"].strip(),
                    "number": int(row["WaypointNumber"]),
                    "x": float(row["DCS_X"]),
                    "z": float(row["DCS_Z"]),
                    "lat": float(row["Latitude"]),
                    "lon": float(row["Longitude"]),
                    "name": (row.get("Name") or "").strip(),
                    "speed": float(row.get("Speed_kts") or 0),
                    "alt": float(row.get("Alt_m") or 0),
                    "var": float(row["MagVar"]) if row.get("MagVar") not in (None, "") else None,
                })
            except (ValueError, KeyError):
                continue
    wps.sort(key=lambda w: w["number"])
    return wps


def wp_label(wp, kind="route"):
    if kind == "divert":                       # "FIX 14:32" / destination name, no WP number
        return wp["name"] or f"WP{wp['number']}"
    return f"WP{wp['number']}" + (f" {wp['name']}" if wp["name"] else "")


def get_font(size):
    from PIL import ImageFont
    for name in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


def fmt_time(secs):
    """m:ss up to 59:59, h:mm:ss from 60 minutes (v0.42, CUM)."""
    secs = max(0, int(round(secs)))
    h, rest = divmod(secs, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fit_header(draw, info, width, size):
    """(font, lines, strip height) for the leg line (v0.42): one line, the font shrinking
    from size down to 12 px; else two lines split before the CUM part (the last double
    space), font size .. 11 px; else (very narrow) the parts between double spaces packed
    onto as few lines as fit at 11 px."""
    room = width - 12
    fits = lambda f, lines: all(draw.textlength(t, font=f) <= room for t in lines)
    height = lambda lines: 30 if len(lines) == 1 else 13 + 17 * len(lines)
    for sz in range(size, 11, -1):
        f = get_font(sz)
        if fits(f, [info]):
            return f, [info], 30
    cut = info.rfind("  ")
    if cut > 0:
        two = [info[:cut], info[cut + 2:]]
        for sz in range(size, 10, -1):
            f = get_font(sz)
            if fits(f, two):
                return f, two, height(two)
    f, lines = get_font(11), []
    for part in info.split("  "):
        if lines and fits(f, [lines[-1] + "  " + part]):
            lines[-1] += "  " + part
        else:
            lines.append(part)
    return f, lines, height(lines)


def window_map(leg_map, track, info, labels, width, height, var=0.0, marks=None, pts=None, turn=None):
    """Leg map fitted into width x height (portrait), track up, with a leg
    line at the top, bigger waypoint markers and a compass rose.
    marks=(t0, t1) (v1.24): minute marks, elapsed seconds at the leg's start and end;
    pts = the waypoints' pixels in leg_map (kneeboard_core's last_leg_px; None = 1/12 layout)."""
    from PIL import Image, ImageDraw
    hfont, hlines, top = fit_header(ImageDraw.Draw(Image.new("RGB", (1, 1))), info, width, max(13, width // 28))
    area_h = height - top
    scale = min(width / leg_map.width, area_h / leg_map.height)
    w, h = max(1, int(leg_map.width * scale)), max(1, int(leg_map.height * scale))
    leg_map = leg_map.resize((w, h), Image.Resampling.LANCZOS)
    img = Image.new("RGB", (width, height), "lightblue")
    ox, oy = (width - w) // 2, top + (area_h - h) // 2
    img.paste(leg_map, (ox, oy))
    draw = ImageDraw.Draw(img, "RGBA")

    # kneeboard_core puts the track on the centre line with the start 1/12
    # of the map height from the bottom and the destination 1/12 from the top
    small = get_font(max(12, width // 34))
    wp_boxes = []                                   # v1.25: the minute numbers keep clear of these
    for (fy, text, colour) in ((11 / 12, labels[0], "darkgreen"), (1 / 12, labels[1], "darkred")):
        x, y = ox + w / 2, oy + h * fy
        draw.ellipse([x - 9, y - 9, x + 9, y + 9], outline=colour, width=4)
        tw = draw.textlength(text, font=small)
        tx = x + 14 if x + 14 + tw < width - 4 else x - 14 - tw
        if colour == "darkred" and turn is not None and 0 < turn < 180 and x - 14 - tw > 4:
            tx = x - 14 - tw                        # v1.46: the turn arrow goes right - label on the left
        draw.rectangle([tx - 3, y - 10, tx + tw + 3, y + 10], fill=(255, 255, 255, 190))
        draw.text((tx, y), text, fill=colour, font=small, anchor="lm")
        wp_boxes.append((tx - 3, y - 10, tx + tw + 3, y + 10))

    if marks:                                       # v1.24: minute marks along the track
        from kneeboard_core import draw_minute_marks
        if pts:
            p1 = (ox + pts[0][0] * scale, oy + pts[0][1] * scale)
            p2 = (ox + pts[1][0] * scale, oy + pts[1][1] * scale)
        else:
            p1, p2 = (ox + w / 2, oy + h * 11 / 12), (ox + w / 2, oy + h / 12)
        draw_minute_marks(draw, marks[0], marks[1], p1, p2, size=1.0, font=get_font(max(11, width // 38)),
                          small_font=get_font(max(9, width // 46)), avoid=wp_boxes, end_r=12)  # v1.25

    if turn is not None:                            # v1.46: the turn arrow from the end waypoint
        from kneeboard_core import draw_turn_arrow, TURN_ARROW_PX
        pe = (ox + pts[1][0] * scale, oy + pts[1][1] * scale) if pts else (ox + w / 2, oy + h / 12)
        draw_turn_arrow(draw, pe, turn, TURN_ARROW_PX * width / 420.0, max(2.0, 6 * scale), start_r=9,
                        box=(ox, max(oy, top), ox + w, oy + h))

    # compass rose (track up), like the kneeboard page
    cx, cy = width / 2, top + area_h / 2
    r = min(width, area_h) / 2 - 12
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        x1, y1 = cx + r * math.sin(rad), cy - r * math.cos(rad)
        x2, y2 = cx + (r - 14) * math.sin(rad), cy - (r - 14) * math.cos(rad)
        draw.line([x2, y2, x1, y1], fill="black", width=3)
        if angle in (90, 270):
            lx, ly = cx + (r - 34) * math.sin(rad), cy
            text = f"{int(round(track - var + angle)) % 360:03d}"   # magnetic when var is known
            tw = draw.textlength(text, font=small)
            draw.rectangle([lx - tw / 2 - 3, ly - 9, lx + tw / 2 + 3, ly + 9], fill=(255, 255, 255, 170))
            draw.text((lx, ly), text, fill="black", font=small, anchor="mm")

    draw.rectangle([0, 0, width, top], fill=(255, 255, 255, 235))
    for k, t in enumerate(hlines):                  # leg line strip (one or two lines)
        draw.text((width // 2, (top / len(hlines)) * (k + 0.5)), t, fill="black", font=hfont, anchor="mm")
    draw.rectangle([0, 0, width - 1, height - 1], outline="black", width=2)
    return img


# DCS map names (env.mission.theatre) and words that may appear in .mbtiles file names
THEATRE_WORDS = {
    "caucasus": ["caucasus", "blacksea", "georgia"],
    "nevada": ["nevada", "nttr", "vegas"],
    "normandy": ["normandy"],
    "persiangulf": ["persiangulf", "persian", "gulf", "hormuz"],
    "thechannel": ["thechannel", "channel"],
    "syria": ["syria"],
    "marianaislands": ["marianaislands", "marianas", "mariana", "guam"],
    "marianaislandswwii": ["marianaislandswwii", "marianaislands", "marianas", "mariana", "guam"],
    "falklands": ["falklands", "southatlantic", "falkland"],
    "sinaimap": ["sinaimap", "sinai"],
    "kola": ["kola"],
    "afghanistan": ["afghanistan", "afghan"],
    "iraq": ["iraq"],
    "germanycw": ["germanycw", "germany"],
}


def norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def name_score(path, theatre):
    """How well the file name matches the map: length of the longest word found (0 = no match)."""
    if not theatre:
        return 0
    words = THEATRE_WORDS.get(norm(theatre), [norm(theatre)])
    base = norm(os.path.splitext(os.path.basename(path))[0])
    return max((len(w) for w in words if w and w in base), default=0)


SCORE_BUDGET_S = 1.0     # v1.36: time for all tile lookups of one file while choosing the file


class Slow(Exception):
    """v1.36: a file's lookups took longer than their time budget"""


class Budget:
    """v1.36: a time limit for the queries on one connection: sqlite stops a query past the
    deadline (progress handler); check() between queries. ASSUMED: one slow disk read (a OneDrive
    file not on the PC yet) can't be cut short - the build process's own time limit covers that."""
    def __init__(self, conn, secs):
        self.conn, self.deadline, self.hit = conn, time.time() + secs, False
        try:
            conn.set_progress_handler(self._tick, 1000)
        except Exception:
            pass

    def _tick(self):
        if time.time() > self.deadline:
            self.hit = True
            return 1
        return 0

    def check(self):
        if self.hit or time.time() > self.deadline:
            self.hit = True
            raise Slow()

    def close(self):
        try:
            self.conn.set_progress_handler(None, 0)
        except Exception:
            pass


def tile_index(conn):
    """v1.36: True when the tiles (or, for a tiles view, the map) table has the usual index on
    (zoom_level, tile_column, tile_row) - every lookup here then reads a few pages, whatever the
    file's size. Without it each lookup reads the whole table."""
    for table in ("tiles", "map"):
        try:
            for row in conn.execute(f"PRAGMA index_list({table})").fetchall():
                cols = [r[2] for r in conn.execute(f"PRAGMA index_info('{row[1]}')").fetchall()]
                if cols[:1] == ["zoom_level"] and "tile_column" in cols and "tile_row" in cols:
                    return True
        except Exception:
            pass
    return False


def zoom_levels(conn, budget, top=24):
    """v1.36: sorted zoom levels with tiles, one lookup per level (0..top, LIMIT 1 - no DISTINCT
    or COUNT over the table); raises Slow past the budget"""
    cur, found = conn.cursor(), []
    for z in range(top + 1):
        budget.check()
        try:
            cur.execute("SELECT 1 FROM tiles WHERE zoom_level=? LIMIT 1", (z,))
            row = cur.fetchone()
        except Exception:
            if budget.hit:
                raise Slow()
            return []
        if row is not None:
            found.append(z)
    return found


def other_theatre(path, theatre):
    """v1.36: the theatre a file is named for when that is another one (e.g. a Syria file on an
    Afghanistan route), else None"""
    if not theatre or name_score(path, theatre) > 0:
        return None
    base = norm(os.path.splitext(os.path.basename(path))[0])
    here = norm(theatre)
    for th, words in THEATRE_WORDS.items():
        if th != here and any(w and w in base for w in words):
            return th
    return None


def coverage(path, wps, info=None, theatre="", budget_s=None):
    """Share of the waypoints inside the tile file (0..1), from the 'bounds' metadata or,
    without it, from whether a tile exists under each waypoint. Also returns max zoom.
    None = can't tell. info (a dict) gets the bounds text if the file has them (v0.40).
    v1.36: only the small metadata table is read first; no tile lookups for a file whose bounds
    miss the route or (no bounds) that is named for another theatre; every lookup is one indexed
    LIMIT 1 query; all of them within SCORE_BUDGET_S - past that the file is skipped
    (info["slow"], coverage 0). info["indexed"] says whether the tiles index is there."""
    import sqlite3
    info = {} if info is None else info
    info.setdefault("bounds", ""); info.setdefault("name", "")
    try:
        conn = sqlite3.connect("file:" + path + "?mode=ro", uri=True)
    except Exception:
        return None, 0
    budget = Budget(conn, SCORE_BUDGET_S if budget_s is None else budget_s)
    try:
        cur = conn.cursor()
        meta = {}
        try:
            cur.execute("SELECT name, value FROM metadata")
            meta = {str(k).lower(): v for k, v in cur.fetchall()}
        except Exception:
            pass
        try:
            metaz = int(float(meta["maxzoom"]))
        except Exception:
            metaz = None
        b = meta.get("bounds")
        info["bounds"] = str(b) if b else ""
        info["name"] = str(meta.get("name") or "")
        cov_b = None
        if b and wps:
            try:
                w, so, e, n = [float(v) for v in str(b).split(",")]
                cov_b = sum(1 for p in wps if w <= p["lon"] <= e and so <= p["lat"] <= n) / len(wps)
            except ValueError:
                cov_b = None
        if cov_b == 0:                             # v1.36: not on the route - no tile lookups at all
            return 0.0, metaz or 0
        th = other_theatre(path, theatre) if cov_b is None else None
        if th:
            info["skipped"] = f"named for {th}"
            return 0.0, metaz or 0
        info["indexed"] = tile_index(conn)
        # v1.34: the deepest zoom that really has tiles (metadata maxzoom only for a file without
        # tiles) - a file saying maxzoom 16 with tiles to 12 is scored and checked at 12
        levels = zoom_levels(conn, budget)
        if levels:
            inside = [z for z in levels if metaz is None or z <= metaz]
            maxz = (inside or levels)[-1]
        else:
            maxz = metaz or 0
        if not wps:
            return None, maxz
        if cov_b is not None:
            return cov_b, maxz
        found = 0
        for p in wps:
            budget.check()
            nz = 2 ** maxz
            x = int((p["lon"] + 180.0) / 360.0 * nz)
            lat = math.radians(p["lat"])
            y = int((1.0 - math.log(math.tan(lat) + 1 / math.cos(lat)) / math.pi) / 2.0 * nz)
            try:
                cur.execute("SELECT 1 FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=? LIMIT 1",
                            (maxz, x, nz - 1 - y))
            except Exception:
                if budget.hit:
                    raise Slow()
                raise
            found += cur.fetchone() is not None
        return found / len(wps), maxz
    except Slow:
        info["slow"] = True
        return 0.0, metaz or 0
    except Exception:
        return None, 0
    finally:
        budget.close()
        conn.close()


def file_notes(scored):
    """v1.36: log lines for the files skipped (too slow) or without the tiles index"""
    out = []
    for s in scored:
        name = os.path.basename(s["path"])
        if s.get("slow"):
            out.append(f"file {name} too slow - skipped" + ("" if s.get("indexed") else " (no tiles index)"))
        elif s.get("indexed") is False:
            out.append(f"file {name} has no index on (zoom_level, tile_column, tile_row) - lookups time-limited")
    return out


def candidates(preferred, folders):
    cands = []
    if preferred and os.path.isfile(preferred):
        cands.append(preferred)
    for d in folders:
        if d and os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                full = os.path.join(d, f)
                if f.lower().endswith(".mbtiles") and full not in cands:
                    cands.append(full)
    return cands


def score_all(preferred, folders, theatre, wps):
    """Every candidate file with its coverage of the route, bounds, zoom and name match."""
    scored = []
    for c in candidates(preferred, folders):
        info = {}
        cov, maxz = coverage(c, wps, info, theatre)
        scored.append({"path": c, "cov": cov, "name": name_score(c, theatre), "zoom": maxz,
                       "preferred": c == preferred, "bounds": info.get("bounds", ""),
                       "slow": info.get("slow", False), "indexed": info.get("indexed")})   # v1.36
    return scored


def choose_mbtiles(preferred, folders, theatre, wps, scored=None):
    """Pick the tile file for this route. Returns (path or None, text for the window)."""
    if scored is None:
        scored = score_all(preferred, folders, theatre, wps)
    cands = [s["path"] for s in scored]
    if not cands:
        return None, "no .mbtiles files found"
    def key(s):
        cov = 0.5 if s["cov"] is None else s["cov"]
        return (cov, s["preferred"], s["name"], s["zoom"])
    best = max(scored, key=key)
    if best["cov"] == 0 or (best["cov"] is None and not best["preferred"] and best["name"] == 0):
        return None, f"none of {len(cands)} .mbtiles files cover this route"
    why = "covers the route" if best["cov"] else ("name matches" if best["name"] else "set in config")
    if best["cov"] is not None and 0 < best["cov"] < 1:
        why = f"covers {best['cov'] * 100:.0f} % of the route"
    return best["path"], f"{os.path.basename(best['path'])} ({why})"


def write_index(path, theatre, wps, scored, used, forced, build_id):
    """maps_index.txt for the hook (v0.40): one line per candidate file,
    file=<path>|<coverage 0..1 or ?>|<bounds w,s,e,n or empty>|<max zoom>|<name match>.
    Replaced in one step, like status.txt."""
    lines = [f"version={VERSION}", f"build={build_id}", f"theatre={clean(theatre)}", f"waypoints={len(wps)}",
             f"used={clean(used or '')}", f"forced={clean(forced or '')}"]
    for s in scored:
        cov = "?" if s["cov"] is None else f"{s['cov']:.3f}"
        lines.append("file=" + "|".join([clean(s["path"]), cov, clean(s["bounds"]), str(s["zoom"]), str(s["name"])]))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path)


def pick_tiles(args, wps):
    """(path or None, note, forced?) - the forced file if it is there, else the automatic choice;
    also writes the maps index when asked."""
    scored = score_all(args.mbtiles, args.mbtiles_dir, args.theatre, wps)
    forced = getattr(args, "mbtiles_force", "") or ""
    if forced and os.path.isfile(forced) and not any(os.path.normcase(os.path.abspath(x["path"])) ==
                                                     os.path.normcase(os.path.abspath(forced)) for x in scored):
        info = {}                                      # v0.41: a file in any folder (Browse / path box)
        cov, maxz = coverage(forced, wps, info, args.theatre)
        scored.append({"path": forced, "cov": cov, "name": name_score(forced, args.theatre), "zoom": maxz, "preferred": False,
                       "bounds": info.get("bounds", ""), "slow": info.get("slow", False), "indexed": info.get("indexed")})
    if forced and os.path.isfile(forced):
        path, note, is_forced = forced, f"{os.path.basename(forced)} (chosen in Options)", True
    else:
        path, note = choose_mbtiles(args.mbtiles, args.mbtiles_dir, args.theatre, wps, scored)
        is_forced = False
        if forced:
            note = f"chosen file {os.path.basename(forced)} not found - automatic: " + note
    # v1.36: for helper_log.txt when the helper started this build (its stderr is read after the
    # build; started by the hook, stderr is the launch-error file and must stay empty)
    if os.environ.get("DCSCREW_HELPER_CHILD") == "1":
        try:
            for line in file_notes(scored):
                sys.stderr.write("stripmap: " + line + "\n")
            sys.stderr.flush()
        except Exception:
            pass
    slow = [os.path.basename(x["path"]) + ("" if x.get("indexed") else " (no tiles index)") for x in scored if x.get("slow")]
    if slow and path is None:
        others = len(scored) - len(slow)
        note = "too slow, skipped: " + ", ".join(slow) + (f" - the {others} other .mbtiles files don't cover this route" if others else "")
    elif slow:
        note += "; too slow, skipped: " + ", ".join(slow)
    if getattr(args, "maps_index", ""):
        try:
            write_index(args.maps_index, args.theatre, wps, scored, path, forced, args.build)
        except OSError:
            pass
    return path, note, is_forced


def build(args):
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    head = [f"build={args.build}", f"version={VERSION}"]
    if getattr(args, "index_only", False):            # v0.40: just the maps index
        wps = load_route(args.csv) if args.csv and os.path.isfile(args.csv) else []
        path, note, forced = pick_tiles(args, wps)
        write_status(out_dir, head + ["state=ok", "kind=index", "message=maps index written",
                                      f"tiles={clean(path or '')}", f"tilesnote={clean(note)}"])
        return 0
    write_status(out_dir, head + ["state=running", "message=building maps"])

    try:
        import PIL  # noqa: F401
    except ImportError:
        write_status(out_dir, head + ["state=error",
                     "message=Pillow not installed - run Install Python for DCSCrew.bat (Saved Games\\DCS\\Mods\\Services\\DCSCrew)"
                     " or in a command prompt: py -m pip install pillow"])
        return 2
    sys.path.insert(0, HERE)
    from kneeboard_core import DCSKneeboardGenerator

    wps = load_route(args.csv)
    if len(wps) < 2:
        write_status(out_dir, head + ["state=error", "message=route has fewer than 2 waypoints"])
        return 3

    relief_note = ""
    clog = []                                          # v1.55: charts.py notes (scales left out) for the tiles note

    def make_charts():
        import charts
        return charts.build_mbtiles(args.charts, args.charts_geo, log=clog.append)

    fallback = getattr(args, "charts_fallback", False) and getattr(args, "charts", "") and getattr(args, "charts_geo", "")
    if fallback:
        pass                                           # v1.55: only when no tile file covers the route (below)
    elif getattr(args, "charts", "") and getattr(args, "charts_geo", ""):   # v1.54: DCS's raster charts (charts.py)
        try:
            args.mbtiles_force = make_charts()
            args.maps_index = ""
            relief_note = "DCS charts (from the map's RasterCharts)"
        except Exception as e:
            relief_note = "DCS charts failed: %s" % e
    elif getattr(args, "relief", ""):                  # v1.53: relief map from DCS's terrain (relief.py)
        try:
            import relief
            args.mbtiles_force = relief.build_mbtiles(args.relief)
            args.maps_index = ""                     # not a file to offer in the tile chooser
            relief_note = "Terrain relief (from DCS)"
        except Exception as e:                       # the tile files as usual
            relief_note = "relief map failed: %s" % e
    mbtiles, tiles_note, forced = pick_tiles(args, wps)
    if fallback and mbtiles is None:                   # v1.55 (Toni, Falklands): Automatic - no tile file covers it
        try:
            args.mbtiles_force = make_charts()
            args.maps_index = ""
            mbtiles, tiles_note, forced = pick_tiles(args, wps)
            relief_note = "DCS charts (no tile file covers the route)"
        except Exception as e:
            relief_note = "DCS charts failed: %s" % e
    left_out = [m for m in clog if "left out" in m]
    if left_out and relief_note.startswith("DCS charts"):
        relief_note += " - " + "; ".join(m.replace("charts: ", "") for m in left_out)
    if relief_note:
        ok_note = relief_note.startswith("Terrain") or relief_note.startswith("DCS charts (")
        tiles_note = relief_note if ok_note else (relief_note + "; " + tiles_note)
    gen = DCSKneeboardGenerator(mbtiles)
    t0 = time.time()
    divert = args.kind == "divert"
    if divert:
        wps = wps[:2]
        args.kneeboard = ""
    lab = lambda w: wp_label(w, args.kind)
    legs, cumulative, cum_secs = [], 0.0, 0
    zooms = []                               # v1.34
    total = len(wps) - 1
    for i in range(total):
        a, b = wps[i], wps[i + 1]
        track = gen.calculate_bearing(a["lat"], a["lon"], b["lat"], b["lon"])
        dist = gen.meters_to_nm(gen.calculate_distance(a["lat"], a["lon"], b["lat"], b["lon"]))
        speed = b["speed"] if b["speed"] >= 50 else args.speed
        minutes = dist / speed * 60 if speed > 0 else 0
        cumulative += minutes
        secs = int(round(minutes * 60))
        cum_secs += secs                     # v0.42: the shown leg times add up to the CUM time
        # magnetic track: variation averaged over the two waypoints (MagVar from the mod)
        if a["var"] is not None and b["var"] is not None:
            var, ref = (a["var"] + b["var"]) / 2, "M"
        else:
            var, ref = 0.0, "T"
        shown = (track - var) % 360
        info = (f"DIVERT  " if divert else f"LEG {i + 1}/{total}  ") + f"{int(round(shown)) % 360:03d}{ref}  {dist:.1f} NM  {fmt_time(secs)} @ {speed:.0f} kt" + (
            "" if divert else f"  {fmt_time(cum_secs)} CUM")
        name = f"win_div_b{args.build}.png" if divert else f"win_leg{i + 1}_b{args.build}.png"
        leg_map = gen.create_leg_map(a, b, track)
        # v1.46: the turn arrow toward the next leg (none on the last leg or a diversion map)
        turn = None if divert or i + 2 >= len(wps) else gen.leg_turn_angle(a, b, wps[i + 2])
        marks = (cum_secs - secs, cum_secs)  # v1.24: minute marks (divert: 0 .. its time; one leg)
        window_map(leg_map, track, info, (lab(a), lab(b)), args.width, args.height, var,
                   marks=marks, pts=getattr(gen, "last_leg_px", None), turn=turn).save(os.path.join(out_dir, name))
        if args.kneeboard:
            os.makedirs(args.kneeboard, exist_ok=True)
            gen.create_leg_map = lambda *_a, _m=leg_map: _m      # same map, drawn once
            # page labels (TRACK, compass) magnetic; the map itself was drawn above
            gen.calculate_bearing = lambda *_a, _t=shown: _t
            try:
                page = gen.create_leg_kneeboard(a, b, i + 1, total, cum_secs / 60, int(round(speed)),
                                                 leg_secs=secs, marks=marks, turn=turn)
            finally:
                del gen.create_leg_map
                del gen.calculate_bearing
            page.save(os.path.join(args.kneeboard, f"{args.prefix}_leg{i + 1}.png"))
        ztext = gen.zoom_text() if hasattr(gen, "zoom_text") else ""
        if ztext:                            # v1.34: zoom chosen / real / metadata / tiles, for dcs.log
            zooms.append(("" if divert else f"leg {i + 1} ") + ztext)
        legs.append("leg=" + "|".join([
            str(i + 1), name, str(a["number"]), clean(lab(a)), str(b["number"]), clean(lab(b)),
            f"{shown:.0f}", f"{dist:.1f}", f"{minutes:.1f}", f"{speed:.0f}"] + ([] if divert else [f"{cum_secs / 60:.1f}"])))
    if gen.map_gen.mbtiles:
        gen.map_gen.mbtiles.close()

    # tidy up: older builds, and kneeboard pages for legs that no longer exist
    for old in glob.glob(os.path.join(out_dir, "win_div_b*.png" if divert else "win_leg*_b*.png")):
        m = re.search(r"_b(\d+)\.png$", old)
        if m and m.group(1) != str(args.build):
            try:
                os.remove(old)
            except OSError:
                pass
    if args.kneeboard:
        for old in glob.glob(os.path.join(args.kneeboard, f"{args.prefix}_leg*.png")):
            m = re.search(r"_leg(\d+)\.png$", old)
            if m and int(m.group(1)) > total:
                try:
                    os.remove(old)
                except OSError:
                    pass

    msg = ("diversion map" if divert else f"{total} legs") + f" in {time.time() - t0:.1f} s" + (
        (", terrain relief from DCS" if relief_note.startswith("Terrain") else
         ", DCS charts" if relief_note.startswith("DCS charts (") else
         f", tiles {os.path.basename(mbtiles)}" + (" (chosen in Options)" if forced else ""))
        if mbtiles else f" (no map tiles: {tiles_note} - grey background)")
    write_status(out_dir, head + ["state=ok", f"kind={args.kind}", "message=" + msg, f"group={clean(wps[0]['group'])}",
                                  f"theatre={clean(args.theatre)}", f"tiles={clean(mbtiles or '')}",
                                  f"tilesforced={1 if forced else 0}",
                                  f"tilesnote={clean(tiles_note)}"]
                 + ([f"zoom={clean('; '.join(zooms))}"] if zooms else []) + legs)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="DCSCrew strip-map builder")
    p.add_argument("--csv", default="")
    p.add_argument("--out", required=True)
    p.add_argument("--build", default="1")
    p.add_argument("--mbtiles", default="", help="preferred tile file (used if it covers the route)")
    p.add_argument("--mbtiles-dir", action="append", default=[], help="folder of .mbtiles files (repeatable)")
    p.add_argument("--mbtiles-force", default="", help="use this tile file whatever it covers (v0.40)")
    p.add_argument("--relief", default="", help="v1.53: terrain samples (relief_*.bin) - draw a relief map from them")
    p.add_argument("--charts", default="", help="v1.54: the map's RasterCharts folder - tiles from DCS's raster charts")
    p.add_argument("--charts-geo", default="", help="v1.54: charts_*.geo from the hook (lat / lon -> DCS metres grid)")
    p.add_argument("--charts-fallback", action="store_true",
                   help="v1.55: use --charts only when no .mbtiles file covers the route (Automatic)")
    p.add_argument("--maps-index", default="", help="write the candidate files with bounds / coverage here (v0.40)")
    p.add_argument("--index-only", action="store_true", help="only write --maps-index (v0.40)")
    p.add_argument("--theatre", default="", help="DCS map name, e.g. Caucasus (helps pick the tile file)")
    p.add_argument("--speed", type=float, default=240, help="kt, for legs without a planned speed")
    p.add_argument("--width", type=int, default=420)
    p.add_argument("--height", type=int, default=560)
    p.add_argument("--kneeboard", default="", help="also write 1200x1600 kneeboard pages here")
    p.add_argument("--prefix", default="StripMap")
    p.add_argument("--kind", default="route", choices=["route", "divert"],
                   help="divert: one-leg map from the fix to the target (v0.30)")
    args = p.parse_args(argv)
    try:
        return build(args)
    except Exception as e:
        try:
            with open(os.path.join(args.out, "stripmap_error.txt"), "w", encoding="utf-8") as f:
                traceback.print_exc(file=f)
            write_status(args.out, [f"build={args.build}", f"version={VERSION}", "state=error",
                                    "message=" + clean(f"{type(e).__name__}: {e}")[:200]])
        except Exception:
            pass
        return 1


# DCSCrew v1.30: started by the hook per build ('start "" /MIN "<pythonw>" stripmap.py ... 2>"<err>"'),
# with Windows Terminal as the default terminal the empty cmd.exe tab can stay open for the build's
# length (the child inherits cmd's handles, as with the helper - Toni's v1.29 log). On Windows, when
# this runs as its own windowless process (pythonw / pyw: no stdout) and is not the detached copy, it
# starts itself again detached (no inherited handles, std handles to NUL) and quits, so cmd and the tab
# close at once; the detached copy builds and writes status.txt as before. The 2> launch-error file is
# cmd's own redirect of start (it says whether Windows could start Python at all) and is unchanged.
# Never when the helper calls main() in its own process, nor from a console (output stays visible).
# ASSUMED (not tested in DCS): as for StripMap helper.pyw v0.33.
DETACHED_ARG = "--detached"
IS_WINDOWS = os.name == "nt"
DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP = 0x00000008, 0x00000200


def detach_needed(argv, stdout=None):
    """windowless start on Windows that is not the detached copy yet"""
    return IS_WINDOWS and stdout is None and DETACHED_ARG not in argv


def relaunch(argv):
    """this file again, detached, + --detached; its pid, or None (then build here)"""
    try:
        import subprocess
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__)] + list(argv) + [DETACHED_ARG],
                             creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return p.pid
    except Exception:
        return None


def close_leftover_cmd(argv=()):
    """DCSCrew v1.37: as the helper (v0.35) - the hook's per-build 'start ... stripmap.py' runs through
    cmd.exe too; end that cmd.exe (exit code 0, the Windows Terminal tab closes) only when DCS.exe started
    it (leftover_cmd.py). Silent: stderr here is the hook's launch-error file, read as a Windows error.
    Returns the outcome; never raises. ASSUMED (not tested in DCS)."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import leftover_cmd
        argv = list(argv)
        out = argv[argv.index("--out") + 1] if "--out" in argv[:-1] else None     # keep_cmd.txt is there
        return leftover_cmd.close_leftover_cmd(work=out)[0]
    except Exception:
        return "failed"


def run(argv=None, stdout="unset"):
    argv = sys.argv[1:] if argv is None else list(argv)
    if stdout == "unset":
        stdout = sys.stdout
    if detach_needed(argv, stdout):
        if IS_WINDOWS:
            try:
                import ctypes
                ctypes.windll.kernel32.FreeConsole()
            except Exception:
                pass
        if relaunch(argv):
            close_leftover_cmd(argv)                   # v1.37
            return 0
    return main([a for a in argv if a != DETACHED_ARG])


if __name__ == "__main__":
    sys.exit(run())
