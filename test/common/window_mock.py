# DCSCrew v1.18 (v1.23: the menu is always the wheel): draws a MOCK-UP of the crew window from the geometry the hook sets
# (CrewWindow.dlg + the core's layout, run in the offline stand-ins of env.py).
# Not a DCS screenshot: DCS skins, fonts and colours are only approximated.
#   python3 window_mock.py [out_dir]   ->  gui_v123_wheel.png, gui_v123_options.png
import os, sys
from PIL import Image, ImageDraw, ImageFont
import lupa.lua51 as L
from env import make_root, Env

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
DLG = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "CrewWindow.dlg")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOP, "..", "..")
TITLE, S = 22, 2          # title bar px, drawing scale
d = L.LuaRuntime(); d.execute(open(DLG, encoding="utf-8").read()); dlg = d.eval("dialog")


def font(px, bold=False):
    for f in (["DejaVuSansMono-Bold.ttf", "DejaVuSansMono.ttf"] if bold else ["DejaVuSansMono.ttf"]):
        for p in ["/usr/share/fonts/truetype/dejavu/" + f, "/usr/share/fonts/dejavu/" + f]:
            if os.path.exists(p): return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def snapshot(e):
    def b(path): return tuple(e.ev(f"{{{path}:getBounds()}}").values())
    out = []
    for pn in ["NavText", "MenuBox", "SetBox", "Box"]:
        if not e.ev(f"WINDOW.{pn}.visible"): continue
        px, py, pw, ph = b(f"WINDOW.{pn}")
        out.append((pn, (px, py, pw, ph), e.ev(f"WINDOW.{pn}.text") or "", dlg.children[pn].type))
        for cn, c in (dlg.children[pn].children or {}).items():
            if not e.ev(f"WINDOW.{pn}.{cn}.visible"): continue
            x, y, w, h = b(f"WINDOW.{pn}.{cn}")
            out.append((pn + "." + cn, (px + x, py + y, w, h), e.ev(f"WINDOW.{pn}.{cn}.text") or "", c.type))
    out.sort(key=lambda t: not t[0].endswith("WheelPic"))   # the wheel picture first, under the buttons
    return b("WINDOW"), e.window().text, out


def draw(state, path, note):
    (wx, wy, ww, wh), title, items = state
    M = 16; BAN = 56
    img = Image.new("RGB", ((ww + 2 * M) * S, (wh + 2 * M + BAN) * S), (235, 235, 235))
    g = ImageDraw.Draw(img)
    g.rectangle([0, 0, img.width, BAN * S], fill=(170, 30, 30))
    g.text((M * S, 8 * S), "MOCK-UP from CrewWindow.dlg geometry - not a DCS screenshot", font=font(11 * S, True), fill="white")
    g.text((M * S, 30 * S), note, font=font(9 * S), fill="white")
    ox, oy = M, BAN + M
    R = lambda x, y, w, h: [(ox + x) * S, (oy + y) * S, (ox + x + w) * S - 1, (oy + y + h) * S - 1]
    g.rectangle(R(0, 0, ww, wh), fill=(28, 30, 32), outline=(90, 90, 90))
    g.rectangle(R(0, 0, ww, TITLE), fill=(52, 56, 62))
    g.text(((ox + 6) * S, (oy + 4) * S), title, font=font(11 * S, True), fill=(230, 230, 230))
    f = font(10 * S)
    cy = oy + TITLE
    for name, (x, y, w, h), text, typ in items:
        r = [(ox + x) * S, (cy + y) * S, (ox + x + w) * S - 1, (cy + y + h) * S - 1]
        if name.endswith("WheelPic"):    # v1.23: the wheel picture (Common/Wheel/wheel_1.png, slice 1 lit)
            try:
                pic = Image.open(os.path.join(os.path.dirname(DLG), "Wheel", "wheel_1.png")).convert("RGBA").resize((w * S, h * S))
                img.paste(pic, (r[0], r[1]), pic)
            except Exception:                # no picture (e.g. a Git LFS pointer): two rings instead
                g.ellipse(r, outline=(216, 176, 48), width=2 * S)
                c = 70 * S; g.ellipse([r[0] + c, r[1] + c, r[2] - c, r[3] - c], outline=(216, 176, 48), width=S)
            continue
        if typ == "Panel":
            g.rectangle(r, outline=(70, 70, 70)); continue
        if typ == "Button" and name.startswith("MenuBox.Menu") or name == "MenuBox.BtnBack":
            tw = g.textlength(text, font=f)      # wheel slots: transparent, amber text (slot 1 lit: white)
            g.text(((r[0] + r[2]) / 2 - tw / 2, r[1] + (h * S - 10 * S) / 2 - S), text, font=f,
                   fill=(255, 255, 255) if name == "MenuBox.Menu1" else (216, 176, 48))
            continue
        if typ == "Button":
            g.rectangle(r, fill=(48, 48, 48), outline=(110, 110, 110))
            tw = g.textlength(text, font=f)
            g.text(((r[0] + r[2]) / 2 - tw / 2, r[1] + (h * S - 10 * S) / 2 - S), text, font=f, fill=(216, 176, 48))
        else:
            ro = name.split(".")[-1].startswith(("Lbl", "Menu")) or name in ("NavText", "SetBox.SetInfo")
            g.rectangle(r, fill=(0, 0, 0) if ro else (32, 32, 32), outline=(80, 80, 80))
            import textwrap
            maxc = max(1, int((w - 6) / 6.2))
            lines = [l for para in text.split("\n") for l in (textwrap.wrap(para, maxc) or [""])]
            fit = max(1, (h - 3) // 12)   # whole lines only; DCS scrolls the rest
            for i, ln in enumerate(lines[:fit]):
                g.text((r[0] + 3 * S, r[1] + (3 + 12 * i) * S), ln, font=f, fill=(225, 225, 225))
    img.save(path)
    print("wrote", path, img.size)


e = Env(make_root(sounds={"UH-1H": ["greeting.ogg", "cp_pedal_left.ogg"]}))
e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(6)
e.press("Ctrl+Shift+n"); e.frames(1)
# the stand-in mission sends no crew menu: the UH-1H top-level labels (as in huey/crew_load_test.py)
# are written into the menu buttons for the drawing only
for i, t in enumerate(["Nav Updates", "DCT Marker >", "DCT Waypoint >", "Divert >", "Radio >", "Status >", "Settings >"], 1):
    e.run(f"WINDOW.MenuBox.Menu{i}:setText({t!r}); WINDOW.MenuBox.Menu{i}:setVisible(true)")
e.run("WINDOW.MenuBox.BtnBack:setText('Close'); WINDOW.MenuBox.BtnBack:setVisible(true)")
draw(snapshot(e), os.path.join(OUT, "gui_v123_wheel.png"),
     "Menu (UH-1H, wheel - v1.23 the only layout): no status box, 480 x 610 (v1.24: waypoint rows); labels filled in")
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.5)
draw(snapshot(e), os.path.join(OUT, "gui_v123_options.png"),
     "Options panel (v1.23: no Boxes / Wheel button): status box on top, window 480 x 306")
