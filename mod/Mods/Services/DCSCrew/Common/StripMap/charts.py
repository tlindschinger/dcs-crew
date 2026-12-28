"""DCSCrew v1.54 (Toni, 27 Dec): strip map tiles from DCS's own raster charts.

Each DCS map keeps its charts in Mods\\terrains\\<map>\\RasterCharts: zip files of 1024 px DDS tiles
(rasterCharts.zip, or many zips in sub-folders such as 0.25M \\ 1M on Caucasus). On Normandy and
Caucasus they are the same artwork as the F10 map in Map mode (checked against Toni's F10 scans,
27 Dec: correlation 0.92-0.99, no offset). Pillow reads the DXT1 / DXT5 DDS tiles.

Tile names: <L>m[_]<x?>a<Y><X>_x<r>_z<c>.tif.dds, or m<L>_... (Nevada: m16_aa00_x0_z0.tif.dds)  (L = metres per pixel, a tile = 1024 px = L * 1024 m;
blocks of 8 x 8 tiles; DCS map metres, x = north, z = east):
  east   = (X * 8 + c) * T  ..  + T
  north  "a<Y>" blocks (Y from 'a'):  (k * 8 + 7 - r) * T  ..  + T,  k = Y - 'a'
  south "xa<Y>" blocks (Y from 'b'):  -(k * 8 + r) * T - T  ..  -(k * 8 + r) * T,  k = Y - 'b'
Checked on Normandy (32 m north / south / west blocks, 64 m) and Caucasus (16 m north / south).
A scale whose north letters don't start at 'a' (Caucasus 0.5M: g-k) has another origin and is left out
(logged).

The hook writes charts_<key>.geo: "DCSGEO1", then "lat0 lon0 lat1 lon1 nlat nlon theatre", then
nlat * nlon lines "x z" - DCS map metres of a lat / lon grid over the route (rows south to north,
columns west to east), from Terrain.convertLatLonToMeters. Here lat / lon -> x, z is bilinear in that
grid, and each 256 px Web Mercator tile is a mesh of 8 x 8 cells cut from the chart tiles
(Image.transform MESH, in C), so no numpy is needed.

Output: charts_<key>.mbtiles beside the .geo (JPEG tiles); zooms: the deepest where a pixel is about
the finest chart's metres (at most 13) and the five above; each zoom uses the chart scale nearest
its own, a coarser one where that has no tile. Made once per .geo.
"""
import io
import math
import os
import re
import sqlite3
import zipfile
from collections import OrderedDict

VERSION = "1.54"
NAME = re.compile(r"^(?:(\d+)m|m(\d+))_?(x?)a([a-z])(-?\d+)_x(\d+)_z(\d+)\.tif\.dds$", re.I)
BACKGROUND = (233, 229, 216)
CELLS = 8
CACHE_TILES = 48


def parse_name(entry):
    """tile entry name -> (L, south, Y, X, r, c) or None"""
    m = NAME.match(os.path.basename(entry))
    if not m:
        return None
    L1, L2, south, Y, X, r, c = m.groups()
    return int(L1 or L2), south.lower() == "x", Y.lower(), int(X), int(r), int(c)


def grid_index(L, south, Y, X, r, c):
    """-> (column, row) of the tile in units of T: east = col * T, north = row * T (row = south edge)"""
    col = X * 8 + c
    if south:
        row = -((ord(Y) - ord("b")) * 8 + r) - 1
    else:
        row = (ord(Y) - ord("a")) * 8 + 7 - r
    return col, row


def index(folder, log=None):
    """the chart tiles under folder -> {L: {(col, row): (zip path, entry)}} (scales with another origin left out)"""
    raw = {}
    for root, _dirs, files in os.walk(folder):
        for f in sorted(files):
            if not f.lower().endswith(".zip"):
                continue
            path = os.path.join(root, f)
            try:
                with zipfile.ZipFile(path) as z:
                    names = z.namelist()
            except (zipfile.BadZipFile, OSError) as e:
                if log:
                    log("charts: %s not read (%s)" % (f, e))
                continue
            for e in names:
                p = parse_name(e)
                if p:
                    raw.setdefault(p[0], []).append((p, path, e))
    levels = {}
    for L, items in sorted(raw.items()):
        north = {p[2] for p, _, _ in items if not p[1]}
        south = {p[2] for p, _, _ in items if p[1]}
        if (north and "a" not in north) or (south and "b" not in south):
            if log:
                log("charts: %d m tiles left out (blocks %s - another grid origin)"
                    % (L, ",".join(sorted(north | {"x" + s for s in south}))))
            continue
        levels[L] = {grid_index(*p): (path, e) for p, path, e in items}
    return levels


def read_geo(path):
    with open(path, encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    if not lines or lines[0] != "DCSGEO1":
        raise ValueError("not a DCSGEO1 file")
    h = lines[1].split()
    lat0, lon0, lat1, lon1 = map(float, h[:4])
    nlat, nlon = int(h[4]), int(h[5])
    theatre = h[6] if len(h) > 6 else ""
    pts = [tuple(map(float, ln.split()[:2])) for ln in lines[2:2 + nlat * nlon]]
    if len(pts) != nlat * nlon:
        raise ValueError("geo grid has %d of %d points" % (len(pts), nlat * nlon))
    return {"lat0": lat0, "lon0": lon0, "lat1": lat1, "lon1": lon1, "nlat": nlat, "nlon": nlon,
            "theatre": theatre, "pts": pts}


def to_xz(g, lat, lon):
    """lat / lon -> DCS x (north), z (east): bilinear in the hook's grid (clamped at its edges)"""
    fi = (lat - g["lat0"]) / (g["lat1"] - g["lat0"]) * (g["nlat"] - 1)
    fj = (lon - g["lon0"]) / (g["lon1"] - g["lon0"]) * (g["nlon"] - 1)
    i = min(max(int(math.floor(fi)), 0), g["nlat"] - 2)
    j = min(max(int(math.floor(fj)), 0), g["nlon"] - 2)
    u, v = fi - i, fj - j
    P, n = g["pts"], g["nlon"]
    a, b, c, d = P[i * n + j], P[i * n + j + 1], P[(i + 1) * n + j], P[(i + 1) * n + j + 1]
    x = (a[0] * (1 - v) + b[0] * v) * (1 - u) + (c[0] * (1 - v) + d[0] * v) * u
    z = (a[1] * (1 - v) + b[1] * v) * (1 - u) + (c[1] * (1 - v) + d[1] * v) * u
    return x, z


def mpp(z, lat):
    return 156543.034 * math.cos(math.radians(lat)) / 2 ** z


def deg2tile(lat, lon, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    r = math.radians(lat)
    y = int((1.0 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2.0 * n)
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def px2deg(px, py, z):
    n = 256.0 * 2 ** z
    lon = px / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / n))))
    return lat, lon


def zoom_range(levels, lat):
    finest = min(levels)
    zmax = 5
    while zmax < 13 and mpp(zmax + 1, lat) >= finest * 0.75:
        zmax += 1
    return max(zmax - 5, 1), zmax


def level_order(levels, m):
    """chart scales for a tile of m metres / pixel: nearest first (log scale), then the coarser ones"""
    ls = sorted(levels)
    best = min(ls, key=lambda L: (abs(math.log(L / m, 2)), L))
    return [best] + [L for L in ls if L > best] + sorted([L for L in ls if L < best], reverse=True)


class TileCache:
    def __init__(self, size=CACHE_TILES):
        self.size, self.d, self.zips = size, OrderedDict(), {}

    def get(self, path, entry, shrink):
        from PIL import Image
        key = (path, entry, shrink)
        im = self.d.get(key)
        if im is not None:
            self.d.move_to_end(key)
            return im
        z = self.zips.get(path)
        if z is None:
            z = self.zips[path] = zipfile.ZipFile(path)
        im = Image.open(io.BytesIO(z.read(entry)))
        im.load()
        im = im.convert("RGB")
        if shrink > 1:
            im = im.reduce(shrink)
        self.d[key] = im
        if len(self.d) > self.size:
            self.d.popitem(last=False)
        return im

    def close(self):
        for z in self.zips.values():
            z.close()


def render_tile(g, levels, cache, tx, ty, z):
    """one 256 px Web Mercator tile (or None when no chart covers it)"""
    from PIL import Image
    # the mesh corners: lat / lon -> DCS x, z
    step = 256 // CELLS
    corners = {}
    for i in range(CELLS + 1):
        for j in range(CELLS + 1):
            lat, lon = px2deg(tx * 256 + j * step, ty * 256 + i * step, z)
            corners[i, j] = to_xz(g, lat, lon)
    xs = [c[0] for c in corners.values()]
    zs = [c[1] for c in corners.values()]
    lat_c, _ = px2deg(tx * 256 + 128, ty * 256 + 128, z)
    m = mpp(z, lat_c)
    for L in level_order(levels, m):
        T = L * 1024.0
        tiles = levels[L]
        c0, c1 = int(math.floor(min(zs) / T)), int(math.floor(max(zs) / T))
        r0, r1 = int(math.floor(min(xs) / T)), int(math.floor(max(xs) / T))
        have = [(c, r) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1) if (c, r) in tiles]
        if not have:
            continue
        shrink = 1
        while shrink < 16 and L * shrink * 2 <= m:
            shrink *= 2
        side = 1024 // shrink
        mosaic = Image.new("RGB", ((c1 - c0 + 1) * side, (r1 - r0 + 1) * side), BACKGROUND)
        for c, r in have:
            path, entry = tiles[c, r]
            mosaic.paste(cache.get(path, entry, shrink), ((c - c0) * side, (r1 - r) * side))
        k = side / T
        top = (r1 + 1) * T

        def src(i, j):
            x, zz = corners[i, j]
            return (zz - c0 * T) * k, (top - x) * k

        mesh = []
        for i in range(CELLS):
            for j in range(CELLS):
                box = (j * step, i * step, (j + 1) * step, (i + 1) * step)
                ul, ll, lr, ur = src(i, j), src(i + 1, j), src(i + 1, j + 1), src(i, j + 1)
                mesh.append((box, (ul[0], ul[1], ll[0], ll[1], lr[0], lr[1], ur[0], ur[1])))
        return mosaic.transform((256, 256), Image.MESH, mesh, Image.BILINEAR, fillcolor=BACKGROUND), L
    return None


def build_mbtiles(folder, geo_path, out_path=None, log=None, jpeg_quality=85):
    """RasterCharts folder + charts_<key>.geo -> charts_<key>.mbtiles (made once); returns the path"""
    out_path = out_path or os.path.splitext(geo_path)[0] + ".mbtiles"
    if os.path.isfile(out_path) and os.path.getmtime(out_path) >= os.path.getmtime(geo_path):
        return out_path
    g = read_geo(geo_path)
    levels = index(folder, log)
    if not levels:
        raise ValueError("no chart tiles in " + folder)
    lat_c = (g["lat0"] + g["lat1"]) / 2
    zmin, zmax = zoom_range(levels, lat_c)
    tmp = out_path + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    conn = sqlite3.connect(tmp)
    cur = conn.cursor()
    cur.execute("CREATE TABLE metadata (name TEXT, value TEXT)")
    cur.execute("CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB)")
    cur.execute("CREATE UNIQUE INDEX tile_index ON tiles (zoom_level, tile_column, tile_row)")
    name = "DCS charts" + ((" - " + g["theatre"]) if g["theatre"] else "")
    meta = {"name": name, "format": "jpg", "type": "baselayer", "version": VERSION,
            "description": "DCSCrew strip map: DCS's own raster charts (%s m per pixel)"
                           % "/".join(str(L) for L in sorted(levels)),
            "bounds": "%.6f,%.6f,%.6f,%.6f" % (g["lon0"], g["lat0"], g["lon1"], g["lat1"]),
            "minzoom": str(zmin), "maxzoom": str(zmax)}
    cur.executemany("INSERT INTO metadata VALUES (?, ?)", list(meta.items()))
    cache = TileCache()
    count, empty, used = 0, 0, {}
    try:
        for z in range(zmin, zmax + 1):
            x0, y0 = deg2tile(g["lat1"], g["lon0"], z)
            x1, y1 = deg2tile(g["lat0"], g["lon1"], z)
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    res = render_tile(g, levels, cache, x, y, z)
                    if res is None:
                        empty += 1
                        continue
                    tile, L = res
                    used[L] = used.get(L, 0) + 1
                    buf = io.BytesIO()
                    tile.save(buf, "JPEG", quality=jpeg_quality)
                    cur.execute("INSERT INTO tiles VALUES (?, ?, ?, ?)", (z, x, (2 ** z - 1) - y, buf.getvalue()))
                    count += 1
    finally:
        cache.close()
    conn.commit()
    conn.close()
    if count == 0:
        os.remove(tmp)
        raise ValueError("the charts don't cover the route")
    if os.path.exists(out_path):
        os.remove(out_path)
    os.replace(tmp, out_path)
    if log:
        log("charts: %d tiles, zoom %d-%d, %d with no chart, scales used %s -> %s"
            % (count, zmin, zmax, empty, ", ".join("%d m x%d" % (L, n) for L, n in sorted(used.items())),
               os.path.basename(out_path)))
    return out_path
