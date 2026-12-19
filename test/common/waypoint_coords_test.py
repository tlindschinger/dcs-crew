# Offline test of Common\Waypoint\Coords.lua (DCSCrew v1.24): the F10 Alt+click copy block
# (Toni's Germany sample in PENDING.md), single lines, hand-typed forms, labels, MGRS -> lat/long
# (own UTM math, WGS84), the formatter and the bearing helpers. Plain Lua 5.1 (lupa), not DCS.
import os, lupa.lua51 as L
from env import check, done

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "Waypoint", "Coords.lua")
lua = L.LuaRuntime(unpack_returned_tuples=False)
C = lua.execute(open(SRC, encoding="utf-8").read())
P = lua.eval('function(C, t) local r, w = C.parse(t); return {r = r, w = w} end')

def parse(t):
    o = P(C, t)
    return o.r, o.w

BLOCK = ("Metric: X-00210739 Z-00717980\n"
         "Lat Long Standard: N 52°17'15\"   E  9°56'12\"\n"
         "Lat Long Precise: N 52°17'15.68\"   E  9°56'12.78\"\n"
         "Lat Long Decimal Minutes: N 52°17.261'   E  9°56.213'\n"
         "MGRS GRID: 32 U NC 63903 93450\n"
         "Altitude: 81 m / 267 feet")
LAT, LON = 52.287689, 9.936883
def near(a, b, tol): return a is not None and abs(a - b) <= tol

print("== 1. The F10 copy block")
for name, t in [("with line breaks", BLOCK), ("joined (no breaks)", BLOCK.replace("\n", "")),
                ("joined with spaces", BLOCK.replace("\n", " ")), ("CRLF", BLOCK.replace("\n", "\r\n"))]:
    r, w = parse(t)
    check(f"{name}: parsed", r is not None)
    if r is None: continue
    check(f"{name}: Metric line used (x/z exact)", r.src == "metric" and r.x == -210739 and r.z == -717980)
    check(f"{name}: lat/long from the Precise line", near(r.lat, LAT, 1e-5) and near(r.lon, LON, 1e-5))
    check(f"{name}: MGRS kept", r.mgrs == "32U NC 63903 93450")
    check(f"{name}: Altitude -> 81 m", r.elev == 81)
    check(f"{name}: no label", r.label is None)

print("== 2. Single lines of the block")
r, _ = parse("Metric: X-00210739 Z-00717980"); check("Metric line", r.src == "metric" and r.x == -210739 and r.z == -717980)
r, _ = parse("Lat Long Standard: N 52°17'15\"   E  9°56'12\""); check("Standard line", r.src == "std" and near(r.lat, 52.2875, 1e-6) and near(r.lon, 9.936667, 1e-5))
r, _ = parse("Lat Long Precise: N 52°17'15.68\"   E  9°56'12.78\""); check("Precise line", r.src == "precise" and near(r.lat, LAT, 1e-5) and near(r.lon, LON, 1e-5))
r, _ = parse("Lat Long Decimal Minutes: N 52°17.261'   E  9°56.213'"); check("Decimal minutes line", r.src == "dm" and near(r.lat, LAT, 2e-5) and near(r.lon, LON, 2e-5))
r, _ = parse("MGRS GRID: 32 U NC 63903 93450"); check("MGRS line -> within 2 m of the Precise line", r.src == "mgrs" and near(r.lat, LAT, 2e-5) and near(r.lon, LON, 3e-5))
r, w = parse("Altitude: 81 m / 267 feet"); check("Altitude alone -> no position", r is None and w)
r, _ = parse("Lat Long Decimal Minutes: N 52°17.261'   E  9°56.213'\nAltitude: 81 m / 267 feet"); check("DM + Altitude", r.src == "dm" and r.elev == 81)

print("== 3. Hand-typed forms")
cases = [("N4155.2 E04151.5", 41.92, 41.858333), ("N41 55.2 E41 51.5", 41.92, 41.858333),
         ("41 55 12N 41 51 30E", 41.92, 41.858333), ("N 52 17 15.68 E 9 56 12.78", LAT, LON),
         ("52.2877 9.9369", 52.2877, 9.9369), ("-33.95 151.18", -33.95, 151.18),
         ("52.28N 9.93E", 52.28, 9.93), ("N52 E9", 52, 9), ("S33 57.0 W070 30.0", -33.95, -70.5),
         ("4155.2 04151.5", 41.92, 41.858333)]
for t, la, lo in cases:
    r, w = parse(t)
    check(f"'{t}' -> {la}, {lo}", r is not None and near(r.lat, la, 1e-4) and near(r.lon, lo, 1e-4))
for t in ["32U NC 63903 93450", "32UNC6390393450", "32U NC 6390393450"]:
    r, _ = parse(t); check(f"MGRS '{t}'", r is not None and r.src == "mgrs" and near(r.lat, LAT, 2e-5))
r, _ = parse("32U NC 639 934"); check("MGRS 6 digits (100 m)", r is not None and near(r.lat, LAT, 1e-3) and near(r.lon, LON, 2e-3))
r, _ = parse("x -210739 z -717980"); check("x/z typed", r.src == "metric" and r.x == -210739 and r.z == -717980)

print("== 4. Labels")
r, _ = parse("Bridge N4155.2 E04151.5"); check("label before", r.label == "Bridge")
r, _ = parse("N 52 17 15.68 E 9 56 12.78 Hill 402"); check("label after", r.label == "Hill 402")
r, _ = parse("LZ Bravo 32U NC 639 934"); check("label before MGRS", r.label == "LZ Bravo")
r, _ = parse("MARK 3 Metric: X-00210739 Z-00717980 Altitude: 81 m"); check("label before the block (crosshair text)", r.label == "MARK 3" and r.elev == 81 and r.src == "metric")
r, _ = parse("A very long label that goes on and on N4155.2 E04151.5"); check("label cut to 24 characters", r.label is not None and len(r.label.encode()) <= 24)

print("== 5. Errors")
for t in ["", "hello", "N95 E9", "N41 E200", "32U NC 639 9345"]:
    r, w = parse(t)
    check(f"'{t}' -> no position, a reason", r is None and isinstance(w, str) and w != "")

print("== 6. MGRS / UTM math")
f = lua.eval('function(C, ...) return {C.mgrsToLL(...)} end')
o = f(C, 32, "U", "N", "C", 63903, 93450, 5)
check("32U NC 63903 93450 within 1 m of 52.287689, 9.936883", near(o[1], LAT, 1e-5) and near(o[2], LON, 1.5e-5))
o = f(C, 37, "T", "G", "G", 0, 0, 5)
check("37T GG 00000 00000 -> plausible Caucasus point", o[1] is not None and 40 < o[1] < 48 and 35 < o[2] < 44)
rt = lua.eval('function(C) local e, n, z = C.llToUTM(41.92, 41.858333); local la, lo = C.utmToLL(z, false, e, n); return {la, lo, z} end')(C)
check("UTM round trip (zone 37)", rt[3] == 37 and near(rt[1], 41.92, 1e-7) and near(rt[2], 41.858333, 1e-7))
rt = lua.eval('function(C) local e, n, z = C.llToUTM(-33.95, 151.18); local la, lo = C.utmToLL(z, true, e, n); return {la, lo, z} end')(C)
check("UTM round trip (southern hemisphere)", rt[3] == 56 and near(rt[1], -33.95, 1e-7) and near(rt[2], 151.18, 1e-7))
o = f(C, 32, "U", "N", "C", 63903, 93450, 5)

print("== 7. Format and bearings")
check("fmtLL", C.fmtLL(LAT, LON) == "N52°17.261' E009°56.213'")
check("fmtLL south/west", C.fmtLL(-33.95, -70.5) == "S33°57.000' W070°30.000'")
b = lua.eval('function(C) return {C.gcBearingDist(52, 9, 53, 9)} end')(C)
check("great circle north 1 deg = 111 km", abs(b[1]) < 0.01 or abs(b[1] - 360) < 0.01) ; check("  distance", abs(b[2] - 111195) < 300)
b = lua.eval('function(C) return {C.gridBearingDist(0, 0, 0, 1000)} end')(C)
check("grid: +z = east (090)", abs(b[1] - 90) < 1e-6 and abs(b[2] - 1000) < 1e-6)
done()
