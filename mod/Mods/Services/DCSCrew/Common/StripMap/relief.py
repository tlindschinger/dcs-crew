"""relief.py (DCSCrew v1.53, Toni 27 Dec) - a shaded-relief map from DCS's own terrain.

For a map with no MBTiles file (or "Terrain relief" chosen on DCS Options > Special), the hook
samples the terrain along the route (Common\\StripMap\\Relief.lua: heights and land / water on a
lat / lon grid) and writes relief_<key>.bin. This turns it into an ordinary .mbtiles file
(relief_<key>.mbtiles beside it, made once and reused), so the rest of the strip map works as
with a captured map: stripmap.py --relief <bin> uses it as the forced tile file.

The picture: height tints (green lowland, tan, brown, grey-white peaks), hill shading from the
north-west, sea / lakes light blue, rivers darker blue, and (v1.53, Toni 27 Dec) brown contour lines -
an interval of 25 / 50 / 100 / 200 / 500 m for about 10-25 lines over the ground's height range, every
5th line (index contour) darker. The grid is drawn at UPSCALE x its size so the lines are thin. Tiles are cut from one picture of the grid
(Pillow only, no numpy): each 256 px tile is the grid area of its lat / lon bounds (inside a tile
the Web Mercator latitude scale is taken as linear - well under a pixel at zoom 7 and above).
Zoom levels: the deepest where a pixel is about a quarter of the sample spacing (at most 12),
and the five above it.

Towns and airfields (v1.53, Toni 27 Dec): relief_<key>.txt beside the .bin (written by the hook:
T|lat|lon|name, A|lat|lon|name, R|lat1|lon1|lat2|lon2). They are drawn on each tile at a fixed
size for its zoom (not scaled with the picture): runways dark grey, an airfield ring and its name
in purple, towns a dot and the name in dark grey, white halo. Labels that would overlap one
already placed are left out (airfields first); towns only on the three deepest zoom levels,
airfields on all but the lowest.
"""
import math
import os
import sqlite3
from io import BytesIO

MAGIC = b"DCSRLF1\n"
VERSION = "1.53"
BACKGROUND = (232, 232, 226)
WATER = (168, 204, 232)
RIVER = (104, 152, 210)


def read_bin(path):
    """-> dict(lat0, lon0, dlat, dlon, nlat, nlon, theatre, data) (data: 3 bytes a point)"""
    with open(path, "rb") as f:
        raw = f.read()
    if not raw.startswith(MAGIC):
        raise ValueError("not a DCSCrew relief file: %s" % path)
    nl = raw.index(b"\n", len(MAGIC))
    parts = raw[len(MAGIC):nl].decode("ascii", "replace").split()
    g = {"lat0": float(parts[0]), "lon0": float(parts[1]), "dlat": float(parts[2]), "dlon": float(parts[3]),
         "nlat": int(parts[4]), "nlon": int(parts[5]), "theatre": parts[6] if len(parts) > 6 else ""}
    data = raw[nl + 1:]
    need = g["nlat"] * g["nlon"] * 3
    if len(data) < need:
        raise ValueError("relief file too short (%d of %d bytes)" % (len(data), need))
    g["data"] = data[:need]
    return g


def tint_luts():
    """height index 0..255 -> r, g, b (index 0 = sea level, 255 = the highest ground)"""
    stops = [(0, (152, 186, 128)), (40, (178, 200, 140)), (90, (214, 208, 156)),
             (150, (196, 168, 120)), (210, (160, 136, 112)), (255, (238, 236, 232))]
    r, g, b = [], [], []
    for i in range(256):
        for (i0, c0), (i1, c1) in zip(stops, stops[1:]):
            if i0 <= i <= i1:
                f = (i - i0) / float(i1 - i0)
                r.append(int(c0[0] + f * (c1[0] - c0[0])))
                g.append(int(c0[1] + f * (c1[1] - c0[1])))
                b.append(int(c0[2] + f * (c1[2] - c0[2])))
                break
    return r, g, b


UPSCALE = 3
CONTOUR = (120, 84, 52)


def contour_interval(span):
    """about 10-25 contour lines over the height range"""
    for iv in (25, 50, 100, 200, 500):
        if span / iv <= 25:
            return iv
    return 1000


def contour_mask(hm, interval, alpha):
    """L mask: alpha on the high side of each crossing of a multiple of interval (1 px lines)"""
    from PIL import ImageChops, ImageFilter
    band = hm.point(lambda v: v * (1.0 / interval) - 0.5).convert("L")      # floor(h / interval), clipped 0..255
    edge = ImageChops.subtract(band, band.filter(ImageFilter.MinFilter(3)))
    return edge.point(lambda v: alpha if v > 0 else 0)


def picture(g):
    """the whole grid as one RGB picture (north up, UPSCALE x the grid), and its height range"""
    from PIL import Image, ImageChops, ImageFilter
    w, h, d = g["nlon"], g["nlat"], g["data"]
    lo, hi, cls = d[0::3], d[1::3], d[2::3]
    h16 = bytearray(2 * w * h)
    h16[0::2], h16[1::2] = lo, hi
    hm = Image.frombytes("I", (w, h), bytes(h16), "raw", "I;16S").transpose(Image.FLIP_TOP_BOTTOM)
    cm = Image.frombytes("L", (w, h), bytes(cls)).transpose(Image.FLIP_TOP_BOTTOM)
    # height range of the ground (lowest to highest sample; at least 150 m)
    top = max(1, hm.getextrema()[1])
    bot = max(0, min(top - 1, hm.getextrema()[0]))
    span = max(150.0, float(top - bot))
    lev = hm.point(lambda v: (v - bot) * (255.0 / span)).convert("L")   # I -> L clips to 0..255
    r, gg, b = tint_luts()
    rgb = Image.merge("RGB", (lev.point(r), lev.point(gg), lev.point(b)))
    # hill shading: light from the north-west; stronger where the ground is low and flat
    ex = min(4.0, max(1.0, 1500.0 / span))
    sh = lev.filter(ImageFilter.GaussianBlur(0.8)).filter(
        ImageFilter.Kernel((3, 3), [-2 * ex, -1 * ex, 0, -1 * ex, 0, 1 * ex, 0, 1 * ex, 2 * ex], scale=1, offset=170))
    shade = Image.merge("RGB", (sh, sh, sh))
    rgb = Image.blend(rgb, ImageChops.multiply(rgb, shade), 0.55)
    from PIL import ImageEnhance
    rgb = ImageEnhance.Brightness(rgb).enhance(1.18)
    # water on top
    sea = cm.point(lambda v: 255 if v == 1 else 0)
    riv = cm.point(lambda v: 255 if v == 2 else 0)
    # v1.53: contour lines, drawn on the upscaled picture (thin), not over the sea
    W2, H2 = w * UPSCALE, h * UPSCALE
    rgb = rgb.resize((W2, H2), Image.BILINEAR)
    hm2 = hm.resize((W2, H2), Image.BILINEAR)
    sea2 = sea.resize((W2, H2), Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)
    riv2 = riv.resize((W2, H2), Image.BILINEAR).point(lambda v: 255 if v > 100 else 0)
    iv = contour_interval(span)
    lines = ImageChops.lighter(contour_mask(hm2, iv, 110), contour_mask(hm2, iv * 5, 190))
    lines = ImageChops.subtract(lines, sea2)
    rgb.paste(CONTOUR, (0, 0, W2, H2), lines)
    rgb.paste(WATER, (0, 0, W2, H2), sea2)
    rgb.paste(RIVER, (0, 0, W2, H2), riv2)
    g["contour_m"] = iv
    return rgb, (bot, top)


def deg2tile(lat, lon, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(max(-85.0, min(85.0, lat)))
    y = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    return x, y


def tile_bounds(x, y, z):
    """-> (north, south, west, east) degrees"""
    n = 2 ** z
    def lat(yy):
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yy / float(n)))))
    return lat(y), lat(y + 1), x / float(n) * 360.0 - 180.0, (x + 1) / float(n) * 360.0 - 180.0


def zoom_range(g):
    mid = math.radians(g["lat0"] + g["dlat"] * g["nlat"] / 2.0)
    step_m = g["dlat"] * 111320.0
    px = max(1.0, step_m / 4.0)
    zmax = int(round(math.log(156543.03 * math.cos(mid) / px, 2)))
    zmax = max(8, min(12, zmax))
    return max(3, zmax - 5), zmax


FIELD = (128, 40, 128)
TOWN = (48, 48, 48)
RUNWAY = (70, 70, 70)
HALO = (255, 255, 255)


def load_places(bin_path):
    """relief_<key>.txt -> (towns, fields, runways); empty lists when there is none"""
    path = os.path.splitext(bin_path)[0] + ".txt"
    towns, fields, runways = [], [], []
    if not os.path.isfile(path):
        return towns, fields, runways
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            p = line.rstrip("\r\n").split("|")
            try:
                if p[0] == "T" and len(p) >= 4:
                    towns.append((float(p[1]), float(p[2]), p[3].strip()))
                elif p[0] == "A" and len(p) >= 4:
                    fields.append((float(p[1]), float(p[2]), p[3].strip()))
                elif p[0] == "R" and len(p) >= 5:
                    runways.append((float(p[1]), float(p[2]), float(p[3]), float(p[4])))
            except ValueError:
                pass
    return towns, fields, runways


def font(size, bold=False):
    from PIL import ImageFont
    for name in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def gpx(lat, lon, z):
    """global pixel (x, y) at zoom z (256 px tiles, Web Mercator)"""
    n = 256.0 * 2 ** z
    lat_r = math.radians(max(-85.0, min(85.0, lat)))
    return (lon + 180.0) / 360.0 * n, (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n


def place_labels(places, z, zmin, zmax):
    """-> the items drawn at zoom z: dicts with kind, x, y, name, box (global px), label xy; decluttered"""
    from PIL import Image, ImageDraw
    towns, fields, runways = places
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    ft, ff = font(11), font(12, bold=True)
    items, boxes = [], []
    def free(b):
        return all(b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3] for o in boxes)
    if z > zmin:
        for lat, lon, name in fields:
            x, y = gpx(lat, lon, z)
            tw = d.textlength(name, font=ff)
            lb = (x + 8, y - 8, x + 8 + tw + 4, y + 8)
            ring = (x - 7, y - 7, x + 7, y + 7)
            if free(ring):
                boxes.append(ring)
                it = {"kind": "A", "x": x, "y": y, "name": name, "label": None}
                if free(lb):
                    boxes.append(lb); it["label"] = (x + 9, y - 8)
                items.append(it)
    if z >= zmax - 2:
        for lat, lon, name in towns:
            x, y = gpx(lat, lon, z)
            tw = d.textlength(name, font=ft)
            lb = (x - 2, y - 15, x + tw + 4, y + 3)
            if free(lb):
                boxes.append(lb)
                items.append({"kind": "T", "x": x, "y": y, "name": name, "label": (x + 1, y - 14)})
    rws = []
    if z > zmin:
        for a1, b1, a2, b2 in runways:
            x1, y1 = gpx(a1, b1, z)
            x2, y2 = gpx(a2, b2, z)
            rws.append((x1, y1, x2, y2))
    return items, rws


def draw_places(tile, tx, ty, items, rws, z, zmax):
    """draws the items whose box touches tile (tx, ty) - global px less the tile's corner"""
    from PIL import ImageDraw
    if not items and not rws:
        return
    d = ImageDraw.Draw(tile)
    ox, oy = tx * 256.0, ty * 256.0
    ft, ff = font(11), font(12, bold=True)
    w = 3 if z >= zmax - 1 else 2
    for x1, y1, x2, y2 in rws:
        if max(x1, x2) < ox - 8 or min(x1, x2) > ox + 264 or max(y1, y2) < oy - 8 or min(y1, y2) > oy + 264:
            continue
        d.line((x1 - ox, y1 - oy, x2 - ox, y2 - oy), fill=RUNWAY, width=w)
    for it in items:
        x, y = it["x"] - ox, it["y"] - oy
        if x < -260 or x > 300 or y < -40 or y > 300:
            continue
        if it["kind"] == "A":
            d.ellipse((x - 6, y - 6, x + 6, y + 6), outline=FIELD, width=2)
            if it["label"]:
                d.text((it["label"][0] - ox, it["label"][1] - oy), it["name"], fill=FIELD, font=ff,
                       stroke_width=2, stroke_fill=HALO)
        else:
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=TOWN)
            d.text((it["label"][0] - ox, it["label"][1] - oy), it["name"], fill=TOWN, font=ft,
                   stroke_width=2, stroke_fill=HALO)


def build_mbtiles(bin_path, out_path=None, log=None, jpeg_quality=85):
    """relief_<key>.bin -> relief_<key>.mbtiles (made once); returns the .mbtiles path"""
    from PIL import Image
    out_path = out_path or os.path.splitext(bin_path)[0] + ".mbtiles"
    txt = os.path.splitext(bin_path)[0] + ".txt"
    newest = max(os.path.getmtime(bin_path), os.path.getmtime(txt) if os.path.isfile(txt) else 0)
    if os.path.isfile(out_path) and os.path.getmtime(out_path) >= newest:
        return out_path
    g = read_bin(bin_path)
    pic, (bot, top) = picture(g)
    W, H = pic.size
    lat_top = g["lat0"] + (g["nlat"] - 1) * g["dlat"]
    lat_bot, lon_w = g["lat0"], g["lon0"]
    lon_e = g["lon0"] + (g["nlon"] - 1) * g["dlon"]
    zmin, zmax = zoom_range(g)
    tmp = out_path + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    conn = sqlite3.connect(tmp)
    cur = conn.cursor()
    cur.execute("CREATE TABLE metadata (name TEXT, value TEXT)")
    cur.execute("CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB)")
    cur.execute("CREATE UNIQUE INDEX tile_index ON tiles (zoom_level, tile_column, tile_row)")
    name = "Terrain relief" + ((" - " + g["theatre"]) if g["theatre"] else "")
    meta = {"name": name, "format": "jpg", "type": "baselayer", "version": VERSION,
            "description": "DCSCrew strip map: shaded relief from DCS's terrain (%.0f-%.0f m, contours every %d m)"
                           % (bot, top, g.get("contour_m", 0)),
            "bounds": "%.6f,%.6f,%.6f,%.6f" % (lon_w, lat_bot, lon_e, lat_top),
            "minzoom": str(zmin), "maxzoom": str(zmax)}
    cur.executemany("INSERT INTO metadata VALUES (?, ?)", list(meta.items()))
    count = 0
    places = load_places(bin_path)
    for z in range(zmin, zmax + 1):
        items, rws = place_labels(places, z, zmin, zmax)
        x0, y0 = deg2tile(lat_top, lon_w, z)
        x1, y1 = deg2tile(lat_bot, lon_e, z)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                n, s, w, e = tile_bounds(x, y, z)
                k = float(UPSCALE)
                box = ((w - lon_w) / g["dlon"] * k, (lat_top - n) / g["dlat"] * k,
                       (e - lon_w) / g["dlon"] * k, (lat_top - s) / g["dlat"] * k)
                tile = pic.transform((256, 256), Image.EXTENT, box, Image.BILINEAR, fillcolor=BACKGROUND)
                draw_places(tile, x, y, items, rws, z, zmax)
                buf = BytesIO()
                tile.save(buf, "JPEG", quality=jpeg_quality)
                cur.execute("INSERT INTO tiles VALUES (?, ?, ?, ?)", (z, x, (2 ** z - 1) - y, buf.getvalue()))
                count += 1
    conn.commit()
    conn.close()
    if os.path.exists(out_path):
        os.remove(out_path)
    os.replace(tmp, out_path)
    if log:
        log("relief: %d tiles, zoom %d-%d, %d x %d samples, ground %.0f-%.0f m, contours every %d m, %d towns, %d airfields -> %s"
            % (count, zmin, zmax, g["nlon"], g["nlat"], bot, top, g.get("contour_m", 0), len(places[0]), len(places[1]),
               os.path.basename(out_path)))
    return out_path
