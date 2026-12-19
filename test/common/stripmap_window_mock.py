# DCSCrew v1.21 (v1.20): draws a MOCK-UP of the strip-map window from the geometry the hook sets
# (StripMapWindow.dlg + StripMap.lua's layoutRow / options panel, run in the offline
# stand-ins of env.py). Not a DCS screenshot: DCS skins, fonts and the map picture are only
# approximated (the picture area is drawn as a plain box).
#   python3 stripmap_window_mock.py [out_dir]  ->  stripmap_v128_map.png, _dest, _runway, _vectors,
#                                                  _options, _options_row, _clock, _clock_hidden (.png)
# v1.21: two button rows, the destination list (DestBox) with a stand-in vectors engine and
# ATC contact (FAKE_ATC below, in place of Common\ATC\*.lua), the Options drop-down.
# v1.24: the elapsed-time clock strip on top (ClockBox; the real face / hand PNGs pasted where
# the hook set them), the waypoint box row (WptBox), the map list as clickable rows (MapRow1..8);
# PNGs stripmap_v124_*.png.
# v1.28: the clock is its own window (ClockWindow.dlg, CLKWINDOW): _clock.png is that window, the strip map
# window has no clock strip; row 2 Divert / Show/Hide Stopwatch / Request vectors, row 3 the label;
# _clock_hidden.png = the strip map after Show/Hide Stopwatch (the clock window gone). PNGs stripmap_v128_*.png.
# v1.29: stripmap_v129_clock.png (text boxes at the .dlg's 30 % background) and stripmap_v129_clock_collapsed.png
# (the face arrow clicked: just the clock, 164 wide) replace stripmap_v128_clock.png.
# Also imported by stripmap_window_layout_test.py (states() / snapshot()).
import os, sys, textwrap
import lupa.lua51 as L
from env import make_root, Env, put

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
DLG = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "StripMapWindow.dlg")
TITLE, S = 22, 2
CLOCK_DLG = os.path.join(os.path.dirname(DLG), "ClockWindow.dlg")      # v1.28
d = L.LuaRuntime(); d.execute(open(DLG, encoding="utf-8").read()); dlg = d.eval("dialog")
d2 = L.LuaRuntime(); d2.execute(open(CLOCK_DLG, encoding="utf-8").read()); cdlg = d2.eval("dialog")
TYPES = {}
for dl in (dlg, cdlg):
    for pn, p in dl.children.items():
        TYPES[pn] = p.type
        for cn, c in (p.children or {}).items(): TYPES[pn + "." + cn] = c.type

MISSION = r'''
MIS = {mission = {theatre = "Caucasus", coalition = {blue = {country = {{plane = {group = {
  {name = "Viper-1", units = {{unitId = 12, name = "Viper-1-1"}}, route = {points = {
    {x = -281000, y = 647000, alt = 20, speed = 0, name = "", type = "TakeOffParking"},
    {x = -271000, y = 640000, alt = 3000, speed = 200, name = "PUSH"},
    {x = -261000, y = 630000, alt = 3000, speed = 220, name = "SPLIT"},
    {x = -251000, y = 620000, alt = 3000, speed = 0, name = "TGT"}}}}}}}}}}}}
DCS.getCurrentMission = function() return MIS end
DCS.getPlayerUnit = function() return 12 end
rawset(Export, "LoCoordsToLatLong", function(x, z) return {latitude = 42 + x / 1110000, longitude = 41 + z / 800000} end)
CMDS = {}
os.execute = function(c) CMDS[#CMDS+1] = c; return nil end
io.popen = function(c) CMDS[#CMDS+1] = c; return nil end
'''

# stand-ins for Common\ATC\ATCVectors.lua / ATCContact.lua (the mock only needs the interface)
FAKE_ATC = r'''
FV = {act = nil}
FAKEV = {}
local SITES = {
  {id = "Kobuleti", name = "Kobuleti", kind = "airfield", distNm = 14.2, brg = 262, atc = true},
  {id = "Senaki-Kolkhi", name = "Senaki-Kolkhi", kind = "airfield", distNm = 21.7, brg = 41},
  {id = "FARP London", name = "FARP London", kind = "farp", distNm = 23.0, brg = 118},
  {id = "Batumi", name = "Batumi", kind = "airfield", distNm = 29.5, brg = 214},
  {id = "CVN-71", name = "CVN-71 Theodore Roosevelt", kind = "carrier", distNm = 33.1, brg = 287},
  {id = "Kutaisi", name = "Kutaisi", kind = "airfield", distNm = 38.4, brg = 66},
  {id = "LHA-1", name = "LHA-1 Tarawa", kind = "ship", distNm = 41.9, brg = 279},
  {id = "Sukhumi-Babushara", name = "Sukhumi-Babushara", kind = "airfield", distNm = 72.0, brg = 318},
}
function FAKEV.available() return true end
function FAKEV.destinations() return SITES end
function FAKEV.runways(id) if id == "Kobuleti" then return {{name = "07", hdg = 68, wind = true}, {name = "25", hdg = 248}} end return {} end
function FAKEV.divertText() return nil, "mock" end
function FAKEV.request(id, rwy) FV.act = {id = id, name = id, runway = rwy}; return true, "Vectors to " .. id end
function FAKEV.cancel() FV.act = nil; return "Vectors cancelled" end
function FAKEV.active() return FV.act end
function FAKEV.status() return FV.act and ("Vectors: " .. FV.act.name .. " " .. tostring(FV.act.runway or "") .. ", 12 NM") or nil end
function FAKEV.frame() end
function FAKEV.reset() end
FAKEC = {contact = function() return {id = 24, kind = "airfield", field = "Kobuleti", time = 0, seq = 1} end,
         clear = function() end, frame = function() end, reset = function() end, message = function() end, gameEvent = function() end}
local od = dofile
dofile = function(p, ...)
  if tostring(p):find("ATCVectors%.lua$") then return function() return FAKEV end end
  if tostring(p):find("ATCContact%.lua$") then return function() return FAKEC end end
  return od(p, ...)
end
'''


PANELS = ["MapPic", "OptBox", "DestBox", "MapInfo", "WptBox", "MapBox"]
CLOCK_PANELS = ["ClockBox"]                                             # v1.28: ClockWindow.dlg
PICS = {}     # name -> picture file the hook set (method 3 skin, stand-in widgets), for draw()


def snapshot(e, win="SMWINDOW"):
    """((x, y, w, h) of the window, title, [(name, (x, y, w, h) in the window, text, type)]) of what is visible
    v1.28: win = "CLKWINDOW" for the clock window"""
    dl, panels = (cdlg, CLOCK_PANELS) if win == "CLKWINDOW" else (dlg, PANELS)
    def b(path): return tuple(e.ev(f"{{{path}:getBounds()}}").values())
    def pic(path):
        return e.ev(f"(function() local w = {path}; local s = w and w.skin; s = type(s) == 'table' and s.skinData"
                    " and s.skinData.states and s.skinData.states.released and s.skinData.states.released[1];"
                    " return s and s.picture and s.picture.file or nil end)()")
    out = []
    PICS.clear()
    for pn in panels:
        if not e.ev(f"{win}.{pn}.visible"): continue
        px, py, pw, ph = b(f"{win}.{pn}")
        out.append((pn, (px, py, pw, ph), e.ev(f"{win}.{pn}.text") or "", TYPES[pn]))
        for cn, c in (dl.children[pn].children or {}).items():
            if not e.ev(f"{win}.{pn}.{cn}.visible"): continue
            x, y, w, h = b(f"{win}.{pn}.{cn}")
            out.append((pn + "." + cn, (px + x, py + y, w, h), e.ev(f"{win}.{pn}.{cn}.text") or "", c.type))
            if pn == "ClockBox":
                f = pic(f"{win}.{pn}.{cn}")
                if f: PICS[pn + "." + cn] = f.replace("\\", "/")
    return b(win), dl.params.text, out


def env(type_="F-16C_50", maps=("caucasus_z12.mbtiles", "caucasus_z9.mbtiles"), fake_atc=False):
    e = Env(make_root())
    e.run(MISSION)
    if fake_atc: e.run(FAKE_ATC)
    for n in maps: put(e.root + "/DCSCrew/Maps/" + n, "x")
    e.frames(2)
    e.run(f"HANDLER.onMissionLoadEnd(); TYPE = '{type_}'"); e.frames(2)
    e.press("Ctrl+Shift+j"); e.frames(1)
    return e


def maps_ready(e, n=3):
    """a finished build (status.txt) for the drawing / the tests"""
    req = open(e.root + "/DCSCrew/StripMap/request.txt", encoding="utf-8").read().split("\n")
    bid = [l for l in req if l.startswith("build=")][0][6:]
    legs = "\n".join(f"leg={i}|StripMap_{i:02d}.png|{i}|W{i}|{i+1}|W{i+1}|275|12.4|3|389" for i in range(1, n + 1))
    for i in range(1, n + 1): put(e.root + f"/DCSCrew/StripMap/StripMap_{i:02d}.png", "png")
    put(e.root + "/DCSCrew/StripMap/status.txt",
        f"build={bid}\nstate=ok\nkind=route\nmessage={n} maps, tiles caucasus_z12.mbtiles\ntheatre=Caucasus\n"
        f"tiles={e.root}/DCSCrew\\Maps\\caucasus_z12.mbtiles\ntilesforced=0\ntilesnote=caucasus_z12.mbtiles (covers 100%)\n{legs}\n")
    e.frames(1.5)


def font(px, bold=False):
    from PIL import ImageFont
    for f in (["DejaVuSansMono-Bold.ttf", "DejaVuSansMono.ttf"] if bold else ["DejaVuSansMono.ttf"]):
        for p in ["/usr/share/fonts/truetype/dejavu/" + f, "/usr/share/fonts/dejavu/" + f]:
            if os.path.exists(p): return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def clock_bkg(name):
    """v1.29: (r, g, b, a) of a ClockBox box's background in ClockWindow.dlg, else None"""
    if not name.startswith("ClockBox."): return None
    try:
        c = cdlg.children["ClockBox"].children[name.split(".", 1)[1]]
        v = c.skin.states.released[1].bkg.center_center
        n = int(v, 16)
        return (n >> 24) & 255, (n >> 16) & 255, (n >> 8) & 255, n & 255
    except Exception:
        return None


def draw(state, path, note, src="StripMapWindow.dlg"):
    from PIL import Image, ImageDraw
    (wx, wy, ww, wh), title, items = state
    # v1.29: the arrow and the knob go over the face pictures (zindex 3)
    items = sorted(items, key=lambda it: it[0] in ("ClockBox.ClockArrow", "ClockBox.ClockKnob"))
    M = 16; BAN = 56
    img = Image.new("RGB", (max(ww + 2 * M, 300) * S, (wh + 2 * M + BAN) * S), (235, 235, 235))   # v1.29: banner fits
    g = ImageDraw.Draw(img)
    g.rectangle([0, 0, img.width, BAN * S], fill=(170, 30, 30))
    g.text((M * S, 8 * S), "MOCK-UP from " + src + " geometry", font=font(11 * S, True), fill="white")
    g.text((M * S, 22 * S), "not a DCS screenshot", font=font(9 * S, True), fill="white")
    g.text((M * S, 38 * S), note, font=font(8 * S), fill="white")
    ox, oy = M, BAN + M
    g.rectangle([ox * S, oy * S, (ox + ww) * S - 1, (oy + wh) * S - 1], fill=(28, 30, 32), outline=(90, 90, 90))
    g.rectangle([ox * S, oy * S, (ox + ww) * S - 1, (oy + TITLE) * S - 1], fill=(52, 56, 62))
    g.text(((ox + 6) * S, (oy + 4) * S), title, font=font(11 * S, True), fill=(230, 230, 230))
    f = font(10 * S)
    cy = oy + TITLE
    for name, (x, y, w, h), text, typ in items:
        r = [(ox + x) * S, (cy + y) * S, (ox + x + w) * S - 1, (cy + y + h) * S - 1]
        if name == "MapPic":
            g.rectangle(r, fill=(205, 214, 190), outline=(70, 70, 70))
            # a stand-in for the track-up leg picture: the track line and two waypoint circles
            mx = (r[0] + r[2]) / 2
            g.line([mx, r[3] - 60 * S, mx, r[1] + 60 * S], fill=(200, 0, 160), width=3 * S)
            for yy in (r[3] - 60 * S, r[1] + 60 * S):
                g.ellipse([mx - 10 * S, yy - 10 * S, mx + 10 * S, yy + 10 * S], outline=(200, 0, 160), width=2 * S)
            g.text((r[0] + 8 * S, r[1] + 8 * S), "(leg picture - stripmap.py PNG)", font=f, fill=(60, 60, 60))
            continue
        if name in PICS and os.path.isfile(PICS[name]):        # v1.24: the clock face / hands
            from PIL import Image as _I
            im = _I.open(PICS[name]).convert("RGBA").resize((w * S, h * S))
            img.paste(im, (r[0], r[1]), im)
            continue
        if name == "ClockBox.ClockKnob":
            g.rectangle(r, outline=(216, 176, 48)); continue
        if typ == "Panel":
            g.rectangle(r, outline=(70, 70, 70)); continue
        if typ == "Button":
            g.rectangle(r, fill=(48, 48, 48), outline=(110, 110, 110))
            tw = g.textlength(text, font=f)
            g.text(((r[0] + r[2]) / 2 - tw / 2, r[1] + (h * S - 10 * S) / 2 - S), text, font=f, fill=(216, 176, 48))
        else:
            ro = name.split(".")[-1].startswith(("Lbl", "Map", "Opt")) or name == "MapInfo"
            cb = clock_bkg(name)
            if cb:                                                 # v1.29: blended at the .dlg alpha (30 %)
                ov = Image.new("RGBA", (r[2] - r[0] + 1, r[3] - r[1] + 1), cb)
                img.paste(ov, (r[0], r[1]), ov)
                g.rectangle(r, outline=(80, 80, 80))
            else:
                g.rectangle(r, fill=(0, 0, 0) if ro else (32, 32, 32), outline=(80, 80, 80))
            maxc = max(1, int((w - 6) / 6.2))
            lines = [l for para in text.split("\n") for l in (textwrap.wrap(para, maxc) or [""])]
            fit = max(1, (h - 3) // 12)
            for i, ln in enumerate(lines[:fit]):
                g.text((r[0] + 3 * S, r[1] + (3 + 12 * i) * S), ln, font=f, fill=(225, 225, 225))
    img.save(path)
    print("wrote", path, img.size)


if __name__ == "__main__":
    OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(TOP, "..", "..", ".."))
    e = env(fake_atc=True)
    maps_ready(e)
    e.press("Ctrl+Shift+]"); e.frames(1.2)
    draw(snapshot(e), os.path.join(OUT, "stripmap_v128_map.png"),
         "F-16C_50: row 2 Divert / Show/Hide Stopwatch / vectors; row 3 label")
    e.run("SMWINDOW.MapBox.BtnVectors:click()"); e.frames(0.2)
    draw(snapshot(e), os.path.join(OUT, "stripmap_v128_dest.png"),
         "Request vectors: nearest sites in place of the map; Back = map")
    e.run("SMWINDOW.DestBox.DestItem1:click()"); e.frames(0.2)
    draw(snapshot(e), os.path.join(OUT, "stripmap_v128_runway.png"),
         "Request vectors > Kobuleti: the runway step")
    e.run("SMWINDOW.DestBox.DestItem1:click()"); e.frames(1.2)
    draw(snapshot(e), os.path.join(OUT, "stripmap_v128_vectors.png"),
         "Vectors running: Cancel vectors, status in row 3")
    e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.2)
    draw(snapshot(e), os.path.join(OUT, "stripmap_v128_options.png"),
         "Options: keys (Special page), map list rows, path box + Use (no Clock button)")
    e.run("SMWINDOW.OptBox.MapRow3:click()"); e.frames(0.1)
    draw(snapshot(e), os.path.join(OUT, "stripmap_v128_options_row.png"),
         "Options: map row 3 clicked (chosen; Use and rebuild saves it)")
    e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.2)
    e.run("CLKWINDOW.ClockBox.ClockKnob:click()"); e.frames(83.0)
    draw(snapshot(e, "CLKWINDOW"), os.path.join(OUT, "stripmap_v129_clock.png"),
         "Running 1:22; text boxes 30 % bkg; arrow < hides the panel", "ClockWindow.dlg")
    e.run("CLKWINDOW.ClockBox.ClockArrow:click()"); e.frames(0.2)                      # v1.29
    assert e.ev("{CLKWINDOW:getBounds()}")[3] == 164, "clock window not collapsed"
    draw(snapshot(e, "CLKWINDOW"), os.path.join(OUT, "stripmap_v129_clock_collapsed.png"),
         "Arrow clicked: just the clock, 164 wide", "ClockWindow.dlg")
    e.run("CLKWINDOW.ClockBox.ClockArrow:click()"); e.frames(0.2)
    e.run("SMWINDOW.MapBox.BtnClock:click()"); e.frames(0.2)
    assert not e.ev("CLKWINDOW.visible"), "clock window still shown"
    draw(snapshot(e), os.path.join(OUT, "stripmap_v128_clock_hidden.png"),
         "Show/Hide Stopwatch clicked: clock window hidden (keeps running)")
