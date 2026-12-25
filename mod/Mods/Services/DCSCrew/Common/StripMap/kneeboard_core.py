"""
kneeboard_core.py - map classes from Toni's dcs_kneeboard_generator_gui.pyw
(MBTilesReader, MapTileGenerator, DCSKneeboardGenerator), copied unchanged
so the DCSCrew strip-map builder (stripmap.py) can run without the
tkinter window. Needs Pillow:  py -m pip install pillow

DCSCrew v1.23 changes: LEG TIME and CUMULATIVE as m:ss, h:mm:ss from 60 minutes
(fmt_time, same as the strip-map header); create_leg_kneeboard takes the leg
time in seconds (leg_secs) so the page shows what the strip header shows.

DCSCrew v1.24: minute marks along the track (draw_minute_marks): a small tick across
the track every minute, a bigger labelled tick every 5 minutes. create_leg_map keeps
the waypoint pixel positions in the returned map (self.last_leg_px); create_leg_kneeboard
draws the marks when given marks=(t0, t1) (elapsed seconds at the leg's start and end).

DCSCrew v1.25: a small minute number beside every 1-minute tick (1, 2, 3, 4, 6, ...), on
the same side as the 5-minute labels (left of the track, seen track up), just off the tick
end. Ticks and the 5-minute labels are as in v1.24. A small number that would overlap the
track ends (waypoint circles), a 5-minute label, a waypoint label (avoid=) or the number
before it is left out, so short legs get every 2nd / 3rd number; the tick stays.

DCSCrew v1.36 (Toni's v1.35 log: builds never finished, a MemoryError in an older resize): no
query or picture can run away any more -
- the zoom levels are found with one indexed lookup per level (0-24) instead of a scan of the whole
  tiles table, with a time limit (ZOOM_BUDGET_S; stripmap.py's file scoring 1 s); too slow = the
  metadata range ("zoom levels not read (file too slow) - metadata used"). Tile counts per leg
  have COUNT_BUDGET_S; too slow counts as covered.
- a map is at most MAX_MAP_PIXELS (36 MP) besides 8192 px a side: a deeper level that is bigger is
  skipped ("z14 too big" in the zoom line); every new / rotated / scaled picture is checked against
  MAX_IMAGE_PIXELS first (ImageTooBig, a clear message instead of a MemoryError).
- a tile that is not 256 px (512 px "retina" files) is scaled to 256.
ASSUMED (not tested on Toni's files): which of these held his builds up.
DCSCrew v1.34: no more all-grey map for a very short leg (Toni, SYRIA_ESRI_LVL12.mbtiles).
The zoom used to come from the file's metadata (maxzoom; 18 when it had none), so a short
leg was built at a zoom the file has no tiles for. Now:
- MBTilesReader.zooms = the zoom levels that really have tiles (v1.36: a lookup per level,
  cached per file); the metadata min/max zoom is clamped to them (zoom_note says when the
  metadata disagrees). A file without tiles keeps the metadata range (or 0-18).
- create_leg_map takes the deepest real zoom whose tiles cover the leg (a tile at or next to
  each waypoint, and most of the tiles around the leg there); otherwise the next level down,
  and so on (best covered level if none qualifies).
- Overzoom: a short leg at the deepest real zoom is cut out small and scaled up (as before for
  short legs, but cut to what the kneeboard width can show first, so a 60x enlargement stays
  1200 px wide); the track line and waypoint circles are drawn after the scaling, at their
  normal size. last_leg_px (minute marks) follows every crop and scale.
- last_zoom_info / zoom_text(): chosen zoom, real range, metadata range, tiles found/missing;
  stripmap.py writes it to status.txt (zoom=) and the hook logs it with the build line.
ASSUMED (not tested in DCS / with Toni's file): his file has tiles to zoom 12 only.
"""

import math
import sqlite3
import os
import time
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont


def fmt_time(secs):
    """m:ss up to 59:59, h:mm:ss from 60 minutes (DCSCrew v1.23)."""
    secs = max(0, int(round(secs)))
    h, rest = divmod(secs, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def minute_marks(t0, t1, p1, p2, min_gap=4.0):
    """(DCSCrew v1.24) [(x, y, minute, big)] for every whole minute strictly between t0 and
    t1 (elapsed seconds at p1 and p2), placed along p1 -> p2 by time. big = every 5 minutes.
    The 1-minute ticks are left out when they would be closer than min_gap pixels."""
    if t1 - t0 <= 0 or not p1 or not p2:
        return []
    (x1, y1), (x2, y2) = p1, p2
    length = math.hypot(x2 - x1, y2 - y1)
    if length <= 0:
        return []
    px_per_min = length * 60.0 / (t1 - t0)
    out = []
    m = int(t0 // 60) + 1
    while m * 60 < t1:
        big = m % 5 == 0
        if big or px_per_min >= min_gap:
            f = (m * 60 - t0) / (t1 - t0)
            out.append((x1 + (x2 - x1) * f, y1 + (y2 - y1) * f, m, big))
        m += 1
    return out


def mark_font(size, bold=False):
    """(DCSCrew v1.25) a TrueType font for the minute labels on the kneeboard pages (Arial as
    the page's other text, else DejaVu where Arial is missing), else the PIL default."""
    names = ("arial.ttf", "DejaVuSans.ttf")
    if bold:
        names = ("arialbd.ttf", "DejaVuSans-Bold.ttf") + names
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


def _boxes_touch(a, b, gap=1):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


# v1.46 (Toni, 20 Dec): the turn arrow - from the leg's end waypoint toward the next leg, so the pilot sees
# which way the turn goes after the waypoint. About 2 cm on screen whatever the map scale: TURN_ARROW_PX on the
# 420 px window page (shown 1:1; 76 px = 2 cm at 96 dpi), scaled by the page width elsewhere. Dashed stem as wide
# as the track line, filled head, the track's red.
TURN_ARROW_PX = 76


def turn_angle(track, next_track):
    """the next leg's direction on a track-up page, degrees right of up (-180 .. 180)"""
    return (next_track - track + 180.0) % 360.0 - 180.0


def draw_turn_arrow(draw, p, angle, length, width, start_r=0.0, colour="red", box=None):
    """dashed arrow from waypoint p (page pixels), angle degrees right of up, length px from p's centre;
    start_r = the waypoint circle's radius (the stem starts at its edge); box = (x0, y0, x1, y1): the arrow is
    shortened to stay inside it (not below a third of its length). Returns the tip."""
    a = math.radians(angle)
    ux, uy = math.sin(a), -math.cos(a)
    if box:
        lim = length
        for v, lo, hi, c in ((ux, box[0], box[2], p[0]), (uy, box[1], box[3], p[1])):
            if v > 1e-9:
                lim = min(lim, (hi - c) / v)
            elif v < -1e-9:
                lim = min(lim, (lo - c) / v)
        length = max(length / 3, lim)
    head = max(8.0, width * 4.0)
    tip = (p[0] + ux * length, p[1] + uy * length)
    base = length - head
    dash, gap = max(4.0, width * 3.0), max(3.0, width * 2.0)
    d = start_r
    while d < base:
        e = min(d + dash, base)
        draw.line([(p[0] + ux * d, p[1] + uy * d), (p[0] + ux * e, p[1] + uy * e)], fill=colour, width=int(round(width)))
        d = e + gap
    bx, by = p[0] + ux * base, p[1] + uy * base
    hw = head * 0.55
    draw.polygon([tip, (bx - uy * hw, by + ux * hw), (bx + uy * hw, by - ux * hw)], fill=colour)
    return tip


def draw_minute_marks(draw, t0, t1, p1, p2, size=1.0, font=None, small_font=None, avoid=None, end_r=None):
    """(DCSCrew v1.24) draws minute_marks across the track p1 -> p2: ticks perpendicular to
    it (white under black, so they show on any map), labels "5", "10", ... left of the track
    (seen track up). size scales the ticks (1 = the 420 px window map).
    v1.25: small_font = the small numbers beside the 1-minute ticks (None = no numbers);
    avoid = [(x0, y0, x1, y1)] boxes the numbers keep clear of (waypoint labels); end_r = the
    radius kept clear around p1 and p2 (default 13 * size, the waypoint circles).
    Returns the marks; self-check data in draw_minute_marks.last = {"numbers": [(minute, box)]}."""
    marks = minute_marks(t0, t1, p1, p2)
    draw_minute_marks.last = {"numbers": [], "skipped": []}
    if not marks:
        return marks
    (x1, y1), (x2, y2) = p1, p2
    length = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length          # along the track
    nx, ny = -uy, ux                                         # across it
    if nx > 0 or (nx == 0 and ny > 0):                       # pointing left of the track (track up)
        nx, ny = -nx, -ny
    taken = [tuple(b) for b in (avoid or [])]
    r = (13 * size) if end_r is None else end_r
    for (ex, ey) in (p1, p2):                                # the waypoint circles
        taken.append((ex - r, ey - r, ex + r, ey + r))
    for (x, y, m, big) in marks:
        half = (11 if big else 6) * size
        a = (x - nx * half, y - ny * half)
        b = (x + nx * half, y + ny * half)
        w = max(1, int(round((3 if big else 2) * size)))
        draw.line([a, b], fill="white", width=w + 2)
        draw.line([a, b], fill="black", width=w)
        if big and font is not None:
            text = str(m)
            lx, ly = x + nx * (half + 4 * size), y + ny * (half + 4 * size)
            try:
                tw = draw.textlength(text, font=font)
            except Exception:
                tw = 8 * len(text) * size
            th = 9 * size
            draw.rectangle([lx - tw - 3, ly - th, lx + 3, ly + th], fill="white")
            draw.text((lx, ly), text, fill="black", font=font, anchor="rm")
            taken.append((lx - tw - 3, ly - th, lx + 3, ly + th))
    if small_font is None:
        return marks
    try:
        iw, ih = draw.im.size
    except Exception:
        iw = ih = None
    for (x, y, m, big) in marks:                             # v1.25: the small numbers
        if big:
            continue
        text = str(m)
        try:
            l, t, rr, bb = draw.textbbox((0, 0), text, font=small_font, anchor="lt")
            tw, th = rr - l, bb - t
        except Exception:
            tw, th = 6 * len(text) * size, 8 * size
        pad = 1.5 * size
        bw, bh = tw + 2 * pad, th + 2 * pad
        # box centre off the tick end on the label side, its near edge 2 px (x size) from it
        ext = abs(nx) * bw / 2 + abs(ny) * bh / 2
        d = 6 * size + 2 * size + ext
        cx, cy = x + nx * d, y + ny * d
        box = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
        clash = any(_boxes_touch(box, o) for o in taken)
        if iw is not None and (box[0] < 0 or box[1] < 0 or box[2] > iw or box[3] > ih):
            clash = True
        if clash:
            draw_minute_marks.last["skipped"].append(m)
            continue
        draw.rectangle(list(box), fill="white")
        draw.text((cx, cy), text, fill="black", font=small_font, anchor="mm")
        taken.append(box)
        draw_minute_marks.last["numbers"].append((m, box))
    return marks


draw_minute_marks.last = {"numbers": [], "skipped": []}


_ZOOM_CACHE = {}   # v1.34: (path, size, mtime) -> the zoom levels with tiles (helper: one query per file)
ZOOM_PROBE_MAX = 24        # v1.36: levels looked up 0..24
ZOOM_BUDGET_S = 5.0        # v1.36: time for the zoom levels of the file used
COUNT_BUDGET_S = 1.0       # v1.36: time for one tile count
MAX_MAP_PIXELS = 36e6      # v1.36: the map before rotation (8192 x 4400; 8192 x 8192 was 200 MB)
MAX_IMAGE_PIXELS = 80e6    # v1.36: any picture made here (rotated, scaled)


TILE_BUDGET_S = 2.0        # v1.36: one tile read
READ_BUDGET_S = 45.0       # v1.36: all tile reads of one file in a build


def tile_index(conn):
    """v1.36: True when tiles (or the map table behind a tiles view) has the usual index on
    (zoom_level, tile_column, tile_row); without it each lookup reads the whole table"""
    for table in ("tiles", "map"):
        try:
            for row in conn.execute(f"PRAGMA index_list({table})").fetchall():
                cols = [r[2] for r in conn.execute(f"PRAGMA index_info('{row[1]}')").fetchall()]
                if cols[:1] == ["zoom_level"] and "tile_column" in cols and "tile_row" in cols:
                    return True
        except Exception:
            pass
    return False


class ImageTooBig(Exception):
    """v1.36: a picture would be too big for memory - a clear error instead of a MemoryError"""


def check_size(w, h, what):
    """v1.36: raise ImageTooBig before a w x h picture is made when it is over MAX_IMAGE_PIXELS"""
    if w * h > MAX_IMAGE_PIXELS or w > 32768 or h > 32768:
        raise ImageTooBig(f"{what} would be {int(w)} x {int(h)} px (limit {MAX_IMAGE_PIXELS / 1e6:.0f} MP)")


def with_budget(conn, secs, fn):
    """v1.36: (fn(), False), or (None, True) when the query took longer than secs (stopped)"""
    if not secs or secs <= 0:
        return fn(), False
    deadline, hit = time.time() + secs, [False]
    def progress():
        if time.time() > deadline:
            hit[0] = True
            return 1
        return 0
    try:
        conn.set_progress_handler(progress, 2000)
    except Exception:
        return fn(), False
    try:
        return fn(), False
    except sqlite3.OperationalError:
        if hit[0]:
            return None, True
        raise
    finally:
        try:
            conn.set_progress_handler(None, 0)
        except Exception:
            pass


def real_zoom_levels(conn, path=None, budget=None):
    """v1.34: sorted zoom levels that have tiles, cached per file; [] when the file has no tiles or
    no tiles table. v1.36: one indexed lookup per level (SELECT 1 ... WHERE zoom_level=? LIMIT 1)
    instead of SELECT DISTINCT over the whole table; None when it took longer than budget
    seconds (ZOOM_BUDGET_S by default; also cached, the file is not tried again)."""
    key = None
    if path:
        try:
            st = os.stat(path)
            key = (os.path.abspath(path), st.st_size, st.st_mtime)
        except OSError:
            key = None
    if key is not None and key in _ZOOM_CACHE:
        v = _ZOOM_CACHE[key]
        return None if v is None else list(v)
    def probe():
        cur = conn.cursor()
        found = []
        for z in range(ZOOM_PROBE_MAX + 1):
            cur.execute("SELECT 1 FROM tiles WHERE zoom_level=? LIMIT 1", (z,))
            if cur.fetchone() is not None:
                found.append(z)
        return found
    try:
        levels, slow = with_budget(conn, ZOOM_BUDGET_S if budget is None else budget, probe)
    except Exception:
        return []
    if slow:
        print(f"zoom levels of {path or 'the file'} not read in {ZOOM_BUDGET_S if budget is None else budget:.0f} s")
        levels = None
    if key is not None:
        _ZOOM_CACHE[key] = None if levels is None else list(levels)
    return levels


class MBTilesReader:
    """Read map tiles from MBTiles database"""
    def __init__(self, mbtiles_path):
        self.mbtiles_path = mbtiles_path
        self.conn = None
        self.min_zoom = 0
        self.max_zoom = 18  # default fallback (a file without tiles)
        self.zooms = []          # v1.34: the levels that really have tiles
        self.meta_min = self.meta_max = None
        self.zoom_note = ""      # v1.34: e.g. "metadata maxzoom 16 but tiles only to 12"
        self.indexed = True      # v1.36
        self.too_slow = False    # v1.36: a read took longer than TILE_BUDGET_S - no more reads
        self.read_s = 0.0

        if os.path.exists(mbtiles_path):
            try:
                self.conn = sqlite3.connect(mbtiles_path)
                self.indexed = tile_index(self.conn)
                self._load_zoom_range()
                if not self.indexed:             # v1.36
                    self.add_note("no index on (zoom_level, tile_column, tile_row) - reads time-limited")
            except Exception as e:
                print(f"Error opening MBTiles: {e}")

    def _load_zoom_range(self):
        """v1.34: min/max zoom = the real levels (tiles table), the metadata clamped to them"""
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT name, value FROM metadata WHERE name IN ('minzoom', 'maxzoom')")
            metadata = dict(cursor.fetchall())
            if 'minzoom' in metadata:
                self.meta_min = int(float(metadata['minzoom']))
            if 'maxzoom' in metadata:
                self.meta_max = int(float(metadata['maxzoom']))
        except Exception:
            pass
        self.zooms = real_zoom_levels(self.conn, self.mbtiles_path)
        lo = self.meta_min if self.meta_min is not None else 0
        hi = self.meta_max if self.meta_max is not None else 18
        if self.zooms is None:                   # v1.36: too slow to read - the metadata range
            self.zooms = list(range(lo, hi + 1))
            self.min_zoom, self.max_zoom = lo, hi
            self.zoom_note = "zoom levels not read (file too slow) - metadata used"
            print(f"MBTiles zoom range: {lo}-{hi} ({self.zoom_note})")
            return
        if not self.zooms:                       # no tiles: as before (the map stays grey anyway)
            self.min_zoom, self.max_zoom = lo, hi
            self.zoom_note = "no tiles in the file"
            return
        inside = [z for z in self.zooms if lo <= z <= hi]
        if not inside:                           # metadata range has no tiles at all: the real ones
            inside = list(self.zooms)
        self.zooms = inside
        self.min_zoom, self.max_zoom = inside[0], inside[-1]
        notes = []
        if self.meta_max is None:
            notes.append(f"no maxzoom in metadata, tiles to {self.max_zoom}")
        elif self.meta_max != self.max_zoom:
            notes.append(f"metadata maxzoom {self.meta_max} but tiles to {self.max_zoom}")
        if self.meta_min is not None and self.meta_min != self.min_zoom:
            notes.append(f"metadata minzoom {self.meta_min} but tiles from {self.min_zoom}")
        self.zoom_note = "; ".join(notes)
        print(f"MBTiles zoom range: {self.min_zoom}-{self.max_zoom}" + (f" ({self.zoom_note})" if notes else ""))

    def add_note(self, text):
        """v1.36"""
        if text not in self.zoom_note:
            self.zoom_note = (self.zoom_note + "; " if self.zoom_note else "") + text
            print(f"MBTiles: {text}")

    def meta_text(self):
        """v1.34: the metadata zoom range as text, '?' for a missing end"""
        return f"{'?' if self.meta_min is None else self.meta_min}-{'?' if self.meta_max is None else self.meta_max}"

    def count_tiles(self, z, x0, x1, y0, y1):
        """v1.34: tiles present at zoom z in columns x0..x1, rows y0..y1 (XYZ rows). v1.36: longer
        than COUNT_BUDGET_S = all there (unknown counts as covered)."""
        if not self.conn:
            return 0
        if self.too_slow:                        # v1.36: counts as covered
            return (x1 - x0 + 1) * (y1 - y0 + 1)
        n = 2 ** z
        def count():
            cur = self.conn.cursor()
            cur.execute("SELECT COUNT(*) FROM tiles WHERE zoom_level=? AND tile_column BETWEEN ? AND ?"
                        " AND tile_row BETWEEN ? AND ?", (z, x0, x1, n - 1 - y1, n - 1 - y0))
            return int(cur.fetchone()[0] or 0)
        try:
            v, slow = with_budget(self.conn, COUNT_BUDGET_S, count)
        except Exception:
            return 0
        if slow:
            self.slow_counts = getattr(self, "slow_counts", 0) + 1
            return (x1 - x0 + 1) * (y1 - y0 + 1)
        return v

    def get_tile(self, z, x, y):
        """Get tile from MBTiles database"""
        if not self.conn or self.too_slow:
            return None

        try:
            tms_y = (2 ** z) - 1 - y
            def fetch():
                cursor = self.conn.cursor()
                cursor.execute(
                    "SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?",
                    (z, x, tms_y)
                )
                return cursor.fetchone()
            t0 = time.time()
            row, slow = with_budget(self.conn, TILE_BUDGET_S, fetch)    # v1.36
            self.read_s += time.time() - t0
            if slow or self.read_s > READ_BUDGET_S:
                self.too_slow = True
                self.add_note((f"file too slow (a tile took over {TILE_BUDGET_S:.0f} s)" if slow
                               else f"file too slow ({READ_BUDGET_S:g} s of tile reads)")
                              + " - the rest of the tiles not read")
            if row:
                img = Image.open(BytesIO(row[0]))
                if img.size != (256, 256):           # v1.36: 512 px tiles etc. - the map is laid out in 256s
                    check_size(img.size[0], img.size[1], "a tile")
                    img = img.convert("RGB").resize((256, 256), Image.Resampling.LANCZOS)
                return img
            return None
        except Exception as e:
            print(f"Error reading tile {z}/{x}/{y}: {e}")
            return None

    def close(self):
        if self.conn:
            self.conn.close()

class MapTileGenerator:
    def __init__(self, mbtiles_path=None):
        self.mbtiles = MBTilesReader(mbtiles_path) if mbtiles_path else None

    def get_max_zoom(self):
        """Get maximum available zoom level"""
        if self.mbtiles:
            return self.mbtiles.max_zoom
        return 18  # default for blank tiles

    def get_min_zoom(self):
        """Get minimum available zoom level"""
        if self.mbtiles:
            return self.mbtiles.min_zoom
        return 0

    def latlon_to_tile(self, lat, lon, zoom):
        """Convert lat/lon to tile coordinates"""
        lat_rad = math.radians(lat)
        n = 2.0 ** zoom
        xtile = int((lon + 180.0) / 360.0 * n)
        ytile = int((1.0 - math.log(math.tan(lat_rad) + (1 / math.cos(lat_rad))) / math.pi) / 2.0 * n)
        return xtile, ytile

    def latlon_to_pixel(self, lat, lon, zoom, tile_x_min, tile_y_min, exact=False):
        """Convert lat/lon to pixel coordinates on the assembled map
        (exact=True, v1.34: unrounded - a 17 px leg scaled 60x would lean by the rounding)"""
        lat_rad = math.radians(lat)
        n = 2.0 ** zoom
        x_tile_float = (lon + 180.0) / 360.0 * n
        y_tile_float = (1.0 - math.log(math.tan(lat_rad) + (1 / math.cos(lat_rad))) / math.pi) / 2.0 * n
        pixel_x = (x_tile_float - tile_x_min) * 256
        pixel_y = (y_tile_float - tile_y_min) * 256
        if exact:
            return pixel_x, pixel_y
        return int(pixel_x), int(pixel_y)

    def get_tile(self, x, y, zoom):
        """Get tile from MBTiles or create blank"""
        if self.mbtiles:
            tile = self.mbtiles.get_tile(zoom, x, y)
            if tile:
                self.found += 1                     # v1.34: counted for the zoom log
                return tile
        self.missing += 1
        return Image.new('RGB', (256, 256), color='lightgray')

    found = missing = 0

    def zoom_levels(self):
        """v1.34: the levels to try, deepest first (no tile file: max..min as before)"""
        if self.mbtiles and self.mbtiles.zooms:
            return sorted(self.mbtiles.zooms, reverse=True)
        return list(range(self.get_max_zoom(), self.get_min_zoom() - 1, -1))

    def leg_cover(self, zoom, pts, box):
        """v1.34: (waypoints with a tile at or next to them, of len(pts); tiles in box (lat0, lon0,
        lat1, lon1) found, of total) at this zoom. No tile file: (0, n), (0, total)."""
        x0, y1 = self.latlon_to_tile(box[0], box[1], zoom)
        x1, y0 = self.latlon_to_tile(box[2], box[3], zoom)
        total = (x1 - x0 + 1) * (y1 - y0 + 1)
        if not self.mbtiles:
            return 0, len(pts), 0, total
        near = 0
        for lat, lon in pts:
            tx, ty = self.latlon_to_tile(lat, lon, zoom)
            near += self.mbtiles.count_tiles(zoom, tx - 1, tx + 1, ty - 1, ty + 1) > 0
        return near, len(pts), self.mbtiles.count_tiles(zoom, x0, x1, y0, y1), total

class DCSKneeboardGenerator:
    def __init__(self, mbtiles_path=None, progress_callback=None):
        self.image_width = 1200
        self.image_height = 1600
        self.map_gen = MapTileGenerator(mbtiles_path)
        self.progress_callback = progress_callback

    def calculate_bearing(self, lat1, lon1, lat2, lon2):
        """Calculate bearing between two lat/lon points"""
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        dlon = math.radians(lon2 - lon1)

        y = math.sin(dlon) * math.cos(lat2_rad)
        x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon)

        bearing = math.degrees(math.atan2(y, x))
        return (bearing + 360) % 360

    def calculate_distance(self, lat1, lon1, lat2, lon2):
        """Calculate distance in meters using Haversine formula"""
        R = 6371000
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)

        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

        return R * c

    def meters_to_nm(self, meters):
        return meters / 1852.0

    @staticmethod
    def needed_radius(track_px, distance_nm, corridor_width_nm):
        """v1.36: radius (px, around the leg's midpoint) of what the cut-out below uses - the same
        sums as STEP 3/4: corridor and length margins, or the short leg's scaled-up window"""
        ppnm = track_px / distance_nm if distance_nm > 0 else 100
        cw = max(400, corridor_width_nm * ppnm)
        if 0 < track_px < 1000:
            scale = 1000 / track_px
            hw = max(1, min(1200, int(2 * cw * scale))) / 2 / scale
            hh = 1200 / 2 / scale
        else:
            hw, hh = cw, max(100, track_px * 1.2 / 2)
        return math.hypot(hw, hh) + 8

    def leg_tiles(self, lat1, lon1, lat2, lon2, zoom, box, distance_nm, corridor_width_nm):
        """v1.36: (tile x0, y0, nx, ny) of the part of the padded box (min_lat, min_lon, max_lat,
        max_lon) the leg's cut-out needs - only those tiles are read and rotated, not the whole box"""
        bx0, by1 = self.map_gen.latlon_to_tile(box[0], box[1], zoom)
        bx1, by0 = self.map_gen.latlon_to_tile(box[2], box[3], zoom)
        p1 = self.map_gen.latlon_to_pixel(lat1, lon1, zoom, bx0, by0, exact=True)
        p2 = self.map_gen.latlon_to_pixel(lat2, lon2, zoom, bx0, by0, exact=True)
        r = self.needed_radius(math.hypot(p2[0] - p1[0], p2[1] - p1[1]), distance_nm, corridor_width_nm)
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        x0 = max(bx0, bx0 + int(math.floor((mx - r) / 256)))
        x1 = min(bx1, bx0 + int(math.floor((mx + r) / 256)))
        y0 = max(by0, by0 + int(math.floor((my - r) / 256)))
        y1 = min(by1, by0 + int(math.floor((my + r) / 256)))
        return x0, y0, max(1, x1 - x0 + 1), max(1, y1 - y0 + 1)

    def create_leg_map(self, wp_from, wp_to, track):
        """Create track-up corridor map with MAXIMUM useful zoom and aggressive scaling for short tracks"""
        lat1, lon1 = wp_from['lat'], wp_from['lon']
        lat2, lon2 = wp_to['lat'], wp_to['lon']

        # Calculate track distance in nautical miles
        distance_m = self.calculate_distance(lat1, lon1, lat2, lon2)
        distance_nm = self.meters_to_nm(distance_m)

        # Calculate corridor width: 0.4 * length, clamped between 2-30 NM
        corridor_width_nm = min(30, max(2, 0.4 * distance_nm))

        # Convert corridor width to degrees
        avg_lat = (lat1 + lat2) / 2
        corridor_width_deg = (corridor_width_nm / 60.0) / math.cos(math.radians(avg_lat))

        # Get available zoom range
        max_available_zoom = self.map_gen.get_max_zoom()
        min_available_zoom = self.map_gen.get_min_zoom()

        # FIND MAXIMUM ZOOM that fits the corridor
        zoom = max_available_zoom
        map_img = None
        min_tile_x = min_tile_y = tiles_x = tiles_y = 0
        px1 = py1 = px2 = py2 = 0

        # v1.34: the deepest real zoom that fits AND has tiles at the waypoints and around the leg
        # (most of the tiles in the leg's own box, corridor wide); else the best covered level
        core = (min(lat1, lat2) - corridor_width_deg, min(lon1, lon2) - corridor_width_deg,
                max(lat1, lat2) + corridor_width_deg, max(lon1, lon2) + corridor_width_deg)
        legpts = [(lat1, lon1), ((lat1 + lat2) / 2, (lon1 + lon2) / 2), (lat2, lon2)]
        fits, tried, pick, too_big = [], [], None, []
        for test_zoom in self.map_gen.zoom_levels():
            padding_factor = 3
            min_lat = min(lat1, lat2) - corridor_width_deg * padding_factor
            max_lat = max(lat1, lat2) + corridor_width_deg * padding_factor
            min_lon = min(lon1, lon2) - corridor_width_deg * padding_factor
            max_lon = max(lon1, lon2) + corridor_width_deg * padding_factor
            ax, ay1 = self.map_gen.latlon_to_tile(min_lat, min_lon, test_zoom)
            ax1, ay = self.map_gen.latlon_to_tile(max_lat, max_lon, test_zoom)
            if (ax1 - ax + 1) * 256 > 8192 or (ay1 - ay + 1) * 256 > 8192:
                continue
            sub = self.leg_tiles(lat1, lon1, lat2, lon2, test_zoom, (min_lat, min_lon, max_lat, max_lon),
                                 distance_nm, corridor_width_nm)
            if sub[2] * sub[3] * 65536 > MAX_MAP_PIXELS:     # v1.36: the tiles really read
                too_big.append(test_zoom)
                continue
            near, npts, have, total = self.map_gen.leg_cover(test_zoom, legpts, core)
            fits.append(test_zoom)
            tried.append((test_zoom, near, npts, have, total))
            if near == npts and have * 2 > total:
                pick = test_zoom
                break
        if pick is None and tried:
            best = max(tried, key=lambda t: (t[3] / max(1, t[4]), t[1], t[0]))
            pick = best[0] if best[3] > 0 or best[1] > 0 else tried[0][0]
        zoom_order = [pick] if pick is not None else []
        self.map_gen.found = self.map_gen.missing = 0

        for test_zoom in zoom_order or range(max_available_zoom, min_available_zoom - 1, -1):
            # Calculate required map dimensions at this zoom level
            padding_factor = 3

            min_lat = min(lat1, lat2) - corridor_width_deg * padding_factor
            max_lat = max(lat1, lat2) + corridor_width_deg * padding_factor
            min_lon = min(lon1, lon2) - corridor_width_deg * padding_factor
            max_lon = max(lon1, lon2) + corridor_width_deg * padding_factor

            # Get tile bounds at this zoom
            test_min_tile_x, test_max_tile_y = self.map_gen.latlon_to_tile(min_lat, min_lon, test_zoom)
            test_max_tile_x, test_min_tile_y = self.map_gen.latlon_to_tile(max_lat, max_lon, test_zoom)

            test_tiles_x = test_max_tile_x - test_min_tile_x + 1
            test_tiles_y = test_max_tile_y - test_min_tile_y + 1
            fits_box = test_tiles_x * 256 <= 8192 and test_tiles_y * 256 <= 8192
            # v1.36: only the tiles around the leg that the cut-out uses (was: the whole padded box,
            # up to 8192 x 8192 px = 200 MB, rotated 400 MB)
            test_min_tile_x, test_min_tile_y, test_tiles_x, test_tiles_y = self.leg_tiles(
                lat1, lon1, lat2, lon2, test_zoom, (min_lat, min_lon, max_lat, max_lon), distance_nm, corridor_width_nm)

            # Calculate pixel dimensions
            map_width_px = test_tiles_x * 256
            map_height_px = test_tiles_y * 256

            # Check if this size is reasonable
            if fits_box and map_width_px * map_height_px <= MAX_MAP_PIXELS:
                zoom = test_zoom
                min_tile_x, min_tile_y = test_min_tile_x, test_min_tile_y
                tiles_x, tiles_y = test_tiles_x, test_tiles_y

                print(f"Leg distance: {distance_nm:.1f} NM, Corridor: {corridor_width_nm:.1f} NM, Zoom: {zoom}, Map: {map_width_px}x{map_height_px}px")

                # Build the map at this zoom level
                check_size(map_width_px, map_height_px, f"the z{zoom} map")       # v1.36
                map_img = Image.new('RGB', (map_width_px, map_height_px), 'lightblue')

                for ty in range(min_tile_y, min_tile_y + tiles_y):
                    for tx in range(min_tile_x, min_tile_x + tiles_x):
                        tile = self.map_gen.get_tile(tx, ty, zoom)
                        x_offset = (tx - min_tile_x) * 256
                        y_offset = (ty - min_tile_y) * 256
                        map_img.paste(tile, (x_offset, y_offset))

                # Get waypoint pixel positions
                px1, py1 = self.map_gen.latlon_to_pixel(lat1, lon1, zoom, min_tile_x, min_tile_y, exact=True)
                px2, py2 = self.map_gen.latlon_to_pixel(lat2, lon2, zoom, min_tile_x, min_tile_y, exact=True)

                break

        mb = self.map_gen.mbtiles
        self.last_zoom_info = {                     # v1.34: for status.txt / dcs.log
            "zoom": zoom if map_img is not None else None,
            "real": (f"{mb.zooms[0]}-{mb.zooms[-1]}" if mb.zooms else "none") if mb else "no file",
            "meta": mb.meta_text() if mb else "-", "note": mb.zoom_note if mb else "",
            "found": self.map_gen.found, "missing": self.map_gen.missing,
            "tried": [t[0] for t in tried if t[0] != zoom], "overzoom": 1.0,
            "too_big": [z for z in too_big if map_img is None or z > zoom]}        # v1.36

        if map_img is None:
            print(f"Warning: Using minimum zoom {min_available_zoom}")
            self.last_leg_px = None                  # v1.24: unknown (the marks use the 1/12 layout)
            return Image.new('RGB', (1200, 1200), 'lightgray')

        # track line and circles: drawn here for a normal leg; a short (scaled-up) leg gets them
        # after the scaling, at the same size on the page (v1.34)
        track_px0 = math.hypot(px2 - px1, py2 - py1)
        draw_late = track_px0 < 1000
        if not draw_late:
            self._draw_route(map_img, (px1, py1), (px2, py2))

        # STEP 1: ROTATE entire map to track-up
        map_center_x = map_img.width / 2
        map_center_y = map_img.height / 2

        ca, sa = abs(math.cos(math.radians(track))), abs(math.sin(math.radians(track)))   # v1.36
        check_size(map_img.width * ca + map_img.height * sa + 2, map_img.width * sa + map_img.height * ca + 2,
                   "the rotated map")
        rotated_map = map_img.rotate(track, expand=True, fillcolor='lightblue', 
                                      resample=Image.Resampling.BICUBIC)

        # STEP 2: Calculate NEW waypoint positions after rotation
        track_rad = math.radians(track)

        # Translate waypoints to origin
        px1_centered = px1 - map_center_x
        py1_centered = py1 - map_center_y
        px2_centered = px2 - map_center_x
        py2_centered = py2 - map_center_y

        # Rotate (PIL rotates clockwise, so use negative angle)
        cos_a = math.cos(-track_rad)
        sin_a = math.sin(-track_rad)

        px1_rot = px1_centered * cos_a - py1_centered * sin_a
        py1_rot = px1_centered * sin_a + py1_centered * cos_a
        px2_rot = px2_centered * cos_a - py2_centered * sin_a
        py2_rot = px2_centered * sin_a + py2_centered * cos_a

        # Translate to rotated map coordinates
        rot_center_x = rotated_map.width / 2
        rot_center_y = rotated_map.height / 2

        px1_final = px1_rot + rot_center_x
        py1_final = py1_rot + rot_center_y
        px2_final = px2_rot + rot_center_x
        py2_final = py2_rot + rot_center_y

        # STEP 3: Calculate actual track length in pixels
        track_length_px = math.sqrt((px2_final - px1_final)**2 + (py2_final - py1_final)**2)

        # Convert corridor width from NM to pixels
        pixels_per_nm = track_length_px / distance_nm if distance_nm > 0 else 100
        corridor_width_px = corridor_width_nm * pixels_per_nm

        # Minimum pixel width
        min_width_px = 400
        corridor_width_px = max(min_width_px, corridor_width_px)

        # Midpoint of track
        mid_x = (px1_final + px2_final) / 2
        mid_y = (py1_final + py2_final) / 2

        # Define minimum track length and padding
        min_track_length = 1000  # pixels - AGGRESSIVE scaling threshold
        padding_above_dest = 100  # pixels above destination (top)
        padding_below_start = 100  # pixels below start (bottom)

        # Calculate crop height based on track length
        if track_length_px < min_track_length:
            # Track is short - we'll scale up later
            crop_height = track_length_px + padding_above_dest + padding_below_start
        else:
            # Normal length track - use percentage padding
            length_margin = track_length_px * 0.1  # 10% on each end
            crop_height = track_length_px + 2 * length_margin

        if track_length_px < min_track_length and track_length_px > 0:
            # STEP 3+4 for a short leg (v1.34): cut out and scale up in one step (affine, sub-pixel),
            # the track's midpoint on the centre line, the track min_track_length long, the padding
            # above / below as before and no wider than the kneeboard - so an overzoom of 60x
            # (deepest real tiles, very short leg) stays 1200 px and the track stays centred
            scale_factor = min_track_length / track_length_px
            out_w = max(1, min(1200, int(2 * corridor_width_px * scale_factor)))
            out_h = min_track_length + padding_above_dest + padding_below_start
            check_size(out_w, out_h, "the scaled-up map")                       # v1.36
            x0 = mid_x - out_w / 2 / scale_factor
            y0 = mid_y - out_h / 2 / scale_factor
            cropped_map = rotated_map.transform((out_w, out_h), Image.Transform.AFFINE,
                                                (1 / scale_factor, 0, x0, 0, 1 / scale_factor, y0),
                                                resample=Image.Resampling.BICUBIC, fillcolor='lightblue')
            pts = [((px1_final - x0) * scale_factor, (py1_final - y0) * scale_factor),
                   ((px2_final - x0) * scale_factor, (py2_final - y0) * scale_factor)]
            self.last_zoom_info["overzoom"] = scale_factor
            print(f"Scaled up short track: {track_length_px:.0f}px -> {min_track_length}px (factor: {scale_factor:.2f}x, new size: {out_w}x{out_h})")
        else:
            # Crop corridor rectangle (track runs vertically in rotated map)
            crop_left = max(0, int(mid_x - corridor_width_px))
            crop_right = min(rotated_map.width, int(mid_x + corridor_width_px))
            crop_top = max(0, int(mid_y - crop_height / 2))
            crop_bottom = min(rotated_map.height, int(mid_y + crop_height / 2))
            cropped_map = rotated_map.crop((crop_left, crop_top, crop_right, crop_bottom))
            # v1.24: the waypoints in the map being cut down (for the minute marks)
            pts = [(px1_final - crop_left, py1_final - crop_top), (px2_final - crop_left, py2_final - crop_top)]

        # STEP 5: FIT to kneeboard width
        kneeboard_width = 1200

        if cropped_map.width > kneeboard_width:
            # Crop horizontally to fit kneeboard width (centered)
            excess = cropped_map.width - kneeboard_width
            crop_left_final = excess // 2
            crop_right_final = crop_left_final + kneeboard_width
            final_map = cropped_map.crop((crop_left_final, 0, crop_right_final, cropped_map.height))
            pts = [(x - crop_left_final, y) for (x, y) in pts]
            print(f"Cropped width: {cropped_map.width}px -> {kneeboard_width}px (centered)")
        else:
            # Image fits within kneeboard width - use as is
            final_map = cropped_map

        # STEP 6: Limit maximum height
        max_height = 1200
        if final_map.height > max_height:
            # Resize maintaining aspect ratio
            aspect_ratio = final_map.width / final_map.height
            new_height = max_height
            new_width = int(max_height * aspect_ratio)
            check_size(new_width, new_height, "the scaled map")                 # v1.36
            pts = [(x * new_width / final_map.width, y * new_height / final_map.height) for (x, y) in pts]
            final_map = final_map.resize((new_width, new_height), Image.Resampling.LANCZOS)
            print(f"Limited height to {max_height}px")

        if draw_late:                                # v1.34: route at page size, at the final points
            self._draw_route(final_map, pts[0], pts[1])
        print(f"Final map size: {final_map.width}x{final_map.height}px")
        self.last_leg_px = pts                       # v1.24: (start, destination) in final_map

        return final_map

    @staticmethod
    def _draw_route(img, p1, p2):
        """track line and waypoint circles (start green, destination red)"""
        draw = ImageDraw.Draw(img)
        draw.line([p1, p2], fill='red', width=6)
        radius, line_width = 15, 4
        for (x, y), colour in ((p1, 'darkgreen'), (p2, 'darkred')):
            draw.ellipse([x - radius, y - radius, x + radius, y + radius],
                         fill=None, outline=colour, width=line_width)

    def zoom_text(self):
        """v1.34: one line for the log: zoom chosen, real and metadata ranges, tiles found/missing"""
        i = getattr(self, "last_zoom_info", None)
        if not i:
            return ""
        t = (f"z{i['zoom']}" if i["zoom"] is not None else "no zoom") + f" (tiles {i['real']}, metadata {i['meta']})"
        t += f", {i['found']} tiles found, {i['missing']} missing"
        if i["overzoom"] > 1.01:
            t += f", scaled x{i['overzoom']:.1f}"
        deeper = [z for z in i["tried"] if i["zoom"] is None or z > i["zoom"]]
        if deeper:
            t += ", too few tiles at z" + "/".join(str(z) for z in deeper)
        if i.get("too_big"):
            t += ", too big at z" + "/".join(str(z) for z in i["too_big"])        # v1.36: over MAX_MAP_PIXELS
        if i["note"]:
            t += " - " + i["note"]
        return t

    def leg_turn_angle(self, a, b, c):
        """v1.46: the next leg (b -> c) right of this leg's track (a -> b), degrees; None if c is on b"""
        if c is None or self.calculate_distance(b["lat"], b["lon"], c["lat"], c["lon"]) < 1.0:
            return None
        return turn_angle(self.calculate_bearing(a["lat"], a["lon"], b["lat"], b["lon"]),
                          self.calculate_bearing(b["lat"], b["lon"], c["lat"], c["lon"]))

    def create_leg_kneeboard(self, wp_from, wp_to, leg_number, total_legs, cumulative_time, speed_kts=250, leg_secs=None, marks=None,
                             turn=None):
        lat1, lon1 = wp_from['lat'], wp_from['lon']
        lat2, lon2 = wp_to['lat'], wp_to['lon']
        track = self.calculate_bearing(lat1, lon1, lat2, lon2)
        distance_m = self.calculate_distance(lat1, lon1, lat2, lon2)
        distance_nm = self.meters_to_nm(distance_m)
        leg_time = (distance_nm / speed_kts) * 60
        if leg_secs is not None:                  # v1.23: the caller's (strip header) leg time
            leg_time = leg_secs / 60

        def decimal_to_degmin(decimal, is_lat=True):
            abs_val = abs(decimal)
            deg = int(abs_val)
            min_decimal = (abs_val - deg) * 60
            dir = ('N' if decimal >= 0 else 'S') if is_lat else ('E' if decimal >= 0 else 'W')
            deg_width = 2 if is_lat else 3
            return f"{dir}{deg:0{deg_width}d} {min_decimal:04.1f}"

        img = Image.new('RGB', (self.image_width, self.image_height), color='white')
        draw = ImageDraw.Draw(img)

        try:
            title_font = ImageFont.truetype("arial.ttf", 36)
            coord_font = ImageFont.truetype("arial.ttf", 18)
            data_font = ImageFont.truetype("arial.ttf", 30)
            label_font = ImageFont.truetype("arial.ttf", 22)
            small_font = ImageFont.truetype("arial.ttf", 16)
        except:
            title_font = coord_font = data_font = label_font = small_font = ImageFont.load_default()

        draw.text((self.image_width//2, 20), f"LEG {leg_number}/{total_legs}: WP{wp_from['number']} → WP{wp_to['number']}",
                  fill='black', font=title_font, anchor='mm')

        draw.text((self.image_width//2, 45),
                  f"WP{wp_from['number']}: {decimal_to_degmin(lat1, True)}/{decimal_to_degmin(lon1, False)} → WP{wp_to['number']}: {decimal_to_degmin(lat2, True)}/{decimal_to_degmin(lon2, False)}",
                  fill='blue', font=coord_font, anchor='mm')

        draw.text((self.image_width//2, 65),
                  f"DCS: X={wp_from['x']:.0f}/Z={wp_from['z']:.0f} → X={wp_to['x']:.0f}/Z={wp_to['z']:.0f}",
                  fill='red', font=coord_font, anchor='mm')

        try:
            leg_map = self.create_leg_map(wp_from, wp_to, track)
            map_y = 90
            img.paste(leg_map, (0, map_y))
            if marks:                                  # v1.24: minute marks (elapsed s at start, end)
                pts = getattr(self, "last_leg_px", None) or [(leg_map.width / 2, leg_map.height * 11 / 12),
                                                            (leg_map.width / 2, leg_map.height / 12)]
                draw_minute_marks(draw, marks[0], marks[1], (pts[0][0], pts[0][1] + map_y),
                                  (pts[1][0], pts[1][1] + map_y), size=2.0, font=mark_font(22),
                                  small_font=mark_font(16), end_r=20)   # v1.25: circles r 15 + line
                # v1.25: font=mark_font(22) = label_font (Arial 22) on Windows; DejaVu where
                # Arial is missing instead of the tiny PIL default

            lp = getattr(self, "last_leg_px", None)
            if turn is not None and lp:                # v1.46: the turn arrow toward the next leg
                k = self.image_width / 420.0               # the same share of the page as on the window
                draw_turn_arrow(draw, (lp[1][0], lp[1][1] + map_y), turn, TURN_ARROW_PX * k, 6, start_r=17,
                                box=(0, map_y, leg_map.width, map_y + leg_map.height))

            map_center_x = self.image_width // 2
            map_center_y = map_y + leg_map.height // 2
            rose_radius = leg_map.width // 2 - 60

            for angle in [0, 45, 90, 135, 180, 225, 270, 315]:
                heading = (track + angle) % 360
                rad = math.radians(angle)

                x = map_center_x + int(rose_radius * math.sin(rad))
                y = map_center_y - int(rose_radius * math.cos(rad))
                x2 = map_center_x + int((rose_radius - 25) * math.sin(rad))
                y2 = map_center_y - int((rose_radius - 25) * math.cos(rad))

                draw.line([x2, y2, x, y], fill='black', width=3)

                if angle % 90 == 0:
                    draw.text((x, y), f"{int(heading):03d}°", fill='black', font=small_font, anchor='mm')

        except Exception as e:
            draw.rectangle([50, 100, 1150, 1250], outline='gray', width=2)
            draw.text((self.image_width//2, 675), f"Map unavailable: {str(e)}",
                      fill='gray', font=label_font, anchor='mm')

        y_offset = 1300
        line_height = 50

        data_items = [
            ("TRACK", f"{int(track):03d}°"),
            ("DISTANCE", f"{distance_nm:.1f} NM"),
            ("SPEED", f"{speed_kts} kts"),
            ("LEG TIME", fmt_time(leg_time * 60)),          # v1.23: m:ss / h:mm:ss
            ("CUMULATIVE", fmt_time(cumulative_time * 60))
        ]

        for i, (label, value) in enumerate(data_items):
            y = y_offset + i * line_height
            draw.text((100, y), label, fill='gray', font=label_font, anchor='lm')
            draw.text((self.image_width - 100, y), value, fill='black', font=data_font, anchor='rm')

        return img

    def generate_kneeboards(self, waypoints, output_prefix="kneeboard", speed_kts=250):
        if len(waypoints) < 2:
            return []

        kneeboards = []
        total_legs = len(waypoints) - 1
        cumulative_time = 0.0

        for i in range(total_legs):
            if self.progress_callback:
                self.progress_callback(f"Generating leg {i+1}/{total_legs}...")

            lat1, lon1 = waypoints[i]['lat'], waypoints[i]['lon']
            lat2, lon2 = waypoints[i+1]['lat'], waypoints[i+1]['lon']

            distance_m = self.calculate_distance(lat1, lon1, lat2, lon2)
            distance_nm = self.meters_to_nm(distance_m)
            leg_time = (distance_nm / speed_kts) * 60
            cumulative_time += leg_time

            nxt = waypoints[i + 2] if i + 2 < len(waypoints) else None          # v1.46: the turn arrow
            img = self.create_leg_kneeboard(waypoints[i], waypoints[i+1], i+1, total_legs, cumulative_time, speed_kts,
                                            turn=self.leg_turn_angle(waypoints[i], waypoints[i+1], nxt))
            filename = f"{output_prefix}_leg{i+1}.png"
            img.save(filename)
            kneeboards.append(filename)

        return kneeboards
