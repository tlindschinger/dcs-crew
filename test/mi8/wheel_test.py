# Offline test for HueyCrew v0.25-v0.27 (picture wheel, 9 slices): menu wheel layout,
# W select / A,D move / S back, the More slot. v1.23: the wheel is the only layout - a saved
# menuStyle = "boxes" is dropped and the wheel shows; no Boxes / Wheel button, no Menu10 / Prev / Next;
# a cut label has its full name as the slot tooltip; More pages by mouse too; the frequency box works.
# v1.02: one-line labels (up to 15 characters, submenus end in " >"); the highlighted slice shows by the
# slice picture and white text, no "> " in front.
# Stand-ins only, not DCS (same stand-ins as keys_test.py).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
K = open(HERE + "/keys_test.py", encoding="utf-8").read()
exec(K[:K.index("print(\"== 1.")])     # setup helpers, check, root

def key(k, wait=1.5): hook.execute(f"WINDOW.hot['{k}'](); frames({wait})")
def vis(i): return hook.eval(f"WINDOW.MenuBox.Menu{i}.visible")
def buttons(): return [hook.eval(f"WINDOW.MenuBox.Menu{i}.text") for i in range(1, 10) if vis(i)]
def bounds(n): return tuple(hook.eval(f"{{WINDOW.MenuBox.{n}:getBounds()}}").values())
def sk(i, st="released"): return hook.eval(f"WINDOW.MenuBox.Menu{i}.skin.skinData.states.{st}[1]")
def marked(): return [hook.eval(f"WINDOW.MenuBox.Menu{i}.text") for i in range(1, 10)
                      if vis(i) and sk(i).text.color == "0xffffffff"]   # v1.02: white text = highlighted
def title(): return hook.eval("WINDOW.MenuBox.MenuTitle.text")
def hidden(): return hook.eval("WINDOW.MenuBox.visible") is False or not hook.eval("WINDOW.Box.visible")   # v1.18: NavText only with Options

print("== 1. v1.23: saved menuStyle = 'boxes' (shared and per aircraft) moves to the wheel")
hook, mission = setup(root, config_lua="{config = {menuStyle = 'boxes', menuHighlightBkg = '0xff0000ff', ['Mi-8MT'] = {menuStyle = 'boxes'},"
                      " Mosquito = {menuStyle = 'boxes'}}}")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'Mi-8MT'; frames(3)")
check("menuStyle dropped (shared and per aircraft), highlight colour too", hook.eval("SAVED_CONFIG.menuStyle") is None
      and hook.eval("SAVED_CONFIG['Mi-8MT'].menuStyle") is None and hook.eval("SAVED_CONFIG.Mosquito.menuStyle") is None
      and hook.eval("SAVED_CONFIG.menuHighlightBkg") is None)
check("no Menu10, BtnPrev, BtnNext, BtnMenuStyle in the window", all(hook.eval(f"WINDOW.{n}") is None
      for n in ["MenuBox.Menu10", "MenuBox.BtnPrev", "MenuBox.BtnNext", "SetBox.BtnMenuStyle"]))

print("== 2. The Window key opens the wheel (v1.28)")
key("Ctrl+Shift+n")
top = buttons(); print("    top:", top)
check("open on the top menu", not hidden() and title().startswith("Copilot") and " > " not in title())
check("all 7 copilot top items on one page, no More", len(top) == 7 and vis(7) and not vis(8) and not vis(9)
      and not any("More" in b for b in top) and " (1/" not in title())
check("copilot items: Divert, Radio, Status, Settings; no Bomb Run / Control", [b.replace(" >", "") for b in top]
      == ["Nav Updates", "DCT Marker", "DCT Waypoint", "Nearest", "Radio", "Status", "Settings"]
      and not any("Bomb" in b or "Control" in b for b in top))
pos = [bounds(f"Menu{i}") for i in range(1, 10)]   # slot positions are fixed even when slots 8, 9 are hidden; print("    slots:", pos)
check("v1.01: slot 1 top-centre at r 168, box 114 x 34", pos[0] == (183, 53, 114, 34))
check("v1.02: one line each, at most 15 characters, no \"> \" marker", all(len(b) <= 15 and "\n" not in b
      and not b.startswith("> ") for b in top))
def overlap(a, b): return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
check("v1.01: neighbouring slot boxes do not overlap", not any(overlap(pos[i], pos[(i + 1) % 9]) for i in range(9)))
check("slot 3 right (80 deg), slot 8 left (280 deg)", pos[2][0] > 300 and pos[7][0] < 60 and pos[2][1] == pos[7][1])
check("slots 5 / 6 bottom, either side of centre", pos[4][1] == pos[5][1] and pos[4][1] > 330
      and pos[4][0] + 75 > 240 and pos[5][0] + 75 < 240)
check("hub button in the centre says Close at the top", bounds("BtnBack") == (190, 226, 100, 24)
      and "Close" in hook.eval("WINDOW.MenuBox.BtnBack.text"))
check("wheel picture 420 px behind the buttons", hook.eval("WINDOW.MenuBox.WheelPic.visible") is True
      and bounds("WheelPic") == (30, 28, 420, 420))
def picfile():
    return hook.eval("""(function() local s = WINDOW.MenuBox.WheelPic.skin
      local r = s and s.skinData and s.skinData.states.released[1]
      local p = r and (r.picture or r.bkg); return p and (p.file or tostring(p)) end)()""") or ""
print("    picture:", picfile())
check("v0.26: picture = slice 1 highlighted", picfile().endswith("wheel_1.png"))
check("v1.18: window 480 x 610 (v1.24: waypoint rows) (menu panel at y 0, no status box; 22 px title bar), radio row 454, altitude row 480, bar at 560",
      tuple(hook.eval("{WINDOW:getBounds()}").values())[2:] == (480, 610) and bounds("BtnRadioSel")[1] == 454
      and bounds("EditRefAlt")[1] == 480 and bounds("RefInfo")[1] == 480
      and tuple(hook.eval("{WINDOW.MenuBox:getBounds()}").values())[1:4:2] == (0, 558)
      and tuple(hook.eval("{WINDOW.Box:getBounds()}").values())[1] == 560)
check("v0.26: wheel buttons transparent, highlighted text white, others amber (v1.40: also on mouse hover)",
      sk(1).bkg.center_center == "0x00000000" and sk(1).text.color == "0xffffffff"
      and sk(2).bkg.center_center == "0x00000000" and sk(2).text.color == "0xd8b030ff"
      and sk(2, "hover").text.color == "0xd8b030ff")   # v1.40: hover keeps amber (white vanished)
check("first slot highlighted", marked() == [top[0]])

print("== 3. D clockwise, A anticlockwise, W selects, S back")
key("d"); check("D: slot 2", marked() == [buttons()[1]] and picfile().endswith("wheel_2.png"))
key("a"); key("a"); check("A from the first wraps to the last item (slot 7)", marked() == [buttons()[6]] and picfile().endswith("wheel_7.png"))
key("d"); check("D from slot 7 wraps to slot 1", marked() == [buttons()[0]])
for _ in range(20):
    if marked() and "Settings" in marked()[0]: break
    key("d", 0.2)
key("w")
check("W opens Settings", title().startswith("Copilot > Settings"))
check("hub says Back in a submenu", "Back" in hook.eval("WINDOW.MenuBox.BtnBack.text"))
key("s"); check("S: back at the top on Settings", title().startswith("Copilot") and " > " not in title()
      and marked() and "Settings" in marked()[0])
hook.execute("WINDOW.MenuBox.BtnBack:click(); frames(1)")
check("hub Close at the top closes", hidden())
key("Ctrl+Shift+n"); key("s"); check("S at the top closes", hidden())

print("== 3b. More than 9 items: 8 + More; A / D stop on More, W turns the page")
fake = "\n".join(["1,0,s,Copilot", "2,1,s,Long list"] + [f"{i},2,c,Item {i-2}" for i in range(3, 17)])
mission.execute(TEXT_HELPER); mission.execute("sendText([==[menu\1%s]==])" % fake); hook.execute("frames(1)")
key("Ctrl+Shift+n"); check("open", not hidden())
key("w"); p1 = buttons(); print("    long list p1:", p1)
check("page 1: Item 1..8 + More (1/2)", len(p1) == 9 and "Item 8" in p1[7] and "More (1/2)" in p1[8] and marked() == [p1[0]])
for _ in range(7): key("d", 0.2)
check("D to Item 8", marked() and "Item 8" in marked()[0])
key("d"); check("D: More highlighted (slice 9), still page 1", marked() and "More" in marked()[0]
      and "(1/2)" in title() and picfile().endswith("wheel_9.png"))
key("d"); check("D from More wraps to Item 1 on the same page", marked() and "Item 1" == marked()[0] and "(1/2)" in title())
key("a"); key("w"); p2 = buttons(); print("    long list p2:", p2)
check("W on More: page 2, first item highlighted", "(2/2)" in title() and "Item 9" in p2[0] and marked() == [p2[0]]
      and "More (2/2)" in p2[-1])
key("a"); check("A from the first goes to More", marked() and "More" in marked()[0])
key("w"); check("W on More on the last page: back to page 1", "(1/2)" in title() and "Item 1" in marked()[0])
hook.execute("WINDOW.MenuBox.Menu9:click(); frames(1)")
check("clicking More turns the page", "(2/2)" in title())
key("s"); key("s"); check("S, S closes", hidden())

print("== 3c. v1.02: long labels on one line, cut with .. past 15 characters (old two-line setting ignored)")
fake = "\n".join(["1,0,s,Copilot", "2,1,s,Radio", "3,2,c,Enter R1155 frequency", "4,2,c,Tune R1155 to divert airfield",
                  "5,2,c,Enter R1155", "6,2,c,Say R1155 frequency", "7,2,c,Enter T1154 frequency",
                  "8,2,c,T1154 to R1155", "9,2,c,Tune T1154 to divert airfield", "10,2,s,Say T1154 frequency", "11,2,s,T1154 Morse"])
mission.execute("sendText([==[menu\1%s]==])" % fake); hook.execute("frames(1)")
key("Ctrl+Shift+n"); key("w"); rb = buttons(); print("    radio:", rb)
check("one line, cut with ..", rb[0] == "Enter R1155 f.." and rb[1] == "Tune R1155 to.." and not any("\n" in b for b in rb))
check("15-character labels whole, highlighted one without marker", rb[2] == "Enter R1155" and rb[5] == "T1154 to R1155"
      and marked() == [rb[0]])
check("submenu: up to 13 characters + \" >\"", rb[7] == "Say T1154 f.. >" and rb[8] == "T1154 Morse >")
check("every label at most 15 characters", all(len(b) <= 15 for b in rb))
tips = [hook.eval(f"WINDOW.MenuBox.Menu{i}.tip") or "" for i in range(1, 10)]; print("    tooltips:", tips)
check("v1.23: a cut label has its full name as the tooltip, whole labels none", tips[0] == "Enter R1155 frequency"
      and tips[1] == "Tune R1155 to divert airfield" and tips[7] == "Say T1154 frequency" and tips[2] == "" and tips[8] == "")
hook.execute("SAVED_CONFIG.wheelLabelLines = 2; frames(1)"); key("s"); key("w")
check("wheelLabelLines = 2 (old setting) still one line", buttons() == rb)
key("s"); key("s")

print("== 4. v1.23: no boxes layout; text-entry row and paging on the wheel")
hook.execute("WINDOW.hot['Ctrl+Shift+n'](); frames(1)")
check("Options panel has no Boxes / Wheel button", hook.eval("WINDOW.SetBox.BtnMenuStyle") is None)
hook.execute("WINDOW.Box.BtnSettings:click(); frames(1)")
check("Options: 480 x 306", tuple(hook.eval("{WINDOW:getBounds()}").values())[2:] == (480, 306))
hook.execute("WINDOW.Box.BtnSettings:click(); frames(1)")
check("Navigate: back on the wheel, 480 x 610 (v1.24: waypoint rows)", hook.eval("WINDOW.MenuBox.WheelPic.visible") is True
      and tuple(hook.eval("{WINDOW:getBounds()}").values())[2:] == (480, 610) and bounds("Menu1") == (183, 53, 114, 34))
check("frequency box row on the wheel window, inside it", bounds("EditFreq")[1] == 454 and bounds("BtnTune")[1] == 454
      and hook.eval("WINDOW.MenuBox.EditFreq.visible") is not False and hook.eval("WINDOW.MenuBox.BtnTune.visible") is not False)
hook.execute("WINDOW.MenuBox.EditFreq:setText('garbage'); WINDOW.MenuBox.BtnTune:click(); frames(1)")
print("    after Tune:", hook.eval("WINDOW.text"), "|", hook.eval("WINDOW.MenuBox.EditFreq.text"))
check("Tune from the box answers on the wheel (status line set)", hook.eval("WINDOW.MenuBox.EditFreq.visible") is not False
      and "type a frequency" in (hook.eval("WINDOW.text") or ""))   # the reply flashes in the title bar
fake = "\n".join(["1,0,s,Crew", "2,1,s,Long list"] + [f"{i},2,c,Item {i-2}" for i in range(3, 23)])   # 20 items: 3 pages
mission.execute("sendText([==[menu\1%s]==])" % fake); hook.execute("frames(1)")
for i in range(1, 10):
    if "Long list" in (hook.eval(f"WINDOW.MenuBox.Menu{i}.text") or ""): hook.execute(f"WINDOW.MenuBox.Menu{i}:click(); frames(1)"); break
seen = []
for _ in range(3):
    seen += [b for b in buttons() if b.startswith("Item ")]
    hook.execute("WINDOW.MenuBox.Menu9:click(); frames(1)")
print("    mouse pages:", seen)
check("20 items by mouse: More turns 3 pages, every item once, back to page 1", seen == [f"Item {i}" for i in range(1, 21)]
      and "(1/3)" in title())
hook.execute("WINDOW.MenuBox.Menu1:click(); frames(1)")
check("a command on a paged list is sent", "Item 1" in (hook.eval("WINDOW.text") or "") or any("Item 1" in l for l in hook.eval("LOG").values()))

check("no script errors", not [l for l in hook.eval("LOG").values() if "error" in l.lower()])
print("ALL PASS" if ok_all else "SOME FAILED")
